"""Extracted methods (part 2) for KadermanagerDataUpdateCoordinator."""

from __future__ import annotations

import asyncio
import inspect
import logging
import random
import re
import socket
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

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

from .const import (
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

from .coordinator import get_random_headers  # noqa: E402


class _KadermanagerDataUpdateCoordinatorPart2Mixin:
    """Mixin part 2 for KadermanagerDataUpdateCoordinator."""

    if TYPE_CHECKING:
        _async_fetch_event_details: Any
        _async_get_url: Any
        _async_login: Any
        _headers: Any
        _issue_created: Any
        _logged_in: Any
        _session: Any
        data: Any
        event_limit: Any
        fetch_comments: Any
        fetch_player_info: Any
        hass: Any
        last_success: Any
        parse_events: Any
        parse_general_comments: Any
        password: Any
        teamname: Any
        username: Any

    async def _async_scrape_data(self) -> dict[str, Any]:
        """Asynchronous scraping logic."""
        if self._session is None or self._session.closed:
            connector = aiohttp.TCPConnector(family=socket.AF_INET)
            self._headers = get_random_headers(self.teamname)
            self._session = aiohttp.ClientSession(
                headers=self._headers, connector=connector
            )
            self._logged_in = False

        teamname_lower = self.teamname.lower()
        team_url = f"https://{teamname_lower}.kadermanager.de"
        events_url = f"{team_url}/events"
        login_url = f"{team_url}/sessions/new"
        ical_url = f"{team_url}/calendar/ical"
        events_widget_url = f"{team_url}/calendar/widget_iframe_events"
        messages_widget_url = f"{team_url}/messages/widget_iframe_messages"

        # 1. Login if needed
        if self.username and self.password and not self._logged_in:
            self._logged_in = await self._async_login(login_url)
            await asyncio.sleep(random.uniform(3.0, 5.0))

        # 2. Try fetching data via iCal and Widgets (Safer path)
        ical_events = await self._async_get_ical_data(ical_url)
        await asyncio.sleep(random.uniform(2.0, 4.0))
        widget_html = await self._async_get_url(events_widget_url)
        await asyncio.sleep(random.uniform(2.0, 4.0))
        messages_html = await self._async_get_url(messages_widget_url)

        if ical_events:
            _LOGGER.debug("Using iCal and Widget data for %s events", len(ical_events))
            enrollment_counts = (
                self._parse_widget_events(widget_html) if widget_html else {}
            )

            # Combine iCal events with enrollment counts
            events = []
            now = dt_util.now()
            today_str = now.strftime("%Y-%m-%d")

            for e in ical_events:
                if not e.get("date"):
                    continue

                # Create a key for matching: Title_DD.MM.
                d_parts = e["date"].split("-")
                date_key = f"{d_parts[2]}.{d_parts[1]}."
                match_key = f"{e['title']}_{date_key}"

                e["in_count"] = enrollment_counts.get(match_key)

                # Check if event is in the past
                # If time is unknown, we assume it's an all-day event and keep it for the whole day
                event_time = e.get("time", "23:59")
                if event_time == "Unknown":
                    event_time = "23:59"

                try:
                    # Construct aware datetime for comparison
                    if event_time != "23:59":
                        event_dt = dt_util.parse_datetime(f"{e['date']} {event_time}")
                    else:
                        event_dt = dt_util.parse_datetime(f"{e['date']} 23:59:59")

                    if event_dt and event_dt + timedelta(hours=1) < now:
                        _LOGGER.debug(
                            "Skipping past event: %s on %s", e["title"], e["date"]
                        )
                        continue
                except (ValueError, TypeError):
                    if e["date"] < today_str:
                        continue

                events.append(e)

            # Sort events chronologically
            events.sort(key=lambda x: (x["date"], x.get("time", "00:00")))

            # Limited events
            limited_events = events[: self.event_limit]

            # Fetch details if needed
            detail_tasks = []
            for event in limited_events:
                link = event.get("link")
                event["players"] = {
                    "accepted_players": [],
                    "declined_players": [],
                    "no_response_players": [],
                }
                event["comments"] = []

                if (self.fetch_player_info or self.fetch_comments) and link:
                    # Reuse cache logic
                    old_events = {
                        ev["link"]: ev
                        for ev in ((self.data or {}).get("events") or [])
                        if "link" in ev
                    }
                    if link in old_events:
                        old_e = old_events[link]
                        if old_e.get("in_count") == event.get("in_count"):
                            event["players"] = old_e.get("players", event["players"])
                            event["comments"] = old_e.get("comments", event["comments"])
                            continue

                    detail_tasks.append(self._async_fetch_event_details(event, link))

            if detail_tasks:
                semaphore = asyncio.Semaphore(1)

                async def sem_task(task: Any) -> None:
                    async with semaphore:
                        await task
                        await asyncio.sleep(random.uniform(3.0, 8.0))

                await asyncio.gather(*(sem_task(task) for task in detail_tasks))

            data = {"events": limited_events}
            if self.fetch_comments and messages_html:
                data["general_comments"] = self.parse_general_comments(messages_html)

            self.last_success = dt_util.now()
            return data

        # 3. Fallback to full scraping if iCal failed
        _LOGGER.debug("iCal fetch failed or empty, falling back to full scraping")
        events_page = await self._async_get_url(events_url)
        await asyncio.sleep(random.uniform(2.5, 6.0))
        home_page = await self._async_get_url(team_url)

        if not events_page:
            # Maybe session expired? Try one re-login if we have credentials
            if self.username and self.password:
                _LOGGER.debug("Events page fetch failed, attempting re-login")
                await asyncio.sleep(random.uniform(2.0, 4.0))
                self._logged_in = await self._async_login(login_url)
                await asyncio.sleep(random.uniform(1.5, 3.0))
                events_page = await self._async_get_url(events_url)

            if not events_page:
                raise UpdateFailed(
                    "Failed to fetch events page (maybe IP blocked or session expired)"
                )

        # 3. Parse and filter events
        all_parsed_events = self.parse_events(events_page, home_page, team_url)

        events = []
        now = dt_util.now()
        today_str = now.strftime("%Y-%m-%d")

        for e in all_parsed_events:
            if not e.get("date"):
                continue

            # Check if event is in the past
            event_time = e.get("time", "23:59")
            if not event_time or event_time == "Unknown":
                event_time = "23:59"

            try:
                # Construct aware datetime for comparison
                if event_time != "23:59":
                    event_dt = dt_util.parse_datetime(f"{e['date']} {event_time}")
                else:
                    event_dt = dt_util.parse_datetime(f"{e['date']} 23:59:59")

                if event_dt and event_dt + timedelta(hours=1) < now:
                    _LOGGER.debug(
                        "Skipping past event: %s on %s", e["title"], e["date"]
                    )
                    continue
            except (ValueError, TypeError):
                if e["date"] < today_str:
                    continue

            events.append(e)

        # Sort events chronologically
        events.sort(key=lambda x: (x["date"], x.get("time", "00:00")))
        limited_events = events[: self.event_limit]

        # 4. Fetch details for each event (Players & Comments)
        # Optimization: Only fetch details if basic info changed or data missing
        old_events = {
            e["link"]: e for e in ((self.data or {}).get("events") or []) if "link" in e
        }

        detail_tasks = []
        for event in limited_events:
            link = event.get("link")

            # Default empty structures
            event["players"] = {
                "accepted_players": [],
                "declined_players": [],
                "no_response_players": [],
            }
            event["comments"] = []

            # Check if we can reuse cached details
            if link in old_events:
                old_e = old_events[link]
                if old_e.get("in_count") == event.get("in_count") and old_e.get(
                    "original_date"
                ) == event.get("original_date"):
                    _LOGGER.debug(
                        "Reusing cached details for event: %s", event.get("title")
                    )
                    event["players"] = old_e.get("players", event["players"])
                    event["comments"] = old_e.get("comments", event["comments"])
                    continue

            if self.fetch_player_info or self.fetch_comments:
                if link and link != events_url:
                    if link.startswith("/"):
                        link = f"{team_url}{link}"
                    detail_tasks.append(self._async_fetch_event_details(event, link))

        if detail_tasks:
            _LOGGER.debug("Fetching details for %s event(s)", len(detail_tasks))
            # Use a semaphore of 1 (sequential) to completely avoid parallel requests
            # and use random delays to simulate human behavior.
            semaphore = asyncio.Semaphore(1)

            async def sem_task(task: Any) -> None:
                async with semaphore:
                    await task
                    await asyncio.sleep(
                        random.uniform(3.0, 8.0)
                    )  # Significant random jitter between requests

            await asyncio.gather(*(sem_task(task) for task in detail_tasks))

        data = {"events": limited_events}

        if self.fetch_comments and home_page:
            data["general_comments"] = self.parse_general_comments(home_page)

        # Update success state
        self.last_success = dt_util.now()
        if self._issue_created:
            ir.async_delete_issue(self.hass, DOMAIN, ISSUE_ID_CONNECTION)
            self._issue_created = False

        return data

    async def _async_get_ical_data(self, url: str) -> list[dict[str, Any]]:
        """Fetch and parse iCal data."""
        content = await self._async_get_url(url)
        if not content:
            return []

        events = []
        current_event: dict[str, Any] = {}
        # Unfold lines (iCal lines starting with space are continuations)
        lines = content.replace("\r\n ", "").replace("\n ", "").splitlines()

        for line in lines:
            if line == "BEGIN:VEVENT":
                current_event = {}
            elif line == "END:VEVENT":
                if "SUMMARY" in current_event and "DTSTART" in current_event:
                    events.append(current_event)
            elif ":" in line:
                key_part, value = line.split(":", 1)
                key = key_part.split(";")[0]
                # Unescape some common chars
                value = (
                    value.replace("\\,", ",").replace("\\;", ";").replace("\\n", "\n")
                )
                current_event[key] = value

        parsed_events = []
        for e in events:
            # Parse DTSTART (e.g. 20260623T193000Z or 20260623)
            dt_str = e.get("DTSTART", "")
            try:
                if "T" in dt_str:
                    dt = datetime.strptime(dt_str[:15], "%Y%m%dT%H%M%S")
                    if dt_str.endswith("Z"):
                        dt = dt.replace(tzinfo=dt_util.UTC)
                        dt = dt_util.as_local(dt)
                else:
                    dt = datetime.strptime(dt_str[:8], "%Y%m%d")

                parsed_events.append(
                    {
                        "title": e.get("SUMMARY", "Unknown"),
                        "link": e.get("URL", ""),
                        "location": e.get("LOCATION", "Unknown"),
                        "type": e.get("CATEGORIES", "Unknown"),
                        "date": dt.strftime("%Y-%m-%d"),
                        "time": dt.strftime("%H:%M") if "T" in dt_str else "Unknown",
                        "original_date": dt.strftime("%d.%m.%Y %H:%M"),
                    }
                )
            except Exception:
                continue

        return parsed_events

    def _parse_widget_events(self, html: str) -> dict[str, int]:
        """Parse enrollment counts from the events widget."""
        soup = BeautifulSoup(html, "html.parser")
        counts = {}
        event_divs = soup.find_all("div", class_="event")
        for div in event_divs:
            title_elem = div.find("div", class_="what")
            date_elem = div.find("span", class_="date")
            count_elem = div.find("span", class_="enrolled_in")

            if title_elem and date_elem and count_elem:
                title = title_elem.text.strip()
                # Extract DD.MM from date_elem (e.g. "Di 23.06.")
                date_match = re.search(r"(\d{2}\.\d{2}\.)", date_elem.text)
                if date_match:
                    date_key = date_match.group(1)
                    # Extract count from "(Teilnehmer: 5)"
                    count_match = re.search(r"(\d+)", count_elem.text)
                    if count_match:
                        counts[f"{title}_{date_key}"] = int(count_match.group(1))
        return counts
