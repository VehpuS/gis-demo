"""Validation of requested times against a layer's time dimension.

A dimension is ``{"values": [...], "default": ...}`` where each value is an ISO 8601 instant
(``2024-10-30`` or ``2024-10-30T12:00:00Z``) or an interval ``start/end[/period]``.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


class TimeError(ValueError):
    pass


def _parse(text: str) -> datetime:
    text = text.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        value = datetime.fromisoformat(text)
    except ValueError as exc:
        raise TimeError(f"'{text}' is not an ISO 8601 date or date-time") from exc
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def describe(dimension: dict[str, Any]) -> str:
    return ", ".join(dimension.get("values") or [])


def default_time(dimension: dict[str, Any]) -> str | None:
    if dimension.get("default"):
        return str(dimension["default"])
    values = dimension.get("values") or []
    if not values:
        return None
    last = values[-1]
    return last.split("/")[1] if "/" in last else last


def contains(dimension: dict[str, Any], requested: str) -> bool:
    when = _parse(requested)
    for value in dimension.get("values") or []:
        parts = value.split("/")
        if len(parts) >= 2:
            if _parse(parts[0]) <= when <= _parse(parts[1]):
                return True
        elif "," in value:  # some servers put a comma-separated list in one value
            if any(_parse(v) == when for v in value.split(",")):
                return True
        elif _parse(value) == when:
            return True
    return False


def resolve(dimension: dict[str, Any] | None, requested: str | None) -> str | None:
    """Return the time to send upstream, or raise ``TimeError`` with the valid range."""
    if dimension is None:
        if requested:
            raise TimeError("This layer has no time dimension")
        return None
    if requested is None:
        return default_time(dimension)
    if not contains(dimension, requested):
        raise TimeError(
            f"Time {requested} is outside this layer's time dimension: {describe(dimension)}"
        )
    return requested
