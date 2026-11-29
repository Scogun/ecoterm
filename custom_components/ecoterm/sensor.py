from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorEntity,
    SensorDeviceClass,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EcoTermCoordinator
from .model import Meter, MeterUnit, Reading


@dataclass(frozen=True, slots=True)
class EcoTermSensorDescription(SensorEntityDescription):
    reading_field: str = ""


SENSOR_DESCRIPTIONS = (
    EcoTermSensorDescription(
        key="reading_final_value",
        translation_key="meter_reading",
        state_class=SensorStateClass.TOTAL,
        reading_field="reading_final_value",
    ),
    EcoTermSensorDescription(
        key="value",
        translation_key="consumption",
        state_class=SensorStateClass.MEASUREMENT,
        reading_field="value",
    ),
    EcoTermSensorDescription(
        key="adjusted_value",
        translation_key="adjusted_consumption",
        state_class=SensorStateClass.MEASUREMENT,
        reading_field="adjusted_value",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up EcoTerm meter sensors."""
    coordinator: EcoTermCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        EcoTermMeterSensor(coordinator, entry, meter, description)
        for meter in coordinator.data.meters
        for description in SENSOR_DESCRIPTIONS
    ]
    async_add_entities(entities)


class EcoTermMeterSensor(CoordinatorEntity[EcoTermCoordinator], SensorEntity):
    """A sensor for one value reported by an EcoTerm meter."""

    entity_description: EcoTermSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: EcoTermCoordinator,
        entry: ConfigEntry,
        meter: Meter,
        description: EcoTermSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._meter = meter
        self._attr_unique_id = f"{entry.entry_id}_{meter.id}_{description.key}"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the Home Assistant device for this meter."""
        device_label = (
            self._meter.meter_serial_no
            or self._meter.meter_device_id
            or str(self._meter.id)
        )
        return DeviceInfo(
            identifiers={
                (
                    DOMAIN,
                    f"{self.coordinator.config_entry.entry_id}_{self._meter.id}",
                )
            },
            name=f"{self._meter.type_name} meter {device_label}",
            model=f"{self._meter.type_name}",
            serial_number=self._meter.meter_serial_no or None,
        )

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return the unit reported for this meter."""
        return self._meter.unit_symbol

    @property
    def device_class(self) -> SensorDeviceClass | None:
        """Set a physical device class only for cumulative physical units."""
        if self.entity_description.key != "reading_final_value":
            return None

        try:
            unit = MeterUnit(self._meter.meter_unit)
        except ValueError:
            return None

        if unit == MeterUnit.CUBIC_METRE:
            return SensorDeviceClass.WATER
        if unit in {
            MeterUnit.KILOWATT_HOUR,
            MeterUnit.GIGAJOULE,
            MeterUnit.MEGAWATT_HOUR,
        }:
            return SensorDeviceClass.ENERGY
        return None

    @property
    def _latest_reading(self) -> Reading | None:
        """Return the newest reading for this meter."""
        return max(
            (
                reading
                for reading in self.coordinator.data.readings
                if reading.meter_id == self._meter.id
            ),
            key=lambda reading: (
                reading.end_date,
                reading.start_date,
                reading.upload_id,
            ),
            default=None,
        )

    @property
    def native_value(self) -> float | None:
        """Return the selected value from the newest reading."""
        reading = self._latest_reading
        if reading is None:
            return None
        value = getattr(reading, self.entity_description.reading_field)
        return value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose context for the selected reading."""
        reading = self._latest_reading
        if reading is None:
            return None
        error_text_by_bit = {
            definition.code_bit: definition.text
            for definition in self.coordinator.data.device_error_code_defs
            if definition.device_type == reading.device_error_code_type
        }
        return {
            "meter_id": self._meter.id,
            "meter_type": self._meter.meter_type,
            "meter_type_name": self._meter.type_name,
            "meter_unit_code": self._meter.meter_unit,
            "meter_unit_name": self._meter.unit_name,
            "meter_confirmed": self._meter.confirmed,
            "meter_archived": self._meter.archived,
            "meter_hidden": self._meter.hidden,
            "meter_serial_number": self._meter.meter_serial_no or None,
            "building_id": self._meter.building.id,
            "building_street": self._meter.building.street,
            "building_city": self._meter.building.city,
            "building_zip": self._meter.building.zip,
            "building_category": self._meter.building.category,
            "building_status": int(self._meter.building.status),
            "building_status_flags": self._meter.building.status_flags,
            "period_start": reading.start_date,
            "period_end": reading.end_date,
            "monthly": reading.monthly,
            "is_monthly": reading.is_monthly,
            "monthly_single": reading.monthly_single,
            "no_data": reading.no_data,
            "partial_no_data": reading.partial_no_data,
            "archived": reading.archived,
            "has_error": reading.has_device_error,
            "reported_has_error": reading.has_error,
            "device_error_code_hex": reading.device_error_code_hex,
            "device_error_code_type": reading.device_error_code_type,
            "device_error_device_type_name": reading.device_error_device_type_name,
            "device_error_code_bits": reading.device_error_code_bits,
            "device_errors": [
                error_text_by_bit[bit]
                for bit in reading.device_error_code_bits
                if bit in error_text_by_bit
            ],
            "reading_initial_value": reading.reading_initial_value,
            "reading_final_value": reading.reading_final_value,
            "consumption": reading.value,
            "adjusted_consumption": reading.adjusted_value,
            "auxiliary_value": reading.reading_aux_value,
        }
