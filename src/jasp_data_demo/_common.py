"""Shared QML option coercion helpers for `jasp_data_demo`."""

from __future__ import annotations

from typing import Any


def unwrap_qml(val: Any) -> Any:
    if isinstance(val, dict) and "value" in val and ("types" in val or "optionKey" in val):
        return val["value"]
    return val


def coerce_single_str(val: Any) -> str:
    v = unwrap_qml(val)
    if v is None:
        return ""
    if isinstance(v, list):
        return str(unwrap_qml(v[0])) if v else ""
    return str(v)
