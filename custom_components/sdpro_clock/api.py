"""Async HTTP client for SD Pro Smart Weather Clock."""

from __future__ import annotations

import asyncio
import re
from typing import Any

import aiohttp


class SdProClockApiError(Exception):
    """Raised when communication with the clock fails."""


def sanitize_filename(filename: str, default_ext: str = ".jpg") -> str:
    """Match firmware generateSafeName(): [a-zA-Z0-9_-], max 20 chars + extension."""
    if "." in filename:
        base, ext = filename.rsplit(".", 1)
        ext = f".{ext.lower()}"
    else:
        base, ext = filename, default_ext

    base = re.sub(r"[^a-zA-Z0-9_\-]", "", base) or "image"
    return f"{base[:20]}{ext}"


class SdProClockApi:
    """Client to communicate with SD Pro Smart Weather Clock."""

    def __init__(self, host: str, session: aiohttp.ClientSession) -> None:
        self._host = host.strip().removeprefix("http://").removeprefix("https://").rstrip("/")
        self._session = session
        self._base_url = f"http://{self._host}"
        self._timeout = aiohttp.ClientTimeout(total=10)

    @property
    def host(self) -> str:
        return self._host

    async def _get_json(self, path: str) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        try:
            async with self._session.get(url, timeout=self._timeout) as resp:
                resp.raise_for_status()
                return await resp.json(content_type=None)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise SdProClockApiError(f"GET {path} failed: {err}") from err

    async def _get_text(self, path: str, params: dict[str, Any] | None = None) -> str:
        url = f"{self._base_url}{path}"
        try:
            async with self._session.get(url, params=params, timeout=self._timeout) as resp:
                resp.raise_for_status()
                return await resp.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SdProClockApiError(f"GET {path} failed: {err}") from err

    async def async_get_config(self) -> dict[str, Any]:
        """Fetch device configuration from /config."""
        return await self._get_json("/config")

    async def async_get_themes(self) -> dict[str, Any]:
        """Fetch theme states from /theme/list."""
        return await self._get_json("/theme/list")

    async def async_get_photos(self) -> dict[str, Any]:
        """Fetch uploaded files list from /photo/list."""
        return await self._get_json("/photo/list")

    async def async_set(self, key: str, value: Any) -> None:
        """Set a configuration key via /api/set."""
        await self._get_text("/api/set", params={"key": key, "value": str(value)})

    async def async_toggle_theme(self, theme_id: int, enabled: bool) -> None:
        """Enable or disable a specific theme via /theme/toggle."""
        await self._get_text(
            "/theme/toggle",
            params={"id": theme_id, "state": 1 if enabled else 0},
        )

    async def async_select_single_theme(self, target_id: int) -> None:
        """Enable target theme first, then disable all others to prevent blank screen."""
        await self.async_toggle_theme(target_id, True)
        for tid in range(7):
            if tid != target_id:
                await self.async_toggle_theme(tid, False)

    async def async_upload_photo(
        self, image_bytes: bytes, filename: str = "ha_status.jpg"
    ) -> str:
        """Upload a 240x240 JPEG image via POST /photo/upload."""
        safe_name = sanitize_filename(filename, ".jpg")
        url = f"{self._base_url}/photo/upload"
        form = aiohttp.FormData()
        form.add_field(
            "file",
            image_bytes,
            filename=safe_name,
            content_type="image/jpeg",
        )
        try:
            async with self._session.post(
                url, data=form, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                resp.raise_for_status()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SdProClockApiError(f"POST /photo/upload failed: {err}") from err
        return safe_name

    async def async_toggle_photo(self, filename: str, enabled: bool) -> None:
        """Include or exclude a file in the /photo slideshow."""
        await self._get_text(
            "/photo/toggle",
            params={"name": filename, "state": 1 if enabled else 0},
        )

    async def async_delete_photo(self, filename: str) -> None:
        """Delete a file from /photo storage."""
        await self._get_text("/photo/delete", params={"name": filename})

    async def async_set_photo_interval(self, seconds: int) -> None:
        """Set slideshow switch interval in seconds."""
        await self._get_text("/photo/interval", params={"val": int(seconds)})

    async def async_restart(self) -> None:
        """Reboot the device via /restart."""
        try:
            async with self._session.get(
                f"{self._base_url}/restart", timeout=aiohttp.ClientTimeout(total=5)
            ):
                pass
        except (aiohttp.ClientError, asyncio.TimeoutError):
            pass
