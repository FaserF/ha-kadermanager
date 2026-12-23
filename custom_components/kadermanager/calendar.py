import logging
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_TEAM_NAME, DOMAIN
from .coordinator import KadermanagerDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the Kadermanager calendar platform."""
    coordinator: KadermanagerDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([KadermanagerCalendar(coordinator, entry)], False)


class KadermanagerCalendar(CoordinatorEntity, CalendarEntity):
    """Kadermanager Calendar Entity."""

    def __init__(
        self, coordinator: KadermanagerDataUpdateCoordinator, entry: ConfigEntry
    ) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator)
        self.teamname = entry.data[CONF_TEAM_NAME]
        self._name = f"Kadermanager {self.teamname}"
        self._unique_id = f"{entry.entry_id}_calendar"
        self._event: CalendarEvent | None = None

    @property
    def name(self) -> str:
        """Return the name of the entity."""
        return self._name

    @property
    def unique_id(self) -> str:
        """Return the unique ID of the entity."""
        return self._unique_id

    @property
    def attribution(self) -> Any:
        from .const import ATTRIBUTION

        return ATTRIBUTION

    @property
    def device_info(self) -> Any:
        """Return device information about this entity."""
        return {
            "identifiers": {(DOMAIN, self.teamname)},
            "name": f"Kadermanager {self.teamname}",
            "manufacturer": "Kadermanager",
            "model": "Team Schedule",
            "configuration_url": f"https://{self.teamname.lower()}.kadermanager.de",
        }

    @property
    def event(self) -> CalendarEvent | None:
        """Return the next upcoming event."""
        if not self.coordinator.data or not self.coordinator.data.get("events"):
            return None

        # We assume the list is sorted by date by the website/scraper
        first_event_data = self.coordinator.data["events"][0]
        return self._parse_event(first_event_data)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return calendar events within a datetime range."""
        if not self.coordinator.data or not self.coordinator.data.get("events"):
            return []

        events = []
        for event_data in self.coordinator.data["events"]:
            cal_event = self._parse_event(event_data)
            if (
                cal_event
                and convert_to_datetime(cal_event.start) >= start_date
                and convert_to_datetime(cal_event.end) <= end_date
            ):
                events.append(cal_event)
            elif cal_event:
                s = convert_to_datetime(cal_event.start)
                e = convert_to_datetime(cal_event.end)
                if s < end_date and e > start_date:
                    events.append(cal_event)

        return events

    def _parse_event(self, event_data: dict) -> CalendarEvent | None:
        """Convert scraped data to CalendarEvent."""
        try:
            date_str = event_data.get("date")  # YYYY-MM-DD
            time_str = event_data.get("time")  # HH:MM or Unknown

            if not date_str or date_str == "Unknown":
                return None

            dt_start: datetime | date
            dt_end: datetime | date

            if time_str and time_str != "Unknown":
                dt_start_naive = datetime.strptime(
                    f"{date_str} {time_str}", "%Y-%m-%d %H:%M"
                )
                # Make aware assuming default time zone (Since scraped data is local)
                dt_start = dt_start_naive.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)

                dt_end = dt_start + timedelta(hours=2)
            else:
                dt_start = datetime.strptime(date_str, "%Y-%m-%d").date()
                dt_end = dt_start + timedelta(days=1)

            summary = (
                f"{event_data.get('type', 'Event')}: {event_data.get('title', '')}"
            )
            description = (
                f"Location: {event_data.get('location', '')}\n"
                f"In: {event_data.get('in_count', '')}\n"
                f"Link: {event_data.get('link', '')}"
            )

            return CalendarEvent(
                summary=summary,
                start=dt_start,
                end=dt_end,
                description=description,
                location=event_data.get("location"),
                uid=event_data.get("link"),
            )
        except Exception as e:
            _LOGGER.error(f"Error parsing calendar event: {e}")
            return None


def convert_to_datetime(val: Any) -> Any:
    """Helper to ensure comparison works for date and datetime."""
    if isinstance(val, datetime):
        if val.tzinfo is None:
            val = val.replace(tzinfo=dt_util.DEFAULT_TIME_ZONE)
        return val
    return datetime(val.year, val.month, val.day, tzinfo=dt_util.DEFAULT_TIME_ZONE)
