from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EcoTermConfigEntry, EcoTermCoordinator
from .entity import EcoTermEntity
from .model import Meter, MeterUnit, Reading


@dataclass(frozen=True, kw_only=True)
class EcoTermSensorDescription(SensorEntityDescription):
    value_fn: Callable[[Reading], float | date | datetime | None]


SENSOR_DESCRIPTIONS = (
    EcoTermSensorDescription(
        key="reading_final_value",
        translation_key="meter_reading",
        state_class=SensorStateClass.TOTAL,
        value_fn=lambda reading: reading.reading_final_value,
    ),
    EcoTermSensorDescription(
        key="value",
        translation_key="consumption",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda reading: reading.value,
    ),
    EcoTermSensorDescription(
        key="adjusted_value",
        translation_key="adjusted_consumption",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda reading: reading.adjusted_value,
    ),
    EcoTermSensorDescription(
        key="period_start",
        translation_key="period_start",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda reading: _reading_date(reading.start_date),
    ),
    EcoTermSensorDescription(
        key="period_end",
        translation_key="period_end",
        device_class=SensorDeviceClass.DATE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda reading: _reading_date(reading.end_date),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EcoTermConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up EcoTerm meter sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            EcoTermMeterSensor(coordinator, meter, description)
            for meter in coordinator.data.meters
            for description in SENSOR_DESCRIPTIONS
        ]
    )


def _reading_date(value: str) -> date:
    """Return the calendar date from an API ISO date-time."""
    return datetime.fromisoformat(value.replace("Z", "+00:00")).date()


class EcoTermMeterSensor(EcoTermEntity, SensorEntity):
    """A meter value or diagnostic period date reported by EcoTerm."""

    entity_description: EcoTermSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: EcoTermCoordinator,
        meter: Meter,
        description: EcoTermSensorDescription,
    ) -> None:
        super().__init__(coordinator, meter, f"{meter.id}_{description.key}")
        self.entity_description = description

    @property
    def native_unit_of_measurement(self) -> str | None:
        """Return the meter unit for numeric sensors."""
        if self.entity_description.device_class == SensorDeviceClass.DATE:
            return None
        return self._meter.unit_symbol

    @property
    def device_class(self) -> SensorDeviceClass | None:
        """Set a physical class on cumulative physical meter readings."""
        if self.entity_description.device_class is not None:
            return self.entity_description.device_class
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
    def native_value(self) -> float | date | datetime | None:
        """Return the selected value from the newest reading."""
        reading = self.coordinator.latest_readings.get(self._meter.id)
        if reading is None:
            return None
        return self.entity_description.value_fn(reading)
