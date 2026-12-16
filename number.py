"""Number platform for SD Pro Smart Weather Clock."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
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
    async_add_entities(
        [
            SdProBrightnessNumber(coordinator, entry, "Brightness", "brightness", "lcd_brightness", 2),
            SdProBrightnessNumber(
                coordinator, entry, "Night Brightness", "nightbrightness", "nightbrightness", 1
            ),
        ]
    )


class SdProBrightnessNumber(SdProClockEntity, NumberEntity):
    """Brightness slider entity."""

    _attr_native_max_value = 99
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER
    _attr_icon = "mdi:brightness-6"

    def __init__(
        self,
        coordinator: SdProClockCoordinator,
        entry: ConfigEntry,
        name: str,
        config_key: str,
        api_key: str,
        min_val: int,
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = name
        self._attr_unique_id = f"{entry.entry_id}_{api_key}"
        self._attr_native_min_value = min_val
        self._config_key = config_key
        self._api_key = api_key

    @property
    def native_value(self) -> float | None:
        val = self.coordinator.data.get("config", {}).get(self._config_key)
        return float(val) if val is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.api.async_set(self._api_key, int(value))
        await self.coordinator.async_request_refresh()
