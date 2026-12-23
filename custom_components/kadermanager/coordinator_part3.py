"""Extracted methods (part 3) for KadermanagerDataUpdateCoordinator."""

from __future__ import annotations

import asyncio
import inspect
import logging
import random
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import aiohttp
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

from .const import (
    CONF_DYNAMIC_INTERVAL,
    CONF_UPDATE_INTERVAL,
    DOMAIN,
)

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

from .coordinator import CannotConnect, _async_create_issue  # noqa: E402


class _KadermanagerDataUpdateCoordinatorPart3Mixin:
    """Mixin part 3 for KadermanagerDataUpdateCoordinator."""

    if TYPE_CHECKING:
        _async_scrape_data: Any
        _backoff_until: Any
        _consecutive_failures: Any
        _force_update: Any
        _issue_created: Any
        config_entry: Any
        data: Any
        hass: Any
        last_success: Any
        store: Any
        teamname: Any
        update_interval: Any

    async def _async_update_data(self) -> Any:
        """Fetch data from API endpoint."""
        # Check if we should skip this update due to active back-off
        # Bypass if it's a forced update from the UI
        if (
            not self._force_update
            and self._backoff_until
            and dt_util.now() < self._backoff_until
        ):
            _LOGGER.debug(
                "Skipping update due to active back-off until %s", self._backoff_until
            )
            return self.data

        # Restart-resistance: Skip update if the last successful scrape was too recent
        # (e.g. after a HA restart), unless it's a forced update.
        if not self._force_update and self.last_success is not None and self.data:
            last_success: datetime = self.last_success
            time_since_last = dt_util.now() - last_success
            update_interval: timedelta = self.update_interval or timedelta(minutes=60)
            if time_since_last < update_interval:
                _LOGGER.info(
                    "Reusing cached Kadermanager data on boot for %s: Last update was %s min ago",
                    self.teamname,
                    int(time_since_last.total_seconds() / 60),
                )
                return self.data

        try:
            # Get or create a domain-wide lock to prevent multiple Kadermanager entries
            # from scraping at the exact same time (e.g. after a HA reboot).
            domain_data = self.hass.data.setdefault(DOMAIN, {})
            scrape_lock = domain_data.setdefault("scrape_lock", asyncio.Lock())

            async with scrape_lock:
                # Add a random delay on background updates (not during startup/force update)
                if not self._force_update and self.data is not None:
                    _LOGGER.debug("Waiting for background random jitter delay (5-15s)")
                    await asyncio.sleep(random.uniform(5.0, 15.0))
                else:
                    self._force_update = False  # Reset for next regular update

                async with asyncio.timeout(60):
                    data = await self._async_scrape_data()
                    self.last_success = dt_util.now()
                    # Persist the success time to avoid aggressive scraping after restarts
                    data["last_success"] = self.last_success.isoformat()
                    await self.store.async_save(data)
                    self._consecutive_failures = 0
                    self._update_dynamic_interval(data)
                    return data
        except Exception as err:
            # Handle repair logic
            if self.last_success and (dt_util.now() - self.last_success) > timedelta(
                hours=24
            ):
                if not self._issue_created:
                    _async_create_issue(
                        self.hass,
                        DOMAIN,
                        ISSUE_ID_CONNECTION,
                        config_entry_id=self.config_entry.entry_id
                        if self.config_entry
                        else None,
                        is_fixable=False,
                        severity=ir.IssueSeverity.WARNING,
                        translation_key="connection_error",
                        learn_more_url="https://github.com/FaserF/ha-kadermanager/issues",
                    )
                    self._issue_created = True

            status = getattr(err, "status", None)
            if status in [403, 429]:
                self._consecutive_failures += 1
                backoff_hours = min(24, self._consecutive_failures * 2)
                self._backoff_until = dt_util.now() + timedelta(hours=backoff_hours)
                _LOGGER.error(
                    "Received %s (Blocked). Backing off for %s hours",
                    getattr(err, "status", "unknown"),
                    backoff_hours,
                )
            elif (
                isinstance(err, (aiohttp.ClientConnectorError, CannotConnect))
                or "ClientConnectorError" in str(type(err))
                or (
                    isinstance(err, UpdateFailed)
                    and (
                        "Connect call failed" in str(err)
                        or "Failed to fetch events page" in str(err)
                    )
                )
            ):
                self._consecutive_failures += 1
                backoff_minutes = min(1440, self._consecutive_failures * 60)
                self._backoff_until = dt_util.now() + timedelta(minutes=backoff_minutes)
                _LOGGER.error(
                    "Connection dropped or failed. Consecutive failures: %s. Backing off for %s minutes",
                    self._consecutive_failures,
                    backoff_minutes,
                )
            else:
                # Other errors
                self._consecutive_failures += 1

            raise UpdateFailedUnreachable(
                f"Error communicating with API: {err}"
            ) from err

    def _update_dynamic_interval(self, data: dict[str, Any]) -> None:
        """Update the update interval dynamically based on upcoming and recent events."""
        if not self.config_entry.options.get(CONF_DYNAMIC_INTERVAL):
            # Fallback to configured fixed interval
            self.update_interval = timedelta(
                minutes=max(60, self.config_entry.options.get(CONF_UPDATE_INTERVAL, 60))
            )
            return

        events = data.get("events", [])
        now = dt_util.now()

        # Default to 12 hours
        min_interval = timedelta(hours=12)
        interval_reason = "No active or upcoming events"

        for event in events:
            try:
                event_date = event.get("date")
                event_time = event.get("time")

                if not event_date:
                    continue

                if not event_time or event_time == "Unknown":
                    event_time = "00:00"

                edt = dt_util.parse_datetime(f"{event_date} {event_time}")
                if edt:
                    if edt.tzinfo is None:
                        edt = dt_util.as_local(edt)

                    time_diff = edt - now

                    # 1. ACTIVE PHASE: During or shortly after (up to 3 hours after start)
                    # Use 30 minutes to catch late comments or attendance changes during the event
                    if timedelta(hours=-3) <= time_diff <= timedelta(0):
                        if min_interval > timedelta(minutes=30):
                            min_interval = timedelta(minutes=30)
                            interval_reason = f"Event '{event.get('title')}' is active (started {edt})"

                    # 2. RECAP PHASE: 3 to 6 hours after start
                    # Use 2 hours for post-event summary/comments
                    elif timedelta(hours=-6) < time_diff < timedelta(hours=-3):
                        if min_interval > timedelta(hours=2):
                            min_interval = timedelta(hours=2)
                            interval_reason = f"Event '{event.get('title')}' finished recently (started {edt})"

                    # 3. PROXIMITY PHASE: Within 24 hours before start
                    # Use 60 minutes
                    elif timedelta(0) < time_diff <= timedelta(hours=24):
                        if min_interval > timedelta(hours=1):
                            min_interval = timedelta(hours=1)
                            interval_reason = f"Event '{event.get('title')}' is upcoming (starts {edt})"

            except (ValueError, TypeError):
                continue

        self.update_interval = min_interval
        _LOGGER.info(
            "Dynamic interval set to %s. Reason: %s",
            self.update_interval,
            interval_reason,
        )
