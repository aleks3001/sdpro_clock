"""DataUpdateCoordinator for SD Pro Smart Weather Clock."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SdProClockApi, SdProClockApiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class SdProClockCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator polling /config, /theme/list, and /photo/list."""

    def __init__(self, hass: HomeAssistant, api: SdProClockApi) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{api.host}",
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.api = api
        self.last_payload_hash: str | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            config, themes_data, photos_data = await asyncio.gather(
                self.api.async_get_config(),
                self.api.async_get_themes(),
                self.api.async_get_photos(),
            )
        except SdProClockApiError as err:
            raise UpdateFailed(f"Error communicating with clock: {err}") from err

        return {
            "config": config,
            "themes": themes_data.get("themes", []),
            "theme_interval": themes_data.get("interval"),
            "photos": photos_data.get("files", []),
            "storage_total": photos_data.get("total", 0),
            "storage_used": photos_data.get("used", 0),
        }
