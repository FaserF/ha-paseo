"""DataUpdateCoordinator for the Paseo integration."""

from __future__ import annotations

import logging
import time
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

try:
    from homeassistant.helpers.update_coordinator import UpdateFailedUnreachable  # type: ignore[attr-defined]
except ImportError:
    UpdateFailedUnreachable = UpdateFailed  # type: ignore[misc,assignment]

from .client import CannotConnect, InvalidAuth, PaseoClient
from .const import (
    CONF_EMIT_LIFECYCLE_EVENTS,
    CONF_POLL_INTERVAL,
    DEFAULT_EMIT_LIFECYCLE_EVENTS,
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    EVENT_AGENT_COMPLETED,
    EVENT_AGENT_FAILED,
    EVENT_PERMISSION_REQUESTED,
)

_LOGGER = logging.getLogger(__name__)
_ACTIVE_STATUSES = frozenset({"running", "working", "initializing", "active", "in_progress"})
_WAITING_STATUSES = frozenset({"waiting", "input_required", "permission_required"})
_DONE_STATUSES = frozenset({"completed", "finished", "done"})
_FAIL_STATUSES = frozenset({"failed", "error"})


class PaseoDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching Paseo data from the endpoint."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: PaseoClient,
    ) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.client = client
        self._seen_permission_ids: set[str] = set()
        self._prev_agent_states: dict[str, str] = {}
        self._last_active_ts: float = time.time()
        poll_interval = entry.options.get(CONF_POLL_INTERVAL, DEFAULT_POLL_INTERVAL)

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN}_{entry.title}",
            update_interval=timedelta(seconds=poll_interval),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch status, tool catalog, active agents, and pending permissions from Paseo."""
        try:
            status = await self.client.async_get_status()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed(f"Authentication failed: {err}") from err
        except CannotConnect as err:
            raise UpdateFailedUnreachable(
                f"Error communicating with Paseo daemon: {err}"
            ) from err
        except Exception as err:
            raise UpdateFailed(f"Unexpected error updating Paseo: {err}") from err

        tools: list[dict[str, Any]] = []
        agents: list[dict[str, Any]] = []
        pending_permissions: list[dict[str, Any]] = []
        try:
            tools = await self.client.async_list_mcp_tools()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Failed to fetch tool catalog during update: %s", exc)
        try:
            agents = await self.client.async_list_agents()
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Failed to fetch active agents during update: %s", exc)
        if hasattr(self.client, "async_list_pending_permissions"):
            try:
                pending_permissions = await self.client.async_list_pending_permissions()
            except Exception as exc:  # noqa: BLE001
                _LOGGER.debug("Failed to fetch pending permissions during update: %s", exc)

        active_agents = sum(
            1 for a in agents if isinstance(a, dict) and str(a.get("status", "")).lower() in _ACTIVE_STATUSES
        )
        busy = active_agents > 0
        now = time.time()
        if busy:
            self._last_active_ts = now
            idle_minutes = 0.0
        else:
            idle_minutes = round(max(0.0, (now - self._last_active_ts) / 60.0), 2)

        waiting_for_user = bool(pending_permissions) or any(
            str(a.get("status", "")).lower() in _WAITING_STATUSES
            for a in agents
            if isinstance(a, dict)
        )
        last_error = ""
        active_session_id = None
        for a in agents:
            if not isinstance(a, dict):
                continue
            st = str(a.get("status", "")).lower()
            aid = str(a.get("id") or a.get("agentId") or "").strip()
            if st in _ACTIVE_STATUSES and not active_session_id and aid:
                active_session_id = aid
            if st in _FAIL_STATUSES and not last_error:
                last_error = str(a.get("error") or a.get("lastError") or a.get("message") or st)

        pending_question = ""
        if pending_permissions and isinstance(pending_permissions[0], dict):
            p0 = pending_permissions[0]
            pending_question = str(p0.get("prompt") or p0.get("tool") or p0.get("name") or "")
            if not active_session_id:
                active_session_id = str(p0.get("agentId") or p0.get("agent_id") or "").strip() or None

        emit_events = bool(
            self.entry.options.get(CONF_EMIT_LIFECYCLE_EVENTS, DEFAULT_EMIT_LIFECYCLE_EVENTS)
        )
        bus = getattr(self.hass, "bus", None)
        current_perm_ids: set[str] = set()
        for perm in pending_permissions:
            if not isinstance(perm, dict):
                continue
            pid = str(perm.get("requestId") or perm.get("id") or "").strip()
            if not pid:
                continue
            current_perm_ids.add(pid)
            if emit_events and bus is not None and pid not in self._seen_permission_ids:
                bus.async_fire(
                    EVENT_PERMISSION_REQUESTED,
                    {"entry_id": self.entry.entry_id, "request_id": pid, **perm},
                )
        self._seen_permission_ids = current_perm_ids

        next_states: dict[str, str] = {}
        for a in agents:
            if not isinstance(a, dict):
                continue
            aid = str(a.get("id") or a.get("agentId") or "").strip()
            if not aid:
                continue
            curr = str(a.get("status", "")).lower()
            next_states[aid] = curr
            prev = self._prev_agent_states.get(aid)
            if emit_events and bus is not None and prev and prev != curr:
                ev_payload = {
                    "entry_id": self.entry.entry_id,
                    "agent_id": aid,
                    "title": str(a.get("title") or ""),
                    "status": curr,
                    "error": str(a.get("error") or ""),
                }
                if curr in _DONE_STATUSES:
                    bus.async_fire(EVENT_AGENT_COMPLETED, ev_payload)
                elif curr in _FAIL_STATUSES:
                    bus.async_fire(EVENT_AGENT_FAILED, ev_payload)
        self._prev_agent_states = next_states

        return {
            "connected": True,
            "online": True,
            "status": status.get("status", "unknown"),
            "serverId": status.get("serverId", ""),
            "hostname": status.get("hostname", ""),
            "version": status.get("version", ""),
            "listen": status.get("listen", ""),
            "latency_ms": status.get("latency_ms", 0.0),
            "tools_count": len(tools),
            "tools": tools,
            "agents_count": len(agents),
            "agents": agents,
            "active_agents": active_agents,
            "busy": busy,
            "waiting_for_user": waiting_for_user,
            "pending_permissions": pending_permissions,
            "pending_permissions_count": len(pending_permissions),
            "pending_question": pending_question,
            "active_session_id": active_session_id,
            "idle_minutes": idle_minutes,
            "last_error": last_error,
        }
