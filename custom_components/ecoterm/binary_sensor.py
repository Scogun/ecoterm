from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EcoTermConfigEntry, EcoTermCoordinator
from .entity import EcoTermEntity
from .model import Meter


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EcoTermConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up meter problem binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            EcoTermMeterProblemSensor(coordinator, meter)
            for meter in coordinator.data.meters
        ]
    )


class EcoTermMeterProblemSensor(EcoTermEntity, BinarySensorEntity):
    """Indicate whether EcoTerm reports an error for a meter."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_translation_key = "meter_problem"

    def __init__(self, coordinator: EcoTermCoordinator, meter: Meter) -> None:
        super().__init__(coordinator, meter, f"{meter.id}_problem")

    @property
    def available(self) -> bool:
        """Be unavailable when no reading exists for the meter."""
        return (
            super().available
            and self.coordinator.latest_readings.get(self._meter.id) is not None
        )

    @property
    def is_on(self) -> bool:
        """Return whether the latest reading has a device error."""
        reading = self.coordinator.latest_readings.get(self._meter.id)
        return reading.has_device_error if reading is not None else False

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose the meter error code and its decoded descriptions."""
        reading = self.coordinator.latest_readings.get(self._meter.id)
        if reading is None:
            return None

        error_text_by_bit = {
            definition.code_bit: definition.text
            for definition in self.coordinator.data.device_error_code_defs
            if definition.device_type == reading.device_error_code_type
        }
        return {
            "device_error_code_hex": reading.device_error_code_hex,
            "device_error_code_type": reading.device_error_code_type,
            "device_error_device_type_name": reading.device_error_device_type_name,
            "device_error_code_bits": reading.device_error_code_bits,
            "device_errors": [
                error_text_by_bit[bit]
                for bit in reading.device_error_code_bits
                if bit in error_text_by_bit
            ],
        }
