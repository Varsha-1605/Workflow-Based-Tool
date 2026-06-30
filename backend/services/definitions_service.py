"""Universal Definition System - the metadata foundation of the platform.

Every extensible component (Agent, App, Tool, Trigger, Action, Node, Template,
Plugin, Workflow, ...) is represented as a Definition in a single
`definitions` collection. The runtime resolves execution via the `execution`
metadata on each definition rather than via hardcoded Python registries.

As of the Generic Platform Object milestone, every Definition produced here is
also a `PlatformObject` (see services/platform_object.py). Existing fields,
shape, and API contracts are preserved unchanged; the new PO sections
(metadata, ownership, permissions, platform_object_version) are added
additively.
"""
from typing import Optional

from services.platform_object import (
    make_platform_object,
    normalize_platform_object,
)

# Public set used by the definitions router for whitelisting. Subset of
# OBJECT_KINDS - intentionally narrower until follow-up milestones enable the
# other kinds.
DEFINITION_TYPES = {
    "agent", "app", "tool", "trigger", "action",
    "node", "template", "plugin",
}


def make_definition(
    *,
    type: str,
    key: str,
    name: str,
    description: str = "",
    category: str = "",
    icon: str = "Box",
    color: str = "#52525B",
    version: str = "1.0.0",
    schema: Optional[dict] = None,
    ui_schema: Optional[list] = None,
    execution: Optional[dict] = None,
    validation: Optional[dict] = None,
    tags: Optional[list[str]] = None,
    author: str = "system",
    visibility: str = "public",
    enabled: bool = True,
    extras: Optional[dict] = None,
    # New PO fields (all optional; defaults applied by make_platform_object)
    ownership: Optional[dict] = None,
    permissions: Optional[dict] = None,
    metadata: Optional[dict] = None,
) -> dict:
    """Factory that produces a Definition document.

    The returned document is also a `PlatformObject`: it carries metadata,
    ownership, permissions, and the platform_object_version stamp in addition
    to every field that pre-PO callers expect at the top level.
    """
    if type not in DEFINITION_TYPES:
        raise ValueError(f"Unknown definition type: {type}")
    return make_platform_object(
        type=type, key=key, name=name,
        description=description, category=category, icon=icon, color=color,
        version=version, tags=tags,
        schema=schema, ui_schema=ui_schema,
        execution=execution, validation=validation,
        enabled=enabled, visibility=visibility,
        author=author,
        ownership=ownership, permissions=permissions, metadata=metadata,
        extras=extras,
        strict=False,  # `app/tool/...` may not be enabled yet but they're
                       # legal definition types; we already validated above.
    )


def normalize_definition(doc: dict) -> dict:
    """Adapter: take any (possibly legacy) definition document and return it
    in canonical Platform Object shape. Idempotent."""
    return normalize_platform_object(doc)
