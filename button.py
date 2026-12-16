"""Button platform for SD Pro Smart Weather Clock."""

from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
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
    async_add_entities([SdProRestartButton(coordinator, entry)])


class SdProRestartButton(SdProClockEntity, ButtonEntity):
    """Reboot clock button."""

    _attr_name = "Restart"
    _attr_device_class = ButtonDeviceClass.RESTART

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_restart"

    async def async_press(self) -> None:
        await self.coordinator.api.async_restart()
