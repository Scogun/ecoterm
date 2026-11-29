from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import EcoTermApiClient
from .coordinator import EcoTermConfigEntry, EcoTermCoordinator

PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EcoTermConfigEntry,
) -> bool:
    client = EcoTermApiClient(entry.unique_id, async_create_clientsession(hass))
    eco_term_coordinator = EcoTermCoordinator(hass, entry, client)

    await eco_term_coordinator.async_config_entry_first_refresh()

    entry.runtime_data = eco_term_coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(
    hass: HomeAssistant,
    entry: EcoTermConfigEntry,
) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    return unload_ok
