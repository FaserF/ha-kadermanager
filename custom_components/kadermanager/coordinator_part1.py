"""Extracted methods (part 1) for KadermanagerDataUpdateCoordinator."""

from __future__ import annotations

import asyncio
import inspect
import logging
import random
import re
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any
from urllib.parse import urljoin

import aiohttp
from bs4 import BeautifulSoup
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.update_coordinator import (
    UpdateFailed,
)

try:
    from homeassistant.helpers.update_coordinator import (  # type: ignore[attr-defined]
        UpdateFailedUnreachable,
    )
except ImportError:
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc, assignment]
from homeassistant.util import dt as dt_util

_LOGGER = logging.getLogger(__name__)
_SUPPORTS_ISSUE_CONFIG_ENTRY_ID = (
    "config_entry_id" in inspect.signature(ir.async_create_issue).parameters
)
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

from .coordinator import CannotConnect  # noqa: E402


class _KadermanagerDataUpdateCoordinatorPart1Mixin:
    """Mixin part 1 for KadermanagerDataUpdateCoordinator."""

    if TYPE_CHECKING:
        _logged_in: Any
        _session: Any
        data: Any
        fetch_comments: Any
        fetch_player_info: Any
        last_success: Any
        password: Any
        store: Any
        teamname: Any
        username: Any

    async def async_close(self) -> None:
        """Close the session."""
        if self._session and not self._session.closed:
            await self._session.close()

    async def async_load_cache(self) -> None:
        """Load cached data from storage."""
        cache = await self.store.async_load()
        if cache:
            _LOGGER.debug("Loaded cached data for %s", self.teamname)
            self.data = cache
            # Restore last success time to ensure restart-resistance
            if "last_success" in cache:
                try:
                    self.last_success = dt_util.parse_datetime(cache["last_success"])
                except (ValueError, TypeError):
                    self.last_success = None

    async def _async_login(self, login_url: str) -> bool:
        """Perform login and update session cookies."""
        try:
            _LOGGER.debug("Accessing login page for CSRF token")
            assert self._session is not None
            async with self._session.get(login_url, timeout=REQUEST_TIMEOUT) as resp:
                resp.raise_for_status()
                html = await resp.text()

            soup = BeautifulSoup(html, "html.parser")
            token = ""
            token_input = soup.find("input", {"name": "authenticity_token"})
            if token_input:
                t_val = token_input.get("value")
                token = str(t_val[0] if isinstance(t_val, list) else t_val or "")
            else:
                # Fallback to meta tag if input not found
                token_meta = soup.find("meta", {"name": "csrf-token"})
                if token_meta:
                    token_val = token_meta.get("content")
                    token = str(
                        token_val[0] if isinstance(token_val, list) else token_val or ""
                    )

            if not token:
                _LOGGER.error(
                    "Could not find authenticity_token or csrf-token on login page"
                )
                return False

            payload = {
                "authenticity_token": token,
                "login_name": self.username,
                "password": self.password,
            }

            form = soup.find("form", id="login_form") or soup.find(
                "form", action=lambda x: x and "sessions" in x
            )
            post_url = login_url
            if form and form.get("action"):
                action = str(form.get("action"))
                post_url = urljoin(login_url, action)

            _LOGGER.debug("Submitting login form")
            assert self._session is not None
            await asyncio.sleep(random.uniform(1.5, 3.5))
            async with self._session.post(
                post_url, data=payload, timeout=REQUEST_TIMEOUT
            ) as resp:
                if resp.status == 200:
                    text = await resp.text()
                    if "Invalid login" in text or "Anmeldung fehlgeschlagen" in text:
                        _LOGGER.error("Login failed: Invalid credentials")
                        return False
                    _LOGGER.debug("Login successful")
                    return True
                return False
        except Exception as e:
            _LOGGER.error("Exception during login: %s", e)
            return False

    async def _async_get_url(self, url: str) -> str | None:
        """Fetch URL content."""
        try:
            assert self._session is not None
            # Use stored headers but update Referer if needed (though it's usually static enough)
            async with self._session.get(url, timeout=REQUEST_TIMEOUT) as resp:
                if "sessions/new" in str(resp.url) and "sessions/new" not in url:
                    _LOGGER.debug(
                        "Redirected to login page, session likely expired or unauthorized"
                    )
                    self._logged_in = False
                    return None

                if resp.status == 429:
                    _LOGGER.error("Rate limit hit (429) for %s", url)
                    raise aiohttp.ClientResponseError(
                        resp.request_info, resp.history, status=429
                    )
                if resp.status == 403:
                    _LOGGER.error(
                        "Access forbidden (403) for %s - possibly bot detection or IP ban",
                        url,
                    )

                resp.raise_for_status()
                return await resp.text()
        except aiohttp.ClientResponseError as e:
            _LOGGER.error(
                "HTTP error fetching %s: %s (Status: %s)", url, e.message, e.status
            )
            return None
        except aiohttp.ClientConnectorError as e:
            _LOGGER.error(
                "Connection error fetching %s: %s - possibly softbanned", url, e
            )
            raise CannotConnect(f"Connection failed: {e}") from e
        except Exception as e:
            _LOGGER.error("Failed to fetch %s: %s", url, e)
            return None

    async def _async_fetch_event_details(self, event: dict[str, Any], url: str) -> None:
        """Fetch and parse players/comments for a specific event."""
        html = await self._async_get_url(url)
        if not html:
            return

        soup = BeautifulSoup(html, "html.parser")

        if self.fetch_player_info:
            event["players"] = self.parse_event_players(soup)
            # Optimization: If we have the exact player list, update the in_count if it was unknown
            accepted_count = len(event["players"].get("accepted_players", []))
            if accepted_count > 0:
                event["in_count"] = accepted_count

        if self.fetch_comments:
            event["comments"] = self.parse_event_comments(soup)

    def parse_events(
        self, events_html: str, home_html: str | None, team_url: str
    ) -> list[dict[str, Any]]:
        """Parse the events list."""
        soup = BeautifulSoup(events_html, "html.parser")
        event_containers = soup.find_all("div", class_="event-detailed-container")

        # Try to match enrollments from home page by event link/title if possible
        enrollment_map = {}
        if home_html:
            home_soup = BeautifulSoup(home_html, "html.parser")
            # The home page usually has "circle-in-enrollments" inside a container that might have a link
            enrollment_divs = home_soup.find_all("div", class_="circle-in-enrollments")
            for idx, div in enumerate(enrollment_divs):
                try:
                    count = int(div.text.strip())
                    # Look for the closest link to this enrollment circle
                    parent_link = div.find_parent("a", href=True)
                    if parent_link:
                        # Normalize link to relative path
                        raw_href = str(parent_link["href"])
                        link_path = (
                            "/" + "/".join(raw_href.split("/")[3:])
                            if "://" in raw_href
                            else raw_href
                        ).split("?")[0]
                        enrollment_map[link_path] = count
                    else:
                        # Fallback: store by index string
                        enrollment_map[f"idx_{idx}"] = count
                except (ValueError, AttributeError):
                    continue

        events = []
        for idx, container in enumerate(event_containers):
            title_elem = container.find("a", class_="event-title-link")
            title = title_elem.text.strip() if title_elem else "Unknown"

            link = ""
            if title_elem and title_elem.has_attr("href"):
                link = str(title_elem["href"])
            else:
                for a in container.find_all("a", href=True):
                    href = a["href"]
                    if "player" not in href and "/edit" not in href:
                        link = str(href)
                        break

            if link.startswith("/"):
                link = f"{team_url}{link}"

            in_count: int | None = None
            # Try to match by link first (most robust)
            link_path = "/" + "/".join(link.split("/")[3:]) if "://" in link else link
            if link_path in enrollment_map:
                in_count = enrollment_map[link_path]
            # Fallback to index if link matching fails
            elif f"idx_{idx}" in enrollment_map:
                in_count = enrollment_map[f"idx_{idx}"]

            date_elem = container.find("h4")
            raw_date_str = date_elem.text.strip() if date_elem else "Unknown"
            parsed_date, parsed_time = self.parse_date_string(raw_date_str)

            location = "Unknown"
            loc_elem = container.find("div", class_="location")
            if not loc_elem and date_elem:
                possible_loc = date_elem.find_next_sibling("div")
                if possible_loc and "event-latest-comment" not in (
                    possible_loc.get("class") or []
                ):
                    location = possible_loc.text.strip()
            elif loc_elem:
                location = loc_elem.text.strip()

            event_type = "Unknown"
            for t in ["Training", "Spiel", "Sonstiges"]:
                if t in title:
                    event_type = t
                    title = title.replace(t, "").replace(" · ", "").strip()
                    break

            events.append(
                {
                    "original_date": raw_date_str.replace(" um ", " "),
                    "date": parsed_date,
                    "time": parsed_time,
                    "in_count": in_count,
                    "title": title,
                    "link": link or team_url,
                    "location": location,
                    "type": event_type,
                }
            )
        return events

    def parse_event_players(self, soup: BeautifulSoup) -> dict[str, list[str]]:
        """Parse player list from event page."""
        player_types: dict[str, list[str]] = {
            "accepted_players": [],
            "declined_players": [],
            "no_response_players": [],
        }
        drop_zones = soup.find_all("div", class_="drop-zone")
        for zone in drop_zones:
            zone_id = zone.get("id")
            players = [
                label.text.strip()
                for label in zone.find_all("span", class_="player_label")
            ]
            if zone_id == "zone_1":
                player_types["accepted_players"] = players
            elif zone_id == "zone_2":
                player_types["declined_players"] = players
            elif zone_id == "zone_3":
                player_types["no_response_players"] = players
        return player_types

    def parse_event_comments(self, soup: BeautifulSoup) -> list[dict[str, str]]:
        """Parse comments from event page."""
        comments: list[dict[str, str]] = []
        comment_divs = soup.find_all("div", class_="message")
        for comment_div in reversed(comment_divs):
            if len(comments) >= 5:
                break
            author_elem = comment_div.find("h5")
            text_elem = comment_div.find("p")
            if author_elem and text_elem:
                author = author_elem.text.strip().split("\n")[0].strip()
                comments.append({"author": author, "text": text_elem.text.strip()})
        return comments

    def parse_general_comments(self, html: str) -> list[dict[str, str]]:
        """Parse general team comments."""
        soup = BeautifulSoup(html, "html.parser")
        comments: list[dict[str, str]] = []
        comment_divs = soup.find_all("div", class_="row message")
        for comment_div in reversed(comment_divs):
            if len(comments) >= 5:
                break
            author_elem = comment_div.find("h5")
            text_elem = comment_div.find("p")
            if author_elem and text_elem:
                author = author_elem.text.strip().split("\n")[0].strip()
                comments.append({"author": author, "text": text_elem.text.strip()})
        return comments

    def parse_date_string(self, date_str: str) -> tuple[str | None, str | None]:
        """Convert German relative/absolute date string to ISO."""
        # Handle "07.04.2026 17:30" format directly if present
        date_time_match = re.search(
            r"(\d{1,2})\.(\d{1,2})\.(\d{4})\s+(\d{1,2}:\d{2})", date_str
        )
        if date_time_match:
            d, m, y, t = date_time_match.groups()
            return f"{y}-{m.zfill(2)}-{d.zfill(2)}", t

        parts = date_str.split(" um ")
        date_part = parts[0]
        time_part = parts[1] if len(parts) > 1 else "Unknown"

        today = dt_util.now()
        target_date = today

        if "Heute" in date_part:
            target_date = today
        elif "Morgen" in date_part:
            target_date = today + timedelta(days=1)
        else:
            # Handle formats like "10.04.", "10. April", "Fr 10.04.", "07.04.2026"
            details = date_part.replace(",", "").split()
            if not details:
                return None, None

            # Search for something that looks like a date (contains dots)
            day_str = ""
            for detail in details:
                if "." in detail:
                    day_str = detail
                    break

            if not day_str:
                day_str = details[-1]  # Fallback to last element

            # Remove trailing dots
            day_str = day_str.removesuffix(".")

            # Try to map German month names
            month_map = {
                "Jan": "01",
                "Feb": "02",
                "Mär": "03",
                "Apr": "04",
                "Mai": "05",
                "Jun": "06",
                "Jul": "07",
                "Aug": "08",
                "Sep": "09",
                "Okt": "10",
                "Nov": "11",
                "Dez": "12",
                "Januar": "01",
                "Februar": "02",
                "März": "03",
                "April": "04",
                "Juni": "06",
                "Juli": "07",
                "August": "08",
                "September": "09",
                "Oktober": "10",
                "November": "11",
                "Dezember": "12",
            }

            try:
                explicit_year = False
                if "." in day_str:
                    # Format: 10.04. or 10.04.2026
                    d_parts = day_str.split(".")
                    if len(d_parts) >= 2:
                        day = d_parts[0].zfill(2)
                        month = d_parts[1].zfill(2)
                        if len(d_parts) > 2 and len(d_parts[2]) == 4:
                            year = d_parts[2]
                            explicit_year = True
                        else:
                            year = str(today.year)
                        target_date = datetime.strptime(
                            f"{day}.{month}.{year}", "%d.%m.%Y"
                        )
                else:
                    # Maybe format: 10 April
                    month_name = details[-1]
                    day_num = details[-2] if len(details) > 1 else ""
                    if month_name in month_map and day_num.isdigit():
                        target_date = datetime.strptime(
                            f"{day_num}.{month_map[month_name]}.{today.year}",
                            "%d.%m.%Y",
                        )
                    else:
                        raise ValueError("Unknown format")

                # Year rollover heuristic: only adjust dates without an explicit 4-digit year
                if not explicit_year:
                    delta_days: int = (target_date.date() - today.date()).days
                    if delta_days < -180:
                        target_date = target_date.replace(year=today.year + 1)
                    elif delta_days > 180:
                        target_date = target_date.replace(year=today.year - 1)
            except (ValueError, IndexError):
                return None, None

        return target_date.strftime("%Y-%m-%d"), time_part
