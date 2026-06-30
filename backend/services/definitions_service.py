"""Universal Definition System - the metadata foundation of the platform.

Every extensible component (Agent, App, Tool, Trigger, Action, Node, Template, Plugin)
is represented as a Definition in a single `definitions` collection. The runtime
resolves execution via the `execution` metadata on each definition rather than via
hardcoded Python registries.
"""
from datetime import datetime, timezone
from typing import Any, Optional
import uuid


def _now():
    return datetime.now(timezone.utc).isoformat()


DEFINITION_TYPES = {"agent", "app", "tool", "trigger", "action", "node", "template", "plugin"}


def make_definition(
    *,
    type: str,
    key: str,                     # stable identifier referenced by workflows (e.g. "email_agent")
    name: str,
    description: str = "",
    category: str = "",
    icon: str = "Box",
    color: str = "#52525B",
    version: str = "1.0.0",
    schema: dict | None = None,
    ui_schema: list | None = None,
    execution: dict | None = None,
    validation: dict | None = None,
    tags: list[str] | None = None,
    author: str = "system",
    visibility: str = "public",
    enabled: bool = True,
    extras: dict | None = None,
) -> dict:
    """Factory that produces a Definition document with all required common fields."""
    if type not in DEFINITION_TYPES:
        raise ValueError(f"Unknown definition type: {type}")
    return {
        "id": str(uuid.uuid4()),
        "type": type,
        "key": key,
        "name": name,
        "description": description,
        "category": category,
        "icon": icon,
        "color": color,
        "version": version,
        "schema": schema or {},
        "ui_schema": ui_schema or [],
        "execution": execution or {},
        "validation": validation or {},
        "tags": tags or [],
        "author": author,
        "visibility": visibility,
        "enabled": enabled,
        "extras": extras or {},
        "created_at": _now(),
        "updated_at": _now(),
    }
