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
    CONF_EMIT_LIFECYCLE_EVENTS,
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
    DEFAULT_EMIT_LIFECYCLE_EVENTS,
    DEFAULT_NAME,
    DEFAULT_POLL_INTERVAL,
    DEFAULT_URL,
    DEFAULT_WORKSPACE,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


from .config_flow_base import (  # noqa: E402
    BaseConfigFlow,
    BaseOptionsFlow,
    build_boolean_selector,
    build_number_selector,
    build_password_selector,
    build_text_selector,
    build_url_selector,
    discover_companion_entries,
)


def _discover_paseo_companions(hass: Any) -> dict[str, Any]:
    """Auto-discover configured ha-mcphub and agy_headless entries via centralized config_flow_base."""
    companions = discover_companion_entries(
        hass,
        {"mcphub": ("api_url", "api_key"), "agy_headless": ("status_url", "api_token")},
    )
    mcphub = companions.get("mcphub", {})
    agy = companions.get("agy_headless", {})
    return {
        CONF_MCPHUB_ENABLED: bool(mcphub.get("api_url")),
        CONF_MCPHUB_URL: str(mcphub.get("api_url") or "").strip().rstrip("/"),
        CONF_MCPHUB_API_KEY: str(mcphub.get("api_key") or "").strip(),
        CONF_AGY_ENABLED: bool(agy.get("status_url")),
        CONF_AGY_URL: str(agy.get("status_url") or "").strip().rstrip("/"),
        CONF_AGY_API_KEY: str(agy.get("api_token") or "").strip(),
    }


class PaseoConfigFlow(BaseConfigFlow, domain=DOMAIN):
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

                title = name or DEFAULT_NAME
                return await self.async_finish_with_privacy(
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
                vol.Required(CONF_NAME, default=DEFAULT_NAME): build_text_selector(),
                vol.Required(CONF_URL, default=DEFAULT_URL): build_url_selector(),
                vol.Optional(CONF_API_KEY): build_password_selector(),
            }
        )

        return self.async_show_start_screen(
            schema,
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle reconfiguration of an existing Paseo entry."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            url = user_input[CONF_URL].rstrip("/")
            api_key = user_input.get(CONF_API_KEY, "")
            name = user_input.get(CONF_NAME, entry.title)
            client = PaseoClient(
                url, api_key=api_key, session=async_get_clientsession(self.hass)
            )
            try:
                await client.async_get_status()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except Exception as exc:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception reconfiguring Paseo: %s", exc)
                errors["base"] = "unknown"
            else:
                return await self.async_reconfigure_entry(
                    {CONF_NAME: name, CONF_URL: url, CONF_API_KEY: api_key},
                    title=name,
                )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_NAME, default=entry.data.get(CONF_NAME, DEFAULT_NAME)
                ): build_text_selector(),
                vol.Required(
                    CONF_URL, default=entry.data.get(CONF_URL, DEFAULT_URL)
                ): build_url_selector(),
                vol.Optional(
                    CONF_API_KEY, default=entry.data.get(CONF_API_KEY, "")
                ): build_password_selector(),
            }
        )
        return self.async_show_form(
            step_id="reconfigure", data_schema=schema, errors=errors
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """Handle reauthentication request."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm updated API key for Paseo."""
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            api_key = user_input.get(CONF_API_KEY, "")
            client = PaseoClient(
                entry.data[CONF_URL],
                api_key=api_key,
                session=async_get_clientsession(self.hass),
            )
            try:
                await client.async_get_status()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return await self.async_reauth_entry({CONF_API_KEY: api_key})
        schema = vol.Schema({vol.Required(CONF_API_KEY): build_password_selector()})
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=schema, errors=errors
        )

    async def async_step_hassio(
        self, discovery_info: HassioServiceInfo
    ) -> ConfigFlowResult:
        """Handle Supervisor Add-on discovery."""
        if isinstance(discovery_info, dict):
            slug = str(
                discovery_info.get("slug")
                or discovery_info.get("addon")
                or "605cee21_paseo"
            )
            host = str(discovery_info.get("host") or slug.replace("_", "-")).strip()
        else:
            slug = str(
                getattr(discovery_info, "slug", "605cee21_paseo") or "605cee21_paseo"
            )
            host = str(
                getattr(discovery_info, "host", slug.replace("_", "-"))
                or slug.replace("_", "-")
            ).strip()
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


class PaseoOptionsFlow(BaseOptionsFlow):
    """Handle options flow for Paseo integration with categorized menus."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show categorized options menu or accept direct legacy dict submissions."""
        if user_input is not None:
            return self.async_save_options(user_input)
        return self.async_show_options_menu(
            ["ai_models", "workspace", "integrations", "polling"]
        )

    async def async_step_ai_models(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure AI task model and prompt."""
        if user_input is not None:
            return self.async_save_options(user_input)
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_AI_TASK_MODEL,
                    default=self.get_option(CONF_AI_TASK_MODEL, DEFAULT_AI_TASK_MODEL),
                ): build_text_selector(),
                vol.Optional(
                    CONF_AI_TASK_PROMPT,
                    default=self.get_option(
                        CONF_AI_TASK_PROMPT, DEFAULT_AI_TASK_PROMPT
                    ),
                ): build_text_selector(multiline=True),
            }
        )
        return self.async_show_form(step_id="ai_models", data_schema=schema)

    async def async_step_workspace(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure workspace path and execution behavior."""
        if user_input is not None:
            return self.async_save_options(user_input)
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_WORKSPACE,
                    default=self.get_option(CONF_WORKSPACE, DEFAULT_WORKSPACE),
                ): build_text_selector(),
                vol.Optional(
                    CONF_AUTO_ACCEPT,
                    default=bool(
                        self.get_option(CONF_AUTO_ACCEPT, DEFAULT_AUTO_ACCEPT)
                    ),
                ): build_boolean_selector(),
                vol.Optional(
                    CONF_AUTO_SYNC_INTEGRATIONS,
                    default=bool(self.get_option(CONF_AUTO_SYNC_INTEGRATIONS, True)),
                ): build_boolean_selector(),
                vol.Optional(
                    CONF_EMIT_LIFECYCLE_EVENTS,
                    default=bool(
                        self.get_option(
                            CONF_EMIT_LIFECYCLE_EVENTS, DEFAULT_EMIT_LIFECYCLE_EVENTS
                        )
                    ),
                ): build_boolean_selector(),
            }
        )
        return self.async_show_form(step_id="workspace", data_schema=schema)

    async def async_step_integrations(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure companion MCPHub & AGY Headless links (auto-prefilled)."""
        if user_input is not None:
            return self.async_save_options(user_input)
        discovered = _discover_paseo_companions(self.hass)
        entry_opts = self._entry.options if self._entry is not None else {}
        opts = {**discovered, **entry_opts}
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_MCPHUB_ENABLED,
                    default=bool(opts.get(CONF_MCPHUB_ENABLED, False)),
                ): build_boolean_selector(),
                vol.Optional(
                    CONF_MCPHUB_URL, default=str(opts.get(CONF_MCPHUB_URL, ""))
                ): build_url_selector(),
                vol.Optional(
                    CONF_MCPHUB_API_KEY, default=str(opts.get(CONF_MCPHUB_API_KEY, ""))
                ): build_password_selector(),
                vol.Optional(
                    CONF_AGY_ENABLED, default=bool(opts.get(CONF_AGY_ENABLED, False))
                ): build_boolean_selector(),
                vol.Optional(
                    CONF_AGY_URL, default=str(opts.get(CONF_AGY_URL, ""))
                ): build_url_selector(),
                vol.Optional(
                    CONF_AGY_API_KEY, default=str(opts.get(CONF_AGY_API_KEY, ""))
                ): build_password_selector(),
            }
        )
        return self.async_show_form(step_id="integrations", data_schema=schema)

    async def async_step_polling(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Configure polling interval."""
        if user_input is not None:
            return self.async_save_options(user_input)
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_POLL_INTERVAL,
                    default=int(
                        self.get_option(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)
                    ),
                ): build_number_selector(10, 3600, step=10, unit="s"),
            }
        )
        return self.async_show_form(step_id="polling", data_schema=schema)
