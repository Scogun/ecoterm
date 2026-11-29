from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EcoTermCoordinator
from .model import Meter


def _device_info(meter: Meter) -> DeviceInfo:
    """Build stable device metadata for a meter."""
    device_label = meter.meter_serial_no or meter.meter_device_id or str(meter.id)
    return DeviceInfo(
        identifiers={(DOMAIN, str(meter.id))},
        name=f"{meter.type_name} meter {device_label}",
        manufacturer="EcoTerm",
        model=meter.type_name,
        serial_number=meter.meter_serial_no or None,
    )


class EcoTermEntity(CoordinatorEntity[EcoTermCoordinator]):
    """Common coordinator entity behavior for EcoTerm meters."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: EcoTermCoordinator,
        meter: Meter,
        unique_id: str,
    ) -> None:
        super().__init__(coordinator)
        self._meter = meter
        self._attr_unique_id = unique_id
        self._attr_device_info = _device_info(meter)

    @property
    def available(self) -> bool:
        """Be unavailable if the latest API response no longer has this meter."""
        return (
            super().available
            and self._meter.id in self.coordinator.available_meter_ids
        )
