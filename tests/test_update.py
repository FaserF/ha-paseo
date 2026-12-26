"""Tests for non-blocking self-update entity setup."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.paseo.self_update_base import FaserFIntegrationSelfUpdateEntity


@pytest.mark.asyncio
async def test_self_update_does_not_block_added_to_hass(mock_config_entry):
    """When HA is already running, async_added_to_hass schedules refresh as a task."""
    hass = MagicMock()
    hass.is_running = True
    hass.data = {}
    hass.config.path = MagicMock(return_value="/tmp/test_cache.json")
    created_coros: list[object] = []

    def _capture_task(coro):
        created_coros.append(coro)
        task = MagicMock()
        task.done.return_value = False
        coro.close()
        return task

    hass.async_create_task = MagicMock(side_effect=_capture_task)

    entity = FaserFIntegrationSelfUpdateEntity(
        hass,
        mock_config_entry,
        owner_repo="FaserF/ha-paseo",
        manifest={
            "domain": "paseo",
            "name": "Paseo",
            "version": "1.0.2-dev0",
            "documentation": "https://github.com/FaserF/ha-paseo",
        },
    )
    entity.async_update = AsyncMock()

    await entity.async_added_to_hass()

    hass.async_create_task.assert_called_once()
    entity.async_update.assert_not_awaited()
    assert len(created_coros) == 1

    await entity.async_will_remove_from_hass()
    assert entity._refresh_task is None
