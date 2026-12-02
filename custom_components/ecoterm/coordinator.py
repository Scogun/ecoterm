from datetime import datetime, timedelta, timezone
import logging
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api import EcoTermApiClient, EcoTermApiError, EcoTermAuthError
from .const import DOMAIN, CONF_REQUEST_FREQUENCY
from .model import EcoTermData, Reading

_LOGGER = logging.getLogger(__name__)

type EcoTermConfigEntry = ConfigEntry[EcoTermCoordinator]

class EcoTermCoordinator(DataUpdateCoordinator[EcoTermData]):
    def __init__(self, hass: HomeAssistant, entry: EcoTermConfigEntry, client: EcoTermApiClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(
                hours=entry.options.get(
                    CONF_REQUEST_FREQUENCY,
                    entry.data.get(CONF_REQUEST_FREQUENCY, 1),
                )
            )
        )
        self.client = client
        self.latest_readings: dict[int, Reading] = {}
        self.available_meter_ids: set[int] = set()

    async def _async_update_data(self) -> EcoTermData:
        try:
            data = await self.client.async_get_readings()
            latest: dict[int, tuple[tuple[datetime, datetime, int], Reading]] = {}
            for reading in data.readings:
                key = (
                    _parse_datetime(reading.end_date),
                    _parse_datetime(reading.start_date),
                    reading.upload_id,
                )
                current = latest.get(reading.meter_id)
                if current is None or key > current[0]:
                    latest[reading.meter_id] = (key, reading)
            self.latest_readings = {
                meter_id: reading for meter_id, (_, reading) in latest.items()
            }
            self.available_meter_ids = {meter.id for meter in data.meters}
            return data
        except EcoTermAuthError as err:
            raise ConfigEntryAuthFailed(
                "EcoTerm authentication failed; check the API key"
            ) from err
        except EcoTermApiError as err:
            raise UpdateFailed(f"Error communicating with EcoTerm: {err}") from err
        except ValueError as err:
            raise UpdateFailed("EcoTerm returned an invalid reading date") from err


def _parse_datetime(value: str) -> datetime:
    """Parse an ISO date-time and normalize timezone-aware values for comparison."""
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is not None:
        return parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed
