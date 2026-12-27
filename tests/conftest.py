"""Pytest configuration and fixtures for the Paseo integration tests."""

import sys
import types
from typing import Any
from unittest.mock import AsyncMock, MagicMock

# Ensure Unix-specific modules are mocked on Windows
if sys.platform == "win32":
    if "fcntl" not in sys.modules:
        fcntl_mock = types.ModuleType("fcntl")
        fcntl_mock.LOCK_EX = 2
        fcntl_mock.LOCK_NB = 4
        fcntl_mock.LOCK_SH = 1
        fcntl_mock.LOCK_UN = 8
        fcntl_mock.flock = MagicMock()
        sys.modules["fcntl"] = fcntl_mock

    if "resource" not in sys.modules:
        resource_mock = types.ModuleType("resource")
        resource_mock.RLIMIT_NOFILE = 7
        resource_mock.getrlimit = MagicMock(return_value=(1024, 2048))
        resource_mock.setrlimit = MagicMock()
        sys.modules["resource"] = resource_mock

if "voluptuous" not in sys.modules:
    vol_mock = MagicMock()
    vol_mock.Schema = lambda schema, *args, **kwargs: schema
    vol_mock.Required = lambda key, *args, **kwargs: key
    vol_mock.Optional = lambda key, *args, **kwargs: key
    vol_mock.Coerce = lambda typ: typ
    vol_mock.In = lambda items: items
    vol_mock.Range = lambda *args, **kwargs: lambda val: val
    vol_mock.All = lambda *args: lambda val: val
    sys.modules["voluptuous"] = vol_mock

from pathlib import Path

import pytest

TESTS_DIR = str(Path(__file__).resolve().parent)
if TESTS_DIR not in sys.path:
    sys.path.insert(0, TESTS_DIR)

from ha_mock_helpers import (
    MockConfigFlow,
    MockCoordinatorEntity,
    MockDataUpdateCoordinator,
    MockEntity,
    MockEntityDescription,
    MockOptionsFlow,
    mock_submodule,
)

# Setup homeassistant mock structure
mock_submodule("homeassistant.const")
mock_submodule("homeassistant.core")
mock_submodule("homeassistant.exceptions")
mock_submodule("homeassistant.data_entry_flow")
mock_submodule("homeassistant.config_entries")
mock_submodule("homeassistant.helpers.update_coordinator")
mock_submodule("homeassistant.helpers.entity")
mock_submodule("homeassistant.helpers.entity_platform")
mock_submodule("homeassistant.helpers.aiohttp_client")
mock_submodule("homeassistant.helpers.config_validation")
mock_submodule("homeassistant.helpers.template")
mock_submodule("homeassistant.helpers.selector")
mock_submodule("homeassistant.helpers.llm")
mock_submodule("homeassistant.components.sensor")
mock_submodule("homeassistant.components.binary_sensor")
mock_submodule("homeassistant.components.button")
mock_submodule("homeassistant.components.select")
mock_submodule("homeassistant.components.switch")
mock_submodule("homeassistant.components.diagnostics")
mock_submodule("homeassistant.components.conversation")
mock_submodule("homeassistant.helpers.device_registry")
mock_submodule("homeassistant.helpers.entity_registry")
mock_submodule("homeassistant.components.stt")
mock_submodule("homeassistant.components.tts")
mock_submodule("homeassistant.components.image")

# Assign standard attributes
ha_const = sys.modules["homeassistant.const"]
ha_const.Platform = types.SimpleNamespace(
    CONVERSATION="conversation",
    SENSOR="sensor",
    BINARY_SENSOR="binary_sensor",
    BUTTON="button",
    SELECT="select",
    SWITCH="switch",
    STT="stt",
    TTS="tts",
    IMAGE="image",
    AI_TASK="ai_task",
    UPDATE="update",
)
ha_const.CONF_NAME = "name"
ha_const.UnitOfTime = types.SimpleNamespace(MILLISECONDS="ms")
ha_const.EntityCategory = types.SimpleNamespace(
    DIAGNOSTIC="diagnostic",
    CONFIG="config",
)

ha_core = sys.modules["homeassistant.core"]
ha_core.HomeAssistant = MagicMock
ha_core.ServiceCall = MagicMock
ha_core.SupportsResponse = types.SimpleNamespace(
    NONE="none",
    OPTIONAL="optional",
    ONLY="only",
)
ha_core.callback = lambda fn: fn

ha_exc = sys.modules["homeassistant.exceptions"]


class MockHomeAssistantError(Exception):
    pass


ha_exc.HomeAssistantError = MockHomeAssistantError


class MockUpdateFailed(MockHomeAssistantError):
    pass


class MockUpdateFailedUnreachable(MockUpdateFailed):
    pass


coord_module = sys.modules["homeassistant.helpers.update_coordinator"]
coord_module.DataUpdateCoordinator = MockDataUpdateCoordinator
coord_module.CoordinatorEntity = MockCoordinatorEntity
coord_module.UpdateFailed = MockUpdateFailed
coord_module.UpdateFailedUnreachable = MockUpdateFailedUnreachable

entity_module = sys.modules["homeassistant.helpers.entity"]
entity_module.Entity = MockEntity

sensor_module = sys.modules["homeassistant.components.sensor"]


class MockSensorEntity(MockEntity):
    _attr_native_value: Any = None
    _attr_native_unit_of_measurement: str | None = None
    _attr_state_class: Any = None
    _attr_device_class: Any = None

    @property
    def native_value(self) -> Any:
        return self._attr_native_value


sensor_module.SensorEntity = MockSensorEntity
sensor_module.SensorEntityDescription = MockEntityDescription
sensor_module.SensorStateClass = types.SimpleNamespace(
    MEASUREMENT="measurement",
    TOTAL="total",
    TOTAL_INCREASING="total_increasing",
)
sensor_module.SensorDeviceClass = types.SimpleNamespace(
    DURATION="duration",
    DATA_SIZE="data_size",
)

# Binary Sensor module
bs_module = sys.modules["homeassistant.components.binary_sensor"]


class MockBinarySensorEntity(MockEntity):
    _attr_is_on: bool = False

    @property
    def is_on(self) -> bool:
        return self._attr_is_on


bs_module.BinarySensorEntity = MockBinarySensorEntity
bs_module.BinarySensorEntityDescription = MockEntityDescription
bs_module.BinarySensorDeviceClass = types.SimpleNamespace(
    CONNECTIVITY="connectivity",
    PROBLEM="problem",
    RUNNING="running",
)

# Button module
btn_module = sys.modules["homeassistant.components.button"]


class MockButtonEntity(MockEntity):
    async def async_press(self) -> None:
        pass


btn_module.ButtonEntity = MockButtonEntity
btn_module.ButtonEntityDescription = MockEntityDescription
btn_module.ButtonDeviceClass = types.SimpleNamespace(
    RESTART="restart",
    UPDATE="update",
)

# Select module
select_module = sys.modules["homeassistant.components.select"]


class MockSelectEntity(MockEntity):
    _attr_current_option: str | None = None
    _attr_options: list[str] = []

    @property
    def current_option(self) -> str | None:
        return self._attr_current_option

    @property
    def options(self) -> list[str]:
        return self._attr_options

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option


select_module.SelectEntity = MockSelectEntity
select_module.SelectEntityDescription = MockEntityDescription

# Switch module
switch_module = sys.modules["homeassistant.components.switch"]


class MockSwitchEntity(MockEntity):
    _attr_is_on: bool = False

    @property
    def is_on(self) -> bool:
        return self._attr_is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        self._attr_is_on = True

    async def async_turn_off(self, **kwargs: Any) -> None:
        self._attr_is_on = False


switch_module.SwitchEntity = MockSwitchEntity
switch_module.SwitchEntityDescription = MockEntityDescription

# Diagnostics module
diag_module = sys.modules["homeassistant.components.diagnostics"]


def mock_async_redact_data(data: dict[str, Any], to_redact: Any) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for k, v in data.items():
        if k in to_redact:
            redacted[k] = "**REDACTED**"
        elif isinstance(v, dict):
            redacted[k] = mock_async_redact_data(v, to_redact)
        else:
            redacted[k] = v
    return redacted


diag_module.async_redact_data = mock_async_redact_data

# Device Registry
dr_module = sys.modules["homeassistant.helpers.device_registry"]


class MockDeviceInfo(dict):
    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        for k, v in kwargs.items():
            setattr(self, k, v)


dr_module.DeviceInfo = MockDeviceInfo
dr_module.DeviceEntryType = types.SimpleNamespace(SERVICE="service")

from ha_mock_components import register_component_mocks

register_component_mocks()

cfg_module = sys.modules["homeassistant.config_entries"]
cfg_module.ConfigFlow = MockConfigFlow
cfg_module.OptionsFlow = MockOptionsFlow
cfg_module.ConfigEntry = MagicMock

tpl_module = sys.modules["homeassistant.helpers.template"]


class MockTemplate:
    def __init__(self, template_str: str, hass: Any = None) -> None:
        self.template_str = template_str
        self.hass = hass

    def async_render(self, parse_result: bool = False) -> str:
        return self.template_str


tpl_module.Template = MockTemplate


@pytest.fixture
def mock_client():
    """Mock PaseoClient."""
    client = MagicMock()
    client.async_get_status = AsyncMock(
        return_value={
            "status": "server_info",
            "serverId": "srv_test123",
            "hostname": "test-paseo",
            "version": "0.11.4",
            "listen": "0.0.0.0:6767",
            "latency_ms": 5.4,
        }
    )
    client.async_get_health = AsyncMock(
        return_value={"status": "ok", "timestamp": "2026-10-16T05:00:00Z"}
    )
    client.async_list_mcp_tools = AsyncMock(
        return_value=[
            {"name": "browser_list_tabs", "description": "List browser tabs"},
            {"name": "create_agent", "description": "Spawn agent"},
        ]
    )
    client.async_list_agents = AsyncMock(
        return_value=[{"id": "agent_1", "title": "Test Agent", "status": "running"}]
    )
    client.async_create_agent = AsyncMock(
        return_value={"agentId": "agent_123", "status": "created"}
    )
    client.async_send_agent_prompt = AsyncMock(return_value={"status": "sent"})
    client.async_stop_agent = AsyncMock(return_value={"status": "stopped"})
    client.async_chat_completion = AsyncMock(
        return_value={
            "choices": [
                {
                    "message": {
                        "role": "assistant",
                        "content": "Paseo response text",
                    }
                }
            ]
        }
    )
    client.async_text_to_speech = AsyncMock(return_value=b"fake-mp3-bytes")
    client.async_speech_to_text = AsyncMock(return_value="Transcribed speech text")
    client.async_generate_image = AsyncMock(
        return_value=["https://example.com/image.png"]
    )
    client.close = AsyncMock()
    return client


@pytest.fixture
def mock_config_entry():
    """Mock ConfigEntry."""
    entry = MagicMock()
    entry.entry_id = "test_entry_id_123"
    entry.title = "Paseo Test"
    entry.domain = "paseo"
    entry.version = 1
    entry.data = {
        "url": "http://127.0.0.1:6767",
        "api_key": "test_key",
        "name": "Paseo Test",
        "server_id": "srv_test123",
        "hostname": "test-paseo",
    }
    entry.options = {
        "conversation_model": "omniroute/coding-cascade",
        "prompt": "Test prompt",
        "ai_task_model": "omniroute/reasoning-latest",
        "ai_task_prompt": "Test AI prompt",
        "workspace": "/config",
        "auto_accept": True,
        "temperature": 0.2,
        "top_p": 0.95,
        "max_tokens": 4096,
        "poll_interval": 30,
    }
    entry.async_on_unload = MagicMock()
    return entry


@pytest.fixture
def mock_hass(mock_client, mock_config_entry):
    """Mock Home Assistant core instance."""
    hass = MagicMock()
    hass.data = {
        "paseo": {
            mock_config_entry.entry_id: {
                "client": mock_client,
            }
        }
    }
    hass.services = MagicMock()
    hass.services.async_register = MagicMock()
    hass.services.async_call = AsyncMock()
    hass.config_entries = MagicMock()
    hass.config_entries.async_forward_entry_setups = AsyncMock(return_value=True)
    hass.config_entries.async_unload_platforms = AsyncMock(return_value=True)
    hass.config_entries.async_reload = AsyncMock(return_value=True)

    def mock_update_entry(
        entry: Any, *, options: Any = None, data: Any = None, **kwargs: Any
    ) -> bool:
        if options is not None:
            entry.options = dict(options)
        if data is not None:
            entry.data = dict(data)
        return True

    hass.config_entries.async_update_entry = MagicMock(side_effect=mock_update_entry)
    return hass
