from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession

from .api import EcoTermApiClient
from .const import DOMAIN
from .coordinator import EcoTermCoordinator

async def async_setup_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
) -> bool:

    client = EcoTermApiClient(entry.unique_id, async_create_clientsession(hass))
    eco_term_coordinator = EcoTermCoordinator(hass, entry, client)

    await eco_term_coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = eco_term_coordinator
    await hass.config_entries.async_forward_entry_setups(entry, ["sensor"])

    return True

async def async_unload_entry(
        hass: HomeAssistant,
        entry: ConfigEntry,
) -> bool:

    unload_ok = await hass.config_entries.async_unload_platforms(entry, ["sensor"])
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)

    return unload_ok
