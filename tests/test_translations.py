"""Tests for translation key parity and complete data_description coverage."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

COMPONENT_DIR = Path(__file__).resolve().parent.parent / "custom_components" / "paseo"


def _flatten_keys(obj: dict[str, Any], prefix: str = "") -> set[str]:
    keys: set[str] = set()
    for k, v in obj.items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            keys |= _flatten_keys(v, path)
        else:
            keys.add(path)
    return keys


def _load(rel: str) -> dict[str, Any]:
    return json.loads((COMPONENT_DIR / rel).read_text(encoding="utf-8"))


def test_translations_key_parity():
    """strings.json, translations/en.json, and translations/de.json share identical keys."""
    strings = _load("strings.json")
    en = _load("translations/en.json")
    de = _load("translations/de.json")

    assert en == strings
    assert _flatten_keys(de) == _flatten_keys(strings)


def test_all_config_and_options_fields_have_data_description():
    """Every data field in config/options steps and sections has a non-empty data_description."""
    for rel in ("strings.json", "translations/en.json", "translations/de.json"):
        doc = _load(rel)
        for root in ("config", "options"):
            for step_id, step in doc[root]["step"].items():
                data = step.get("data", {})
                desc = step.get("data_description", {})
                for key in data:
                    assert str(desc.get(key, "")).strip(), (
                        f"{rel}: missing data_description for {root}.step.{step_id}.{key}"
                    )
                for sec_id, sec in step.get("sections", {}).items():
                    s_data = sec.get("data", {})
                    s_desc = sec.get("data_description", {})
                    for key in s_data:
                        assert str(s_desc.get(key, "")).strip(), (
                            f"{rel}: missing data_description for {root}.step.{step_id}.sections.{sec_id}.{key}"
                        )
