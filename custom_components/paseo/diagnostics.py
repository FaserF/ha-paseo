"""Diagnostics support for Paseo."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .coordinator import PaseoDataUpdateCoordinator

TO_REDACT: set[str] = {
    "api_key",
    "password",
    "token",
    "secret",
    "authorization",
    "cookie",
    "access_token",
    "refresh_token",
    "mcphub_api_key",
    "agy_api_key",
    "github_token",
    "url",
    "host",
    "hostname",
    "ip",
    "ip_address",
    "email",
    "username",
    "phone",
}

ISSUE_KEYS_TO_REDACT: set[str] = {
    "api_key",
    "password",
    "token",
    "secret",
    "authorization",
    "cookie",
    "url",
    "host",
    "hostname",
    "ip",
    "ip_address",
    "email",
    "username",
    "phone",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator: PaseoDataUpdateCoordinator = data["coordinator"]

    return {
        "entry": {
            "entry_id": entry.entry_id,
            "version": entry.version,
            "domain": entry.domain,
            "title": entry.title,
            "data": async_redact_data(dict(entry.data), TO_REDACT),
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "coordinator_data": async_redact_data(dict(coordinator.data or {}), TO_REDACT),
    }
