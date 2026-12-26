"""Custom services for the Paseo integration."""

from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .client import PaseoClient
from .const import (
    DOMAIN,
    SERVICE_CREATE_AGENT,
    SERVICE_EXECUTE_TASK,
    SERVICE_LIST_SERVERS,
    SERVICE_REFRESH_STATUS,
    SERVICE_RESPOND_PERMISSION,
    SERVICE_SEND_PROMPT,
    SERVICE_STOP_AGENT,
    SERVICE_SYNC_INTEGRATIONS,
    SERVICE_VALIDATE_CONFIG,
)
from .coordinator import PaseoDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)

SCHEMA_CREATE_AGENT = vol.Schema(
    {
        vol.Required("title"): cv.string,
        vol.Required("prompt"): cv.string,
        vol.Optional("workspace", default="/config"): cv.string,
        vol.Optional("role", default="code"): vol.In(["code", "plan", "build", "ask"]),
        vol.Optional("provider"): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SCHEMA_SEND_PROMPT = vol.Schema(
    {
        vol.Required("agent_id"): cv.string,
        vol.Required("prompt"): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SCHEMA_STOP_AGENT = vol.Schema(
    {
        vol.Required("agent_id"): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SCHEMA_RESPOND_PERMISSION = vol.Schema(
    {
        vol.Required("agent_id"): cv.string,
        vol.Required("request_id"): cv.string,
        vol.Optional("behavior", default="allow"): vol.In(["allow", "deny"]),
        vol.Optional("message", default=""): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SCHEMA_EXECUTE_TASK = vol.Schema(
    {
        vol.Required("prompt"): cv.string,
        vol.Optional("title", default="Home Assistant Automation Task"): cv.string,
        vol.Optional("workspace"): cv.string,
        vol.Optional("role", default="code"): cv.string,
        vol.Optional("config_entry_id"): cv.string,
    }
)

SCHEMA_TARGET = vol.Schema(
    {
        vol.Optional("config_entry_id"): cv.string,
    }
)


def _get_entry_client(
    hass: HomeAssistant, call: ServiceCall
) -> tuple[PaseoClient, PaseoDataUpdateCoordinator]:
    """Retrieve the targeted PaseoClient and coordinator."""
    entries = hass.data.get(DOMAIN, {})
    if not entries:
        raise HomeAssistantError("No Paseo instances are configured.")

    entry_id = call.data.get("config_entry_id")
    if entry_id:
        if entry_id not in entries:
            raise HomeAssistantError(f"Paseo config entry '{entry_id}' not found.")
        return entries[entry_id]["client"], entries[entry_id]["coordinator"]

    # Default to first available entry
    first_entry_id = next(iter(entries))
    return entries[first_entry_id]["client"], entries[first_entry_id]["coordinator"]


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register Paseo services with Home Assistant."""

    async def handle_create_agent(call: ServiceCall) -> None:
        """Handle spawning an autonomous Paseo agent."""
        client, coordinator = _get_entry_client(hass, call)
        title = call.data["title"]
        prompt = call.data["prompt"]
        workspace = call.data.get("workspace", "/config")
        role = call.data.get("role", "code")
        provider = call.data.get("provider")

        _LOGGER.info("Spawning Paseo agent: '%s' in workspace '%s'", title, workspace)
        await client.async_create_agent(
            title=title,
            initial_prompt=prompt,
            workspace=workspace,
            role=role,
            provider=provider,
        )
        await coordinator.async_request_refresh()

    async def handle_send_prompt(call: ServiceCall) -> None:
        """Handle sending a message to a running agent."""
        client, coordinator = _get_entry_client(hass, call)
        agent_id = call.data["agent_id"]
        prompt = call.data["prompt"]

        _LOGGER.info("Sending prompt to Paseo agent '%s'", agent_id)
        await client.async_send_agent_prompt(agent_id=agent_id, prompt=prompt)
        await coordinator.async_request_refresh()

    async def handle_respond_permission(call: ServiceCall) -> None:
        """Handle responding to a pending Paseo permission request."""
        client, coordinator = _get_entry_client(hass, call)
        await client.async_respond_permission(
            agent_id=call.data["agent_id"],
            request_id=call.data["request_id"],
            behavior=call.data.get("behavior", "allow"),
            message=call.data.get("message", ""),
        )
        await coordinator.async_request_refresh()

    async def handle_stop_agent(call: ServiceCall) -> None:
        """Handle stopping an active agent."""
        client, coordinator = _get_entry_client(hass, call)
        agent_id = call.data["agent_id"]

        _LOGGER.info("Stopping Paseo agent '%s'", agent_id)
        await client.async_stop_agent(agent_id=agent_id)
        await coordinator.async_request_refresh()

    async def handle_execute_task(call: ServiceCall) -> None:
        """Handle executing an autonomous smart home coding task."""
        client, coordinator = _get_entry_client(hass, call)
        title = call.data.get("title", "Home Assistant Automation Task")
        prompt = call.data["prompt"]
        workspace = call.data.get("workspace", "/config")
        role = call.data.get("role", "code")

        _LOGGER.info("Executing Paseo AI Task '%s'", title)
        await client.async_create_agent(
            title=title,
            initial_prompt=prompt,
            workspace=workspace,
            role=role,
        )
        await coordinator.async_request_refresh()

    async def handle_validate_config(call: ServiceCall) -> None:
        """Handle triggering configuration validation."""
        _, coordinator = _get_entry_client(hass, call)
        _LOGGER.info("Triggering Home Assistant configuration check via Paseo")
        try:
            await hass.services.async_call("homeassistant", "check_config")
        except Exception as exc:  # noqa: BLE001
            _LOGGER.warning("Could not invoke native check_config: %s", exc)
        await coordinator.async_request_refresh()

    async def handle_refresh_status(call: ServiceCall) -> None:
        """Handle forcing coordinator refresh."""
        _, coordinator = _get_entry_client(hass, call)
        await coordinator.async_request_refresh()

    async def handle_list_servers(call: ServiceCall) -> dict[str, object]:
        """Return all configured Paseo instances for multi-server discovery."""
        servers: list[dict[str, object]] = []
        for entry in hass.config_entries.async_entries(DOMAIN):
            cfg = {**entry.data, **entry.options}
            url = str(cfg.get("url") or "").strip().rstrip("/")
            rt = hass.data.get(DOMAIN, {}).get(entry.entry_id) or {}
            coord = rt.get("coordinator")
            servers.append(
                {
                    "id": entry.entry_id,
                    "name": entry.title or url or entry.entry_id,
                    "base_url": url,
                    "api_token": str(cfg.get("api_key") or ""),
                    "is_online": bool(getattr(coord, "last_update_success", True))
                    if coord
                    else True,
                }
            )
        return {"servers": servers}

    async def handle_sync_integrations(call: ServiceCall) -> None:
        """Auto-discover and sync companion MCPHub & Antigravity Headless endpoints."""
        from homeassistant.helpers.aiohttp_client import async_get_clientsession

        from .config_flow import _discover_paseo_companions
        from .const import (
            CONF_AGY_API_KEY,
            CONF_AGY_ENABLED,
            CONF_AGY_URL,
            CONF_AUTO_SYNC_INTEGRATIONS,
            CONF_MCPHUB_API_KEY,
            CONF_MCPHUB_ENABLED,
            CONF_MCPHUB_URL,
        )

        discovered = _discover_paseo_companions(hass)
        session = async_get_clientsession(hass)
        for entry in hass.config_entries.async_entries(DOMAIN):
            cfg = {**discovered, **entry.data, **entry.options}
            if not cfg.get(CONF_AUTO_SYNC_INTEGRATIONS, True):
                continue
            url = str(cfg.get("url") or "").strip().rstrip("/")
            if not url:
                continue
            payload = {
                "mcphub": {
                    "enabled": bool(cfg.get(CONF_MCPHUB_ENABLED, False)),
                    "url": str(cfg.get(CONF_MCPHUB_URL) or "").strip(),
                    "api_key": str(cfg.get(CONF_MCPHUB_API_KEY) or "").strip(),
                },
                "agy": {
                    "enabled": bool(cfg.get(CONF_AGY_ENABLED, False)),
                    "url": str(cfg.get(CONF_AGY_URL) or "").strip(),
                    "api_key": str(cfg.get(CONF_AGY_API_KEY) or "").strip(),
                },
            }
            headers = {"Content-Type": "application/json"}
            if cfg.get("api_key"):
                headers["Authorization"] = f"Bearer {cfg['api_key']}"
            try:
                await session.post(
                    f"{url}/api/integrations-sync",
                    json=payload,
                    headers=headers,
                    timeout=8,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug(
                    "Paseo companion sync skipped for %s: %s", entry.title, err
                )

    for name, handler, schema in [
        (SERVICE_CREATE_AGENT, handle_create_agent, SCHEMA_CREATE_AGENT),
        (SERVICE_SEND_PROMPT, handle_send_prompt, SCHEMA_SEND_PROMPT),
        (SERVICE_STOP_AGENT, handle_stop_agent, SCHEMA_STOP_AGENT),
        (SERVICE_RESPOND_PERMISSION, handle_respond_permission, SCHEMA_RESPOND_PERMISSION),
        (SERVICE_EXECUTE_TASK, handle_execute_task, SCHEMA_EXECUTE_TASK),
        (SERVICE_VALIDATE_CONFIG, handle_validate_config, SCHEMA_TARGET),
        (SERVICE_REFRESH_STATUS, handle_refresh_status, SCHEMA_TARGET),
        (SERVICE_SYNC_INTEGRATIONS, handle_sync_integrations, SCHEMA_TARGET),
    ]:
        if hass.services.has_service(DOMAIN, name) is not True:
            hass.services.async_register(DOMAIN, name, handler, schema=schema)
    if hass.services.has_service(DOMAIN, SERVICE_LIST_SERVERS) is not True:
        hass.services.async_register(
            DOMAIN,
            SERVICE_LIST_SERVERS,
            handle_list_servers,
            supports_response=SupportsResponse.ONLY,
        )
