from datetime import timedelta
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
from .model import EcoTermData

_LOGGER = logging.getLogger(__name__)

type EcoTermConfigEntry = ConfigEntry[EcoTermCoordinator]

class EcoTermCoordinator(DataUpdateCoordinator[EcoTermData]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: EcoTermApiClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=entry.data[CONF_REQUEST_FREQUENCY])
        )
        self.client = client

    async def _async_update_data(self) -> EcoTermData:
        try:
            return await self.client.async_get_readings()
        except EcoTermAuthError as err:
            raise ConfigEntryAuthFailed(
                "EcoTerm authentication failed; check the API key"
            ) from err
        except EcoTermApiError as err:
            raise UpdateFailed(f"Error communicating with EcoTerm: {err}") from err
