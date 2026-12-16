"""Config flow for SD Pro Smart Weather Clock."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SdProClockApi, SdProClockApiError
from .const import CONF_HOST, DOMAIN


class SdProClockConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for SD Pro Smart Weather Clock."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            session = async_get_clientsession(self.hass)
            api = SdProClockApi(host, session)

            try:
                await api.async_get_config()
            except SdProClockApiError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(api.host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"SD Pro Clock ({api.host})",
                    data={CONF_HOST: api.host},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required(CONF_HOST, default="192.168.1.147"): str}),
            errors=errors,
        )
