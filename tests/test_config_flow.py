"""Tests for Paseo config flow and options flow."""

from unittest.mock import patch

import pytest

from custom_components.paseo.client import CannotConnect, InvalidAuth
from custom_components.paseo.config_flow import PaseoConfigFlow, PaseoOptionsFlow
from custom_components.paseo.const import (
    CONF_AI_TASK_MODEL,
    CONF_API_KEY,
    CONF_NAME,
    CONF_URL,
)


@pytest.mark.asyncio
async def test_flow_user_init(mock_hass):
    """Test initial user step shows form."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass

    result = await flow.async_step_user(None)
    assert result["type"] == "form"
    assert result["step_id"] == "user"
    assert not result["errors"]


@pytest.mark.asyncio
async def test_flow_user_success(mock_hass, mock_client):
    """Test successful user configuration."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        result = await flow.async_step_user(
            {
                CONF_NAME: "Paseo Test",
                CONF_URL: "http://paseo.example.com:6767",
                CONF_API_KEY: "secret_pass",
            }
        )
        if result["type"] == "form" and result.get("step_id") == "privacy":
            result = await flow.async_step_privacy({"privacy_accepted": True})
        assert result["type"] == "create_entry"
        assert result["title"] == "Paseo Test"
        assert result["data"][CONF_URL] == "http://paseo.example.com:6767"
        assert result["data"]["server_id"] == "srv_test123"


@pytest.mark.asyncio
async def test_flow_user_invalid_auth(mock_hass, mock_client):
    """Test user step with invalid authentication."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass
    mock_client.async_get_status.side_effect = InvalidAuth("bad auth")

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        result = await flow.async_step_user(
            {
                CONF_NAME: "Paseo",
                CONF_URL: "http://127.0.0.1:6767",
                CONF_API_KEY: "wrong_pass",
            }
        )
        assert result["type"] == "form"
        assert result["errors"]["base"] == "invalid_auth"


@pytest.mark.asyncio
async def test_flow_user_cannot_connect(mock_hass, mock_client):
    """Test user step with connection failure."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass
    mock_client.async_get_status.side_effect = CannotConnect("down")

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        result = await flow.async_step_user(
            {
                CONF_NAME: "Paseo",
                CONF_URL: "http://127.0.0.1:9999",
            }
        )
        assert result["type"] == "form"
        assert result["errors"]["base"] == "cannot_connect"


@pytest.mark.asyncio
async def test_flow_hassio_discovery(mock_hass, mock_client):
    """Test Supervisor Add-on discovery flow."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        result = await flow.async_step_hassio({"host": "edfe50eb-paseo"})
        if result["type"] == "form" and result.get("step_id") == "privacy":
            result = await flow.async_step_privacy({"privacy_accepted": True})
        assert result["type"] == "create_entry"
        assert "Paseo" in result["title"]


@pytest.mark.asyncio
async def test_options_flow(mock_hass, mock_config_entry):
    """Test options flow initialization and submission."""
    flow = PaseoOptionsFlow(mock_config_entry)
    flow.hass = mock_hass

    init_result = await flow.async_step_init(None)
    assert init_result["type"] == "menu"
    assert init_result["step_id"] == "init"

    save_result = await flow.async_step_init(
        {
            CONF_AI_TASK_MODEL: "omniroute/fast-cascade",
            "auto_accept": False,
        }
    )
    assert save_result["type"] == "create_entry"
    assert save_result["data"][CONF_AI_TASK_MODEL] == "omniroute/fast-cascade"
    assert save_result["data"]["auto_accept"] is False


@pytest.mark.asyncio
async def test_flow_reauth_confirm(mock_hass, mock_config_entry, mock_client):
    """Test reauthentication flow updates token and aborts cleanly."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass
    flow._get_reauth_entry = lambda: mock_config_entry
    flow.async_update_reload_and_abort = lambda entry, **kw: {
        "type": "abort",
        "reason": "reauth_successful",
        "data_updates": kw.get("data_updates", {}),
    }

    form = await flow.async_step_reauth(mock_config_entry.data)
    assert form["type"] == "form"
    assert form["step_id"] == "reauth_confirm"

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        mock_client.async_get_status.side_effect = InvalidAuth("bad key")
        err_res = await flow.async_step_reauth_confirm({CONF_API_KEY: "still_wrong"})
        assert err_res["type"] == "form"
        assert err_res["errors"]["base"] == "invalid_auth"

        mock_client.async_get_status.side_effect = None
        ok_res = await flow.async_step_reauth_confirm({CONF_API_KEY: "new_valid_key"})
        assert ok_res["type"] == "abort"
        assert ok_res["reason"] == "reauth_successful"
        assert ok_res["data_updates"][CONF_API_KEY] == "new_valid_key"


@pytest.mark.asyncio
async def test_flow_reconfigure(mock_hass, mock_config_entry, mock_client):
    """Test reconfigure flow validates connection and updates entry."""
    flow = PaseoConfigFlow()
    flow.hass = mock_hass
    flow._get_reconfigure_entry = lambda: mock_config_entry
    flow.async_update_reload_and_abort = lambda entry, **kw: {
        "type": "abort",
        "reason": "reconfigure_successful",
        "data_updates": kw.get("data_updates", {}),
        "title": kw.get("title"),
    }

    form = await flow.async_step_reconfigure(None)
    assert form["type"] == "form"
    assert form["step_id"] == "reconfigure"

    with patch(
        "custom_components.paseo.config_flow.PaseoClient", return_value=mock_client
    ):
        res = await flow.async_step_reconfigure(
            {
                CONF_NAME: "Renamed Paseo",
                CONF_URL: "http://127.0.0.1:6768",
                CONF_API_KEY: "updated_key",
            }
        )
        assert res["type"] == "abort"
        assert res["reason"] == "reconfigure_successful"
        assert res["title"] == "Renamed Paseo"
        assert res["data_updates"][CONF_URL] == "http://127.0.0.1:6768"
