"""Select platform for SD Pro Smart Weather Clock."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, THEME_NAME_TO_ID, THEMES
from .coordinator import SdProClockCoordinator
from .entity import SdProClockEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: SdProClockCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SdProThemeSelect(coordinator, entry)])


class SdProThemeSelect(SdProClockEntity, SelectEntity):
    """Theme selector entity."""

    _attr_name = "Screen Theme"
    _attr_icon = "mdi:television-guide"
    _attr_options = list(THEMES.values())

    def __init__(self, coordinator: SdProClockCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_theme_select"

    @property
    def current_option(self) -> str | None:
        themes = self.coordinator.data.get("themes", [])
        for theme in themes:
            if theme.get("enabled"):
                return THEMES.get(theme.get("id"))
        return None

    async def async_select_option(self, option: str) -> None:
        theme_id = THEME_NAME_TO_ID[option]
        await self.coordinator.api.async_select_single_theme(theme_id)
        await self.coordinator.async_request_refresh()
