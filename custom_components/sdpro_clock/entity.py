"""Base entity for SD Pro Smart Weather Clock."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import SdProClockCoordinator


class SdProClockEntity(CoordinatorEntity[SdProClockCoordinator]):
    """Base entity linked to a clock device."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"SD Pro Clock ({coordinator.api.host})",
            manufacturer="SD Pro",
            model="Smart Weather Clock",
            configuration_url=f"http://{coordinator.api.host}",
        )
