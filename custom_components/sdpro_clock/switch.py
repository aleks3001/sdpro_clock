"""Switch platform for SD Pro Smart Weather Clock."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import SdProClockCoordinator
from .entity import SdProClockEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SdProClockCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SdProNightModeSwitch(coordinator, entry)])


class SdProNightModeSwitch(SdProClockEntity, SwitchEntity):
    """Night mode switch."""

    _attr_name = "Night Mode"
    _attr_icon = "mdi:weather-night"

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_nightmode"

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data.get("config", {}).get("nightmode"))

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.api.async_set("nightmode", 1)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.api.async_set("nightmode", 0)
        await self.coordinator.async_request_refresh()
