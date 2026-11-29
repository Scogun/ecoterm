from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_API_KEY
from homeassistant.core import HomeAssistant

from .coordinator import EcoTermConfigEntry

TO_REDACT = {
    CONF_API_KEY,
    "user_key",
    "id",
    "meter_id",
    "meter_serial_no",
    "serial_number",
    "meter_device_id",
    "building_id",
    "location_id",
    "street",
    "city",
    "zip",
    "utility_no",
    "utility_no_2",
    "import_address",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: EcoTermConfigEntry
) -> dict[str, Any]:
    """Return redacted integration data for troubleshooting."""
    coordinator = entry.runtime_data
    return {
        "config": async_redact_data(
            {CONF_API_KEY: entry.unique_id, **entry.data}, TO_REDACT
        ),
        "data": async_redact_data(asdict(coordinator.data), TO_REDACT),
    }
