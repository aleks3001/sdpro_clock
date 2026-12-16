"""Sensor platform for SD Pro Smart Weather Clock."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfInformation
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SdProClockCoordinator
from .entity import SdProClockEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SdProClockCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            SdProFreeSpaceSensor(coordinator, entry),
            SdProActiveThemesSensor(coordinator, entry),
        ]
    )


class SdProFreeSpaceSensor(SdProClockEntity, SensorEntity):
    """Free flash storage sensor."""

    _attr_name = "Free Storage"
    _attr_device_class = SensorDeviceClass.DATA_SIZE
    _attr_native_unit_of_measurement = UnitOfInformation.KILOBYTES
    _attr_suggested_display_precision = 0

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_free_space"

    @property
    def native_value(self) -> float | None:
        free_bytes = self.coordinator.data.get("config", {}).get("freespace")
        if free_bytes is None:
            return None
        return round(float(free_bytes) / 1024, 1)


class SdProActiveThemesSensor(SdProClockEntity, SensorEntity):
    """Currently enabled themes sensor."""

    _attr_name = "Enabled Themes"
    _attr_icon = "mdi:monitor-dashboard"

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_enabled_themes"

    @property
    def native_value(self) -> str:
        themes = self.coordinator.data.get("themes", [])
        enabled = [t["name"] for t in themes if t.get("enabled")]
        return ", ".join(enabled) if enabled else "None"
