"""API Client for Paseo AI Code Studio & Web IDE."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

import aiohttp
from homeassistant.exceptions import HomeAssistantError

_LOGGER = logging.getLogger(__name__)


class PaseoError(HomeAssistantError):
    """Base exception for Paseo errors."""


class CannotConnect(PaseoError):
    """Exception to indicate connection error."""


class InvalidAuth(PaseoError):
    """Exception to indicate invalid authentication."""


class PaseoRpcError(PaseoError):
    """Exception to indicate JSON-RPC error."""


def _unwrap_mcp_tool_result(res: Any) -> Any:
    """Unwrap MCP Streamable HTTP content[0].text JSON payloads if present."""
    if isinstance(res, dict) and isinstance(res.get("content"), list):
        first = res["content"][0] if res["content"] else None
        if isinstance(first, dict) and first.get("type") == "text" and isinstance(first.get("text"), str):
            try:
                return json.loads(first["text"])
            except json.JSONDecodeError:
                return res
    return res


class PaseoClient:
    """Client for interacting with Paseo daemon and MCP agent endpoints."""

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        session: aiohttp.ClientSession | None = None,
        timeout: int = 120,
    ) -> None:
        """Initialize the Paseo client."""
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key.strip() if api_key else None
        self._session = session
        self._own_session = False
        self._timeout = timeout
        self._mcp_paths: tuple[str, ...] = ("/_internal/mcp/agents", "/mcp/agents")
        self._preferred_mcp_path: str | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create the aiohttp ClientSession."""
        if self._session is None or getattr(self._session, "closed", False) is True:
            self._session = aiohttp.ClientSession()
            self._own_session = True
        return self._session

    def _get_headers(self) -> dict[str, str]:
        """Construct common HTTP request headers."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": "HomeAssistant-Paseo-Integration/1.0.0",
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        return headers

    async def close(self) -> None:
        """Close the client session if owned."""
        if self._own_session and self._session and not self._session.closed:
            await self._session.close()

    async def async_get_status(self) -> dict[str, Any]:
        """Fetch daemon status and server identity from /api/status."""
        session = await self._get_session()
        url = f"{self._base_url}/api/status"
        headers = self._get_headers()
        start = time.monotonic()

        try:
            async with asyncio.timeout(self._timeout):
                async with session.get(url, headers=headers) as resp:
                    latency = round((time.monotonic() - start) * 1000, 2)
                    if resp.status == 401:
                        raise InvalidAuth("Invalid Paseo password or bearer token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise CannotConnect(
                            f"HTTP {resp.status} checking status: {text}"
                        )

                    data = await resp.json()
                    data["latency_ms"] = latency
                    return data
        except TimeoutError as err:
            raise CannotConnect(f"Timeout connecting to Paseo at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError connecting to Paseo at {url}: {err}"
            ) from err

    async def async_get_health(self) -> dict[str, Any]:
        """Fetch basic health status from /api/health."""
        session = await self._get_session()
        url = f"{self._base_url}/api/health"
        headers = self._get_headers()

        try:
            async with asyncio.timeout(self._timeout):
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        raise InvalidAuth("Invalid Paseo password or bearer token")
                    if resp.status != 200:
                        text = await resp.text()
                        raise CannotConnect(
                            f"HTTP {resp.status} checking health: {text}"
                        )
                    return await resp.json()
        except TimeoutError as err:
            raise CannotConnect(f"Timeout connecting to Paseo at {url}") from err
        except aiohttp.ClientError as err:
            raise CannotConnect(
                f"ClientError connecting to Paseo at {url}: {err}"
            ) from err

    async def async_call_mcp_rpc(
        self, method: str, params: dict[str, Any] | None = None
    ) -> Any:
        """Execute a JSON-RPC method against Paseo MCP (trying /_internal/mcp/agents then /mcp/agents)."""
        session = await self._get_session()
        headers = self._get_headers()
        payload = {
            "jsonrpc": "2.0",
            "id": int(time.time() * 1000),
            "method": method,
            "params": params or {},
        }
        paths = (
            (self._preferred_mcp_path, *(p for p in self._mcp_paths if p != self._preferred_mcp_path))
            if self._preferred_mcp_path
            else self._mcp_paths
        )
        last_404_url = ""
        for path in paths:
            url = f"{self._base_url}{path}"
            try:
                async with asyncio.timeout(self._timeout):
                    async with session.post(url, headers=headers, json=payload) as resp:
                        if resp.status == 404:
                            last_404_url = url
                            continue
                        if resp.status == 401:
                            raise InvalidAuth(
                                "Unauthorized: Agent MCP endpoint requires valid daemon password"
                            )
                        if resp.status not in (200, 202):
                            text = await resp.text()
                            raise CannotConnect(f"HTTP {resp.status} on MCP RPC: {text}")
                        self._preferred_mcp_path = path
                        raw_text = await resp.text()
            except TimeoutError as err:
                raise CannotConnect(
                    f"Timeout communicating with Paseo MCP endpoint at {url}"
                ) from err
            except aiohttp.ClientError as err:
                raise CannotConnect(
                    f"ClientError communicating with Paseo MCP at {url}: {err}"
                ) from err

            msg: dict[str, Any] | None = None
            for line in raw_text.splitlines():
                if line.startswith("data:"):
                    chunk = line[5:].strip()
                    if chunk and chunk != "[DONE]":
                        try:
                            msg = json.loads(chunk)
                            break
                        except json.JSONDecodeError:
                            continue
            if msg is None:
                try:
                    msg = json.loads(raw_text)
                except json.JSONDecodeError as err:
                    raise PaseoRpcError(
                        f"Invalid JSON response from MCP: {raw_text[:200]}"
                    ) from err
            if msg.get("error"):
                raise PaseoRpcError(f"Paseo RPC error: {msg['error']}")
            return msg.get("result", msg)

        raise CannotConnect(f"HTTP 404 on Paseo MCP endpoints (last tried: {last_404_url})")

    async def async_list_mcp_tools(self) -> list[dict[str, Any]]:
        """List all available tools exposed by the Paseo MCP catalog."""
        try:
            res = await self.async_call_mcp_rpc("tools/list", {})
            if isinstance(res, dict) and "tools" in res:
                return res["tools"]
            return []
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Could not list MCP tools from Paseo: %s", exc)
            return []

    async def async_call_mcp_tool(
        self, tool_name: str, arguments: dict[str, Any]
    ) -> Any:
        """Call a specific tool on the Paseo MCP endpoint."""
        params = {"name": tool_name, "arguments": arguments}
        return await self.async_call_mcp_rpc("tools/call", params)

    async def async_create_agent(
        self,
        title: str,
        initial_prompt: str,
        workspace: str = "/config",
        role: str = "code",
        provider: str | None = None,
        background: bool = True,
    ) -> dict[str, Any]:
        """Spawn an autonomous AI coding agent on Paseo."""
        payload: dict[str, Any] = {
            "title": title,
            "initialPrompt": initial_prompt,
            "background": background,
            "settings": {"modeId": role},
            "labels": {
                "role": role,
                "orchestrator": "homeassistant",
                "source": "ha-paseo-integration",
            },
            "workspaceId": workspace,
        }
        if provider:
            payload["provider"] = provider
        res = await self.async_call_mcp_tool("create_agent", payload)
        return res if isinstance(res, dict) else {"result": res}

    async def async_list_agents(self) -> list[dict[str, Any]]:
        """List active agents from Paseo."""
        try:
            res = _unwrap_mcp_tool_result(await self.async_call_mcp_tool("list_agents", {}))
            if isinstance(res, dict):
                return res.get("agents", [])
            if isinstance(res, list):
                return res
            return []
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Could not list agents from Paseo: %s", exc)
            return []

    async def async_list_pending_permissions(self) -> list[dict[str, Any]]:
        """List pending permission requests from Paseo."""
        try:
            res = _unwrap_mcp_tool_result(
                await self.async_call_mcp_tool("list_pending_permissions", {})
            )
            if isinstance(res, dict):
                perms = res.get("permissions", [])
                return perms if isinstance(perms, list) else []
            return res if isinstance(res, list) else []
        except Exception as exc:  # noqa: BLE001
            _LOGGER.debug("Could not list pending permissions from Paseo: %s", exc)
            return []

    async def async_respond_permission(
        self,
        agent_id: str,
        request_id: str,
        behavior: str = "allow",
        message: str = "",
    ) -> dict[str, Any]:
        """Respond to a pending Paseo permission request using nested response schema."""
        response: dict[str, Any] = {"behavior": behavior}
        if message:
            response["message"] = message
        res = await self.async_call_mcp_tool(
            "respond_to_permission",
            {"agentId": agent_id, "requestId": request_id, "response": response},
        )
        unwrapped = _unwrap_mcp_tool_result(res)
        return unwrapped if isinstance(unwrapped, dict) else {"result": unwrapped}

    async def async_get_agent_status(self, agent_id: str) -> dict[str, Any]:
        """Fetch current status and activities of a specific agent."""
        res = await self.async_call_mcp_tool("get_agent_status", {"agentId": agent_id})
        return res if isinstance(res, dict) else {"result": res}

    async def async_send_agent_prompt(
        self, agent_id: str, prompt: str, background: bool = True
    ) -> dict[str, Any]:
        """Send follow-up instructions to an active Paseo agent."""
        res = await self.async_call_mcp_tool(
            "send_agent_prompt",
            {"agentId": agent_id, "prompt": prompt, "background": background},
        )
        return res if isinstance(res, dict) else {"result": res}

    async def async_stop_agent(self, agent_id: str) -> dict[str, Any]:
        """Cancel a running Paseo agent (falling back to legacy stop_agent)."""
        try:
            res = await self.async_call_mcp_tool("cancel_agent", {"agentId": agent_id})
        except PaseoRpcError:
            res = await self.async_call_mcp_tool("stop_agent", {"agentId": agent_id})
        unwrapped = _unwrap_mcp_tool_result(res)
        return unwrapped if isinstance(unwrapped, dict) else {"result": unwrapped}
