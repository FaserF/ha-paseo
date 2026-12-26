"""Tests for Paseo internal MCP fallback, cancel_agent, permissions, and lifecycle events."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.paseo.client import PaseoClient, PaseoRpcError
from custom_components.paseo.const import (
    CONF_EMIT_LIFECYCLE_EVENTS,
    DOMAIN,
    EVENT_AGENT_COMPLETED,
    EVENT_AGENT_FAILED,
    EVENT_PERMISSION_REQUESTED,
    SERVICE_RESPOND_PERMISSION,
)
from custom_components.paseo.coordinator import PaseoDataUpdateCoordinator
from custom_components.paseo.services import async_setup_services


class _FakeResp:
    def __init__(self, status: int, text: str) -> None:
        self.status = status
        self._text = text

    async def text(self) -> str:
        return self._text

    async def __aenter__(self) -> _FakeResp:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None


@pytest.mark.asyncio
async def test_mcp_rpc_falls_back_from_internal_to_standard_on_404() -> None:
    """Client tries /_internal/mcp/agents first and falls back to /mcp/agents on 404."""
    called_urls: list[str] = []

    def _post(url: str, headers: dict, json: dict) -> _FakeResp:
        called_urls.append(url)
        if url.endswith("/_internal/mcp/agents"):
            return _FakeResp(404, "not found")
        return _FakeResp(200, 'event: message\ndata: {"jsonrpc":"2.0","id":1,"result":{"agents":[{"id":"a1"}]}}')

    session = MagicMock()
    session.closed = False
    session.post = _post
    client = PaseoClient("http://paseo.local:6767", session=session)

    res = await client.async_call_mcp_tool("list_agents", {})
    assert res == {"agents": [{"id": "a1"}]}
    assert called_urls == [
        "http://paseo.local:6767/_internal/mcp/agents",
        "http://paseo.local:6767/mcp/agents",
    ]
    assert client._preferred_mcp_path == "/mcp/agents"


@pytest.mark.asyncio
async def test_stop_agent_prefers_cancel_and_falls_back() -> None:
    """async_stop_agent calls cancel_agent first, falling back to stop_agent on RPC error."""
    client = PaseoClient("http://paseo.local:6767")
    client.async_call_mcp_tool = AsyncMock(return_value={"ok": True})  # type: ignore[method-assign]
    await client.async_stop_agent("agent-1")
    client.async_call_mcp_tool.assert_awaited_once_with("cancel_agent", {"agentId": "agent-1"})

    client.async_call_mcp_tool = AsyncMock(  # type: ignore[method-assign]
        side_effect=[PaseoRpcError("unknown tool"), {"ok": True}]
    )
    await client.async_stop_agent("agent-2")
    assert client.async_call_mcp_tool.await_args_list[0].args == ("cancel_agent", {"agentId": "agent-2"})
    assert client.async_call_mcp_tool.await_args_list[1].args == ("stop_agent", {"agentId": "agent-2"})


@pytest.mark.asyncio
async def test_respond_permission_uses_nested_response_schema() -> None:
    """respond_to_permission passes nested response object."""
    client = PaseoClient("http://paseo.local:6767")
    client.async_call_mcp_tool = AsyncMock(return_value={"content": [{"type": "text", "text": '{"ok": true}'}]})  # type: ignore[method-assign]
    res = await client.async_respond_permission("agent-9", "req-3", behavior="deny", message="unsafe")
    assert res == {"ok": True}
    client.async_call_mcp_tool.assert_awaited_once_with(
        "respond_to_permission",
        {"agentId": "agent-9", "requestId": "req-3", "response": {"behavior": "deny", "message": "unsafe"}},
    )


@pytest.mark.asyncio
async def test_coordinator_permissions_busy_idle_and_deduped_events() -> None:
    """Coordinator computes busy/waiting/idle and emits deduplicated lifecycle events."""
    hass = MagicMock()
    hass.bus = MagicMock()
    entry = SimpleNamespace(
        entry_id="p1",
        title="Oracle Paseo",
        options={CONF_EMIT_LIFECYCLE_EVENTS: True},
    )
    client = MagicMock()
    client.async_get_status = AsyncMock(return_value={"status": "ok"})
    client.async_list_mcp_tools = AsyncMock(return_value=[])
    client.async_list_agents = AsyncMock(
        side_effect=[
            [{"id": "a1", "status": "running", "title": "Fix bug"}],
            [
                {"id": "a1", "status": "completed", "title": "Fix bug"},
                {"id": "a2", "status": "failed", "title": "Lint", "error": "boom"},
            ],
        ]
    )
    client.async_list_pending_permissions = AsyncMock(
        side_effect=[
            [{"requestId": "req-1", "agentId": "a1", "tool": "bash"}],
            [{"requestId": "req-1", "agentId": "a1", "tool": "bash"}],
        ]
    )
    coord = PaseoDataUpdateCoordinator(hass, entry, client)  # type: ignore[arg-type]

    d1 = await coord._async_update_data()
    assert d1["online"] is True
    assert d1["busy"] is True
    assert d1["active_agents"] == 1
    assert d1["waiting_for_user"] is True
    assert d1["pending_permissions_count"] == 1
    assert d1["idle_minutes"] == 0.0
    fired1 = [c.args[0] for c in hass.bus.async_fire.call_args_list]
    assert fired1 == [EVENT_PERMISSION_REQUESTED]

    coord._prev_agent_states["a2"] = "running"
    d2 = await coord._async_update_data()
    assert d2["busy"] is False
    assert d2["pending_permissions_count"] == 1
    fired2 = [c.args[0] for c in hass.bus.async_fire.call_args_list]
    assert fired2.count(EVENT_PERMISSION_REQUESTED) == 1
    assert EVENT_AGENT_COMPLETED in fired2
    assert EVENT_AGENT_FAILED in fired2


@pytest.mark.asyncio
async def test_respond_permission_service_registered_and_invoked() -> None:
    """paseo.respond_permission service delegates to client and refreshes coordinator."""
    registered: dict[str, object] = {}
    hass = MagicMock()
    hass.services.has_service = MagicMock(return_value=False)
    hass.services.async_register = MagicMock(
        side_effect=lambda dom, name, fn, **kw: registered.__setitem__(f"{dom}.{name}", fn)
    )
    client = SimpleNamespace(async_respond_permission=AsyncMock(return_value={"ok": True}))
    coord = SimpleNamespace(async_request_refresh=AsyncMock())
    hass.data = {DOMAIN: {"p1": {"client": client, "coordinator": coord}}}

    await async_setup_services(hass)
    handler = registered[f"{DOMAIN}.{SERVICE_RESPOND_PERMISSION}"]
    call = SimpleNamespace(
        data={
            "agent_id": "a1",
            "request_id": "r1",
            "behavior": "allow",
            "message": "ok",
            "config_entry_id": "p1",
        }
    )
    await handler(call)  # type: ignore[operator]
    client.async_respond_permission.assert_awaited_once_with(
        agent_id="a1", request_id="r1", behavior="allow", message="ok"
    )
    coord.async_request_refresh.assert_awaited_once()
