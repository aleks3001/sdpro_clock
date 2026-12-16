"""The SD Pro Smart Weather Clock integration."""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import SdProClockApi, SdProClockApiError
from .const import CONF_HOST, DEFAULT_IMAGE_NAME, DOMAIN, PHOTO_THEME_ID
from .coordinator import SdProClockCoordinator
from .renderer import render_dashboard_jpeg

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.NUMBER,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.BUTTON,
]

SERVICE_RENDER_DASHBOARD = "render_dashboard"
SERVICE_DELETE_PHOTO = "delete_photo"

ROW_SCHEMA = vol.Schema(
    {
        vol.Required("label"): cv.string,
        vol.Required("value"): cv.string,
        vol.Optional("color", default="#FFFFFF"): cv.string,
    }
)

RENDER_SERVICE_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Optional("title", default="HOME ASSISTANT"): cv.string,
        vol.Optional("accent_color", default="#00E676"): cv.string,
        vol.Optional("background_color", default="#0D1117"): cv.string,
        vol.Optional("show_time", default=True): cv.boolean,
        vol.Optional("rows", default=[]): vol.All(cv.ensure_list, [ROW_SCHEMA]),
        vol.Optional("footer", default=""): cv.string,
        vol.Optional("filename", default=DEFAULT_IMAGE_NAME): cv.string,
        vol.Optional("solo_photo", default=True): cv.boolean,
        vol.Optional("switch_to_photo", default=True): cv.boolean,
        vol.Optional("force", default=False): cv.boolean,
    }
)

DELETE_PHOTO_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("filename"): cv.string,
    }
)


def _resolve_targets(
    hass: HomeAssistant, entry_id: str | None
) -> list[SdProClockCoordinator]:
    coordinators: dict[str, SdProClockCoordinator] = hass.data.get(DOMAIN, {})
    if not coordinators:
        raise HomeAssistantError("No SD Pro Smart Weather Clock devices configured")
    if entry_id:
        if entry_id not in coordinators:
            raise HomeAssistantError(f"Unknown entry_id: {entry_id}")
        return [coordinators[entry_id]]
    return list(coordinators.values())


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the SD Pro Smart Weather Clock domain and register services."""
    hass.data.setdefault(DOMAIN, {})

    async def handle_render_dashboard(call: ServiceCall) -> None:
        targets = _resolve_targets(hass, call.data.get("entry_id"))

        payload: dict[str, Any] = {
            "title": call.data["title"],
            "accent_color": call.data["accent_color"],
            "background_color": call.data["background_color"],
            "show_time": call.data["show_time"],
            "rows": call.data["rows"],
            "footer": call.data["footer"],
        }
        payload_hash = hashlib.sha256(
            json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()

        filename: str = call.data["filename"]
        solo_photo: bool = call.data["solo_photo"]
        switch_to_photo: bool = call.data["switch_to_photo"]
        force: bool = call.data["force"]

        jpeg_bytes: bytes | None = None

        for coordinator in targets:
            if not force and coordinator.last_payload_hash == payload_hash:
                _LOGGER.debug("Skipping upload to %s: content unchanged", coordinator.api.host)
                continue

            if jpeg_bytes is None:
                jpeg_bytes = await hass.async_add_executor_job(
                    render_dashboard_jpeg,
                    payload["title"],
                    payload["accent_color"],
                    payload["background_color"],
                    payload["show_time"],
                    payload["rows"],
                    payload["footer"],
                    240,
                    240,
                    80,
                )

            try:
                uploaded_name = await coordinator.api.async_upload_photo(
                    jpeg_bytes, filename=filename
                )
                coordinator.last_payload_hash = payload_hash

                await coordinator.api.async_toggle_photo(uploaded_name, True)

                if solo_photo:
                    photos = coordinator.data.get("photos", []) if coordinator.data else []
                    for item in photos:
                        other_name = item.get("name")
                        if (
                            other_name
                            and other_name != uploaded_name
                            and item.get("enabled", True)
                        ):
                            await coordinator.api.async_toggle_photo(other_name, False)

                if switch_to_photo:
                    themes = coordinator.data.get("themes", []) if coordinator.data else []
                    enabled_ids = [t["id"] for t in themes if t.get("enabled")]
                    if enabled_ids != [PHOTO_THEME_ID]:
                        await coordinator.api.async_select_single_theme(PHOTO_THEME_ID)

                await coordinator.async_request_refresh()
            except SdProClockApiError as err:
                raise HomeAssistantError(f"Failed to push dashboard: {err}") from err

    async def handle_delete_photo(call: ServiceCall) -> None:
        targets = _resolve_targets(hass, call.data.get("entry_id"))
        filename: str = call.data["filename"]
        for coordinator in targets:
            try:
                await coordinator.api.async_delete_photo(filename)
                if filename == DEFAULT_IMAGE_NAME:
                    coordinator.last_payload_hash = None
                await coordinator.async_request_refresh()
            except SdProClockApiError as err:
                raise HomeAssistantError(f"Failed to delete photo: {err}") from err

    if not hass.services.has_service(DOMAIN, SERVICE_RENDER_DASHBOARD):
        hass.services.async_register(
            DOMAIN,
            SERVICE_RENDER_DASHBOARD,
            handle_render_dashboard,
            schema=RENDER_SERVICE_SCHEMA,
        )

    if not hass.services.has_service(DOMAIN, SERVICE_DELETE_PHOTO):
        hass.services.async_register(
            DOMAIN,
            SERVICE_DELETE_PHOTO,
            handle_delete_photo,
            schema=DELETE_PHOTO_SCHEMA,
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up SD Pro Smart Weather Clock from a config entry."""
    session = async_get_clientsession(hass)
    api = SdProClockApi(entry.data[CONF_HOST], session)
    coordinator = SdProClockCoordinator(hass, api)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return unload_ok
