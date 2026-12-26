"""Constants for the Paseo integration."""

from __future__ import annotations

from typing import Final

from homeassistant.const import Platform

DOMAIN: Final = "paseo"
MANUFACTURER: Final = "Paseo AI"
INTEGRATION_NAME: Final = "Paseo"

# Configuration Options
CONF_URL: Final = "url"
CONF_API_KEY: Final = "api_key"
CONF_NAME: Final = "name"
CONF_LLM_API: Final = "llm_api"
CONF_AI_TASK_MODEL: Final = "ai_task_model"
CONF_AI_TASK_PROMPT: Final = "ai_task_prompt"
CONF_WORKSPACE: Final = "workspace"
CONF_AUTO_ACCEPT: Final = "auto_accept"
CONF_EMIT_LIFECYCLE_EVENTS: Final = "emit_lifecycle_events"
CONF_POLL_INTERVAL: Final = "poll_interval"
CONF_AUTO_SYNC_INTEGRATIONS: Final = "auto_sync_integrations"
CONF_MCPHUB_ENABLED: Final = "mcphub_enabled"
CONF_MCPHUB_URL: Final = "mcphub_url"
CONF_MCPHUB_API_KEY: Final = "mcphub_api_key"
CONF_AGY_ENABLED: Final = "agy_enabled"
CONF_AGY_URL: Final = "agy_url"
CONF_AGY_API_KEY: Final = "agy_api_key"

# Default values
DEFAULT_NAME: Final = "Paseo"
DEFAULT_URL: Final = "http://127.0.0.1:6767"
DEFAULT_AI_TASK_MODEL: Final = "default"
DEFAULT_FAST_MODEL: Final = "default"
DEFAULT_WORKSPACE: Final = "/config"
DEFAULT_POLL_INTERVAL: Final = 180
DEFAULT_AUTO_ACCEPT: Final = True
DEFAULT_EMIT_LIFECYCLE_EVENTS: Final = True

DEFAULT_AI_TASK_PROMPT: Final = (
    "You are Paseo's autonomous reasoning engine. Analyze smart home data, audit YAML configurations, "
    "generate blueprint automations, and provide structured, production-ready solutions."
)

AVAILABLE_MODELS: Final[list[str]] = [
    "default",
]

AVAILABLE_MODES: Final = [
    "build",
    "plan",
    "code",
    "ask",
]

# Supported platforms
PLATFORMS: Final = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.SWITCH,
    Platform.SELECT,
    Platform.UPDATE,
    getattr(Platform, "AI_TASK", "ai_task"),
]

# Service definitions
SERVICE_CREATE_AGENT: Final = "create_agent"
SERVICE_SEND_PROMPT: Final = "send_prompt"
SERVICE_STOP_AGENT: Final = "stop_agent"
SERVICE_RESPOND_PERMISSION: Final = "respond_permission"
SERVICE_EXECUTE_TASK: Final = "execute_task"
SERVICE_VALIDATE_CONFIG: Final = "validate_config"
SERVICE_REFRESH_STATUS: Final = "refresh_status"
SERVICE_LIST_SERVERS: Final = "list_servers"
SERVICE_SYNC_INTEGRATIONS: Final = "sync_integrations"

# Lifecycle events
EVENT_PERMISSION_REQUESTED: Final = "paseo_permission_requested"
EVENT_AGENT_COMPLETED: Final = "paseo_agent_completed"
EVENT_AGENT_FAILED: Final = "paseo_agent_failed"

# Data dict keys
DATA_COORDINATOR: Final = "coordinator"
DATA_CLIENT: Final = "client"

# Ingress / HA Add-on slugs
PASEO_ADDON_SLUG: Final = "605cee21_paseo"
PASEO_ADDON_SLUGS: Final = ("605cee21_paseo", "edfe50eb_paseo")
