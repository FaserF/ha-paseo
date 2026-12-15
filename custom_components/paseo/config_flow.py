"""Config flow for the Paseo integration."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

if TYPE_CHECKING:
    from homeassistant.helpers.service_info.hassio import HassioServiceInfo

from .client import CannotConnect, InvalidAuth, PaseoClient
from .const import (
    CONF_AGY_API_KEY,
    CONF_AGY_ENABLED,
    CONF_AGY_URL,
    CONF_AI_TASK_MODEL,
    CONF_AI_TASK_PROMPT,
    CONF_API_KEY,
    CONF_AUTO_ACCEPT,
    CONF_AUTO_SYNC_INTEGRATIONS,
    CONF_MCPHUB_API_KEY,
    CONF_MCPHUB_ENABLED,
    CONF_MCPHUB_URL,
    CONF_NAME,
    CONF_POLL_INTERVAL,
    CONF_URL,
    CONF_WORKSPACE,
    DEFAULT_AI_TASK_MODEL,
    DEFAULT_AI_TASK_PROMPT,
    DEFAULT_AUTO_ACCEPT,
    DEFAULT_NAME,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_URL,
    DEFAULT_WORKSPACE,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _discover_paseo_companions(hass: Any) -> dict[str, Any]:
    """Auto-discover configured ha-mcphub and agy_headless entries in Home Assistant."""
    discovered: dict[str, Any] = {
        CONF_MCPHUB_ENABLED: False,
        CONF_MCPHUB_URL: "",
        CONF_MCPHUB_API_KEY: "",
        CONF_AGY_ENABLED: False,
        CONF_AGY_URL: "",
        CONF_AGY_API_KEY: "",
    }
    if hass is None:
        return discovered
    for entry in hass.config_entries.async_entries("mcphub"):
        cfg = {**entry.data, **entry.options}
        url = str(cfg.get("api_url") or "").strip().rstrip("/")
        if url:
            discovered[CONF_MCPHUB_ENABLED] = True
            discovered[CONF_MCPHUB_URL] = url
            discovered[CONF_MCPHUB_API_KEY] = str(cfg.get("api_key") or "").strip()
            break
    for entry in hass.config_entries.async_entries("agy_headless"):
        cfg = {**entry.data, **entry.options}
        url = str(cfg.get("status_url") or "").strip().rstrip("/")
        if url:
            discovered[CONF_AGY_ENABLED] = True
            discovered[CONF_AGY_URL] = url
            discovered[CONF_AGY_API_KEY] = str(cfg.get("api_token") or "").strip()
            break
    return discovered


class PaseoConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Paseo."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            url = user_input[CONF_URL].rstrip("/")
            api_key = user_input.get(CONF_API_KEY)
            name = user_input.get(CONF_NAME, DEFAULT_NAME)

            session = async_get_clientsession(self.hass)
            client = PaseoClient(url, api_key=api_key, session=session)

            try:
                status = await client.async_get_status()
                server_id = status.get("serverId")
                hostname = status.get("hostname", name)

                if server_id:
                    await self.async_set_unique_id(server_id)
                    self._abort_if_unique_id_configured()

                title = name if name != DEFAULT_NAME else hostname
                return self.async_create_entry(
                    title=title,
                    data={
                        CONF_URL: url,
                        CONF_API_KEY: api_key,
                        CONF_NAME: title,
                        "server_id": server_id,
                        "hostname": hostname,
                    },
                    options={
                        CONF_AI_TASK_MODEL: DEFAULT_AI_TASK_MODEL,
                        CONF_AI_TASK_PROMPT: DEFAULT_AI_TASK_PROMPT,
                        CONF_WORKSPACE: DEFAULT_WORKSPACE,
                        CONF_AUTO_ACCEPT: DEFAULT_AUTO_ACCEPT,
                        CONF_POLL_INTERVAL: DEFAULT_POLL_INTERVAL,
                    },
                )
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception as exc:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception connecting to Paseo: %s", exc)
                errors["base"] = "unknown"

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_URL, default=DEFAULT_URL): str,
                vol.Optional(CONF_API_KEY): str,
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )

    async def async_step_hassio(
        self, discovery_info: HassioServiceInfo
    ) -> ConfigFlowResult:
        """Handle Supervisor Add-on discovery."""
        if isinstance(discovery_info, dict):
            slug = str(discovery_info.get("slug") or discovery_info.get("addon") or "605cee21_paseo")
            host = str(discovery_info.get("host") or slug.replace("_", "-")).strip()
        else:
            slug = str(getattr(discovery_info, "slug", "605cee21_paseo") or "605cee21_paseo")
            host = str(getattr(discovery_info, "host", slug.replace("_", "-")) or slug.replace("_", "-")).strip()
        url = f"http://{host}:6767"
        name = "Paseo (HA Add-on)"

        await self.async_set_unique_id(f"{slug}_addon")
        self._abort_if_unique_id_configured()

        return await self.async_step_user(
            {
                CONF_NAME: name,
                CONF_URL: url,
                CONF_API_KEY: "",
            }
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> PaseoOptionsFlow:
        """Get the options flow for this handler."""
        return PaseoOptionsFlow(config_entry)


class PaseoOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Paseo integration."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        discovered = _discover_paseo_companions(self.hass)
        options = {**discovered, **self.config_entry.options}

        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_AI_TASK_MODEL,
                    default=options.get(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL),
                ): str,
                vol.Optional(
                    CONF_AI_TASK_PROMPT,
                    default=options.get(CONF_AI_TASK_PROMPT, DEFAULT_AI_TASK_PROMPT),
                ): str,
                vol.Optional(
                    CONF_WORKSPACE,
                    default=options.get(CONF_WORKSPACE, DEFAULT_WORKSPACE),
                ): str,
                vol.Optional(
                    CONF_AUTO_ACCEPT,
                    default=options.get(CONF_AUTO_ACCEPT, DEFAULT_AUTO_ACCEPT),
                ): bool,
                vol.Optional(
                    CONF_POLL_INTERVAL,
                    default=options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=10, max=3600)),
                vol.Optional(
                    CONF_AUTO_SYNC_INTEGRATIONS,
                    default=options.get(CONF_AUTO_SYNC_INTEGRATIONS, True),
                ): bool,
                vol.Optional(
                    CONF_MCPHUB_ENABLED,
                    default=options.get(CONF_MCPHUB_ENABLED, False),
                ): bool,
                vol.Optional(
                    CONF_MCPHUB_URL,
                    default=options.get(CONF_MCPHUB_URL, ""),
                ): str,
                vol.Optional(
                    CONF_MCPHUB_API_KEY,
                    default=options.get(CONF_MCPHUB_API_KEY, ""),
                ): str,
                vol.Optional(
                    CONF_AGY_ENABLED,
                    default=options.get(CONF_AGY_ENABLED, False),
                ): bool,
                vol.Optional(
                    CONF_AGY_URL,
                    default=options.get(CONF_AGY_URL, ""),
                ): str,
                vol.Optional(
                    CONF_AGY_API_KEY,
                    default=options.get(CONF_AGY_API_KEY, ""),
                ): str,
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
