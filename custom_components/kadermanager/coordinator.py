import asyncio
import inspect
import logging
import random
import socket
from datetime import datetime, timedelta
from typing import Any
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers import storage
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util  # noqa: F401

try:
    from homeassistant.helpers.update_coordinator import (  # type: ignore[attr-defined]
        UpdateFailedUnreachable,
    )
except ImportError:
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc, assignment]

from .const import (
    CONF_EVENT_LIMIT,
    CONF_FETCH_COMMENTS,
    CONF_FETCH_PLAYER_INFO,
    CONF_FORCE_UPDATE,
    CONF_PASSWORD,
    CONF_TEAM_NAME,
    CONF_UPDATE_INTERVAL,
    CONF_USERNAME,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

_SUPPORTS_ISSUE_CONFIG_ENTRY_ID = (
    "config_entry_id" in inspect.signature(ir.async_create_issue).parameters
)


def _async_create_issue(
    hass: HomeAssistant,
    domain: str,
    issue_id: str,
    *,
    config_entry_id: str | None = None,
    **kwargs: Any,
) -> None:
    """Create a repair issue compatible with HA versions before and after 2026.12."""
    if _SUPPORTS_ISSUE_CONFIG_ENTRY_ID and config_entry_id is not None:
        kwargs["config_entry_id"] = config_entry_id
    ir.async_create_issue(hass, domain, issue_id, **kwargs)


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:145.0) Gecko/20100101 Firefox/145.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:145.0) Gecko/20100101 Firefox/145.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0",
]

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)

ISSUE_ID_CONNECTION = "connection_error"


def get_random_headers(teamname: str) -> dict[str, str]:
    """Generate random headers to mimic a real browser."""
    ua = random.choice(USER_AGENTS)
    headers = {
        "User-Agent": ua,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
        "Referer": f"https://{teamname.lower()}.kadermanager.de/",
    }

    # Add Sec-CH-UA headers for Chrome-based browsers
    if "Chrome" in ua:
        headers["Sec-CH-UA"] = (
            '"Google Chrome";v="148", "Chromium";v="148", "Not=A?Brand";v="99"'
        )
        headers["Sec-CH-UA-Mobile"] = "?0"
        headers["Sec-CH-UA-Platform"] = '"Windows"' if "Windows" in ua else '"macOS"'

    return headers


class CannotConnect(Exception):
    """Error to indicate we cannot connect."""


class InvalidAuth(Exception):
    """Error to indicate there is invalid auth."""


from .coordinator_part1 import _KadermanagerDataUpdateCoordinatorPart1Mixin  # noqa: E402
from .coordinator_part2 import _KadermanagerDataUpdateCoordinatorPart2Mixin  # noqa: E402
from .coordinator_part3 import _KadermanagerDataUpdateCoordinatorPart3Mixin  # noqa: E402


class KadermanagerDataUpdateCoordinator(
    _KadermanagerDataUpdateCoordinatorPart1Mixin,
    _KadermanagerDataUpdateCoordinatorPart2Mixin,
    _KadermanagerDataUpdateCoordinatorPart3Mixin,
    DataUpdateCoordinator,
):
    """Class to manage fetching Kadermanager data."""

    config_entry: config_entries.ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: config_entries.ConfigEntry):
        """Initialize."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                minutes=max(60, entry.options.get(CONF_UPDATE_INTERVAL, 60))
            ),
        )
        self.hass = hass
        config = {**entry.data, **entry.options}
        self.config_entry = entry
        self.teamname = config[CONF_TEAM_NAME]
        self.username = config.get(CONF_USERNAME)
        self.password = config.get(CONF_PASSWORD)
        self.event_limit = config.get(CONF_EVENT_LIMIT, 5)
        self.fetch_player_info = config.get(CONF_FETCH_PLAYER_INFO, False)
        self.fetch_comments = config.get(CONF_FETCH_COMMENTS, False)
        self._force_update = entry.options.get(CONF_FORCE_UPDATE, False)

        self.store: storage.Store = storage.Store(hass, 1, f"{DOMAIN}_{self.teamname}")

        self.last_success: datetime | None = None
        self._issue_created = False
        self._session: aiohttp.ClientSession | None = None
        self._logged_in = False
        self._backoff_until: datetime | None = None
        self._consecutive_failures = 0
        self._headers = get_random_headers(self.teamname)

        # Increase default update interval if it's too small
        interval = config.get(CONF_UPDATE_INTERVAL, 60)
        if interval < 60:
            _LOGGER.warning(
                "Update interval of %s minutes is too low, using 60 minutes to avoid IP blocks (softbans)",
                interval,
            )
            interval = 60

        update_interval = timedelta(minutes=interval)

        super().__init__(
            hass,
            _LOGGER,
            name=f"Kadermanager {self.teamname}",
            update_interval=update_interval,
        )


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> None:
    """Validate the user input allows us to connect (Shared validation)."""
    teamname = data[CONF_TEAM_NAME].lower()
    username = data.get(CONF_USERNAME)
    password = data.get(CONF_PASSWORD)

    headers = get_random_headers(teamname)
    connector = aiohttp.TCPConnector(family=socket.AF_INET)
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        main_url = f"https://{teamname}.kadermanager.de"

        try:
            headers = {**headers, "Referer": "https://www.kadermanager.de/"}
            async with session.get(
                main_url, timeout=REQUEST_TIMEOUT, headers=headers
            ) as resp:
                if resp.status == 403:
                    _LOGGER.error(
                        "Access forbidden (403) during validation - possibly IP blocked"
                    )
                    raise CannotConnect("IP blocked or access forbidden")
                resp.raise_for_status()
        except Exception as e:
            if not isinstance(e, CannotConnect):
                _LOGGER.error("Validation failed connecting to %s: %s", main_url, e)
                raise CannotConnect from e
            raise

        if username and password:
            login_url = f"{main_url}/sessions/new"
            try:
                await asyncio.sleep(random.uniform(1.0, 3.0))
                async with session.get(
                    login_url, timeout=REQUEST_TIMEOUT, headers=headers
                ) as resp:
                    resp.raise_for_status()
                    html = await resp.text()

                soup = BeautifulSoup(html, "html.parser")
                token_input = soup.find("input", {"name": "authenticity_token"})
                token_val = ""
                if token_input:
                    t_val = token_input.get("value")
                    token_val = str(
                        t_val[0] if isinstance(t_val, list) else t_val or ""
                    )

                if not token_val:
                    token_meta = soup.find("meta", {"name": "csrf-token"})
                    if token_meta:
                        m_val = token_meta.get("content")
                        token_val = str(
                            m_val[0] if isinstance(m_val, list) else m_val or ""
                        )

                payload = {
                    "authenticity_token": token_val,
                    "login_name": username,
                    "password": password,
                }

                form = soup.find("form", id="login_form") or soup.find(
                    "form", action=lambda x: x and "sessions" in x
                )
                post_url = (
                    urljoin(login_url, str(form.get("action")))
                    if form and form.get("action")
                    else login_url
                )

                # Set referer to login page for the POST
                post_headers = {**headers, "Referer": login_url}
                await asyncio.sleep(random.uniform(1.0, 3.0))
                async with session.post(
                    post_url,
                    data=payload,
                    timeout=REQUEST_TIMEOUT,
                    headers=post_headers,
                ) as resp:
                    if resp.status == 200:
                        text = await resp.text()
                        if (
                            "Invalid login" in text
                            or "Anmeldung fehlgeschlagen" in text
                        ):
                            raise InvalidAuth
                    elif resp.status == 403:
                        raise CannotConnect("IP blocked during login")
                    else:
                        raise CannotConnect(f"Login failed with status {resp.status}")
            except (InvalidAuth, CannotConnect):
                raise
            except Exception as e:
                _LOGGER.error("Validation error: %s", e)
                raise CannotConnect from e
