"""Generic Platform Object (PO) abstraction.

Every extensible thing in the platform - Agents, Apps, Tools, Workflows,
Triggers, Actions, Plugins, Templates, Nodes, Connectors, Memory providers,
Knowledge sources, ... - SHOULD be representable as a `PlatformObject`.

This module ONLY defines the common container shape, factory, and migration
helpers. It does NOT:
    * implement Apps / Tools / Workflows / Plugins
    * touch the runtime (Planner / ContextEngine / Executors)
    * impose any new API on existing routers

Backward compatibility is the headline constraint:
    1. Every field the existing `make_definition()` produced remains at the
       exact same top-level path with the exact same defaults.
    2. The new PO-only sections (metadata, ownership, permissions,
       platform_object_version, __platform_object__) are *additive*.
    3. Documents authored before this refactor are normalized lazily on read
       (via `normalize_platform_object`) and backfilled on startup (via
       `backfill_platform_object_fields`).

Shape of a Platform Object (frozen as of v1.0.0):

    {
      # ---- Core identifiers ----
      "id":        "<uuid>",
      "type":      "agent" | "app" | "tool" | ... ,
      "key":       "<stable identifier within `type`>",
      "__platform_object__": True,
      "platform_object_version": "1.0.0",

      # ---- Display / discovery ----
      "name":        "<human-readable name>",
      "description": "<short description>",
      "category":    "<grouping bucket>",
      "icon":        "<lucide icon name>",
      "color":       "<#hex color>",
      "tags":        [str, ...],
      "version":     "<semver of THIS object>",

      # ---- Schemas ----
      "schema":     {<JSON Schema for config>},
      "ui_schema":  [<field-by-field UI hints>],
      "validation": {<required keys / cross-field rules>},
      "execution":  {<runtime execution metadata; opaque to PO layer>},

      # ---- Lifecycle ----
      "enabled":    True | False,
      "visibility": "public" | "internal" | "private" | "unlisted",

      # ---- Generic sections (PO-only) ----
      "metadata":    {created_at, updated_at, created_by, updated_by,
                      labels, annotations, deprecated, deprecation_reason},
      "ownership":   {owner_id, owner_type, owner_name, workspace_id, org_id},
      "permissions": {read, write, execute, delete, share, roles},

      # ---- Legacy mirror fields (kept at top-level for back-compat) ----
      "author":     "<owner_id mirror>",
      "created_at": "<metadata.created_at mirror>",
      "updated_at": "<metadata.updated_at mirror>",

      # ---- Catch-all ----
      "extras":     {<free-form>},
    }
"""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Any, Iterable, Optional
import uuid


PLATFORM_OBJECT_VERSION = "1.0.0"

# Allowed values for `type`. Kept open; future kinds (app/tool/workflow/etc.)
# are explicitly NOT registered here yet - they'll be enabled by a follow-up
# milestone. We declare the namespace so callers can sanity-check.
OBJECT_KINDS: set[str] = {
    "agent", "app", "tool", "trigger", "action",
    "node", "template", "plugin", "workflow",
    "connector", "memory", "knowledge",
}

# Allowed visibility values.
VISIBILITY_VALUES: set[str] = {"public", "internal", "private", "unlisted"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_metadata(now: str | None = None) -> dict:
    ts = now or _now()
    return {
        "created_at": ts,
        "updated_at": ts,
        "created_by": "system",
        "updated_by": "system",
        "labels": {},
        "annotations": {},
        "deprecated": False,
        "deprecation_reason": None,
    }


def _default_ownership(owner_id: str = "system") -> dict:
    return {
        "owner_id": owner_id,
        "owner_type": "system",
        "owner_name": "System",
        "workspace_id": None,
        "org_id": None,
    }


def _default_permissions() -> dict:
    return {
        "read":    ["public"],
        "write":   ["owner", "admin"],
        "execute": ["public"],
        "delete":  ["owner", "admin"],
        "share":   ["owner", "admin"],
        "roles":   [],
    }


# ----------------------------------------------------------------------
# Factory
# ----------------------------------------------------------------------
def make_platform_object(
    *,
    type: str,
    key: str,
    name: str,
    description: str = "",
    category: str = "",
    icon: str = "Box",
    color: str = "#52525B",
    version: str = "1.0.0",
    tags: Optional[list[str]] = None,
    schema: Optional[dict] = None,
    ui_schema: Optional[list] = None,
    execution: Optional[dict] = None,
    validation: Optional[dict] = None,
    enabled: bool = True,
    visibility: str = "public",
    author: str = "system",
    ownership: Optional[dict] = None,
    permissions: Optional[dict] = None,
    metadata: Optional[dict] = None,
    extras: Optional[dict] = None,
    id: Optional[str] = None,
    strict: bool = True,
) -> dict:
    """Produce a fully-formed Platform Object document."""
    if strict and type not in OBJECT_KINDS:
        raise ValueError(f"Unknown platform object type: {type}")
    if visibility not in VISIBILITY_VALUES:
        raise ValueError(f"Unknown visibility: {visibility}")

    ts = _now()
    meta = _default_metadata(ts)
    if metadata:
        meta.update({k: v for k, v in metadata.items() if v is not None})
    if author and not meta.get("created_by"):
        meta["created_by"] = author

    own = _default_ownership(owner_id=author)
    if ownership:
        own.update({k: v for k, v in ownership.items() if v is not None})

    perms = _default_permissions()
    if permissions:
        perms.update({k: v for k, v in permissions.items() if v is not None})

    doc = {
        # core
        "id": id or str(uuid.uuid4()),
        "type": type,
        "key": key,
        "__platform_object__": True,
        "platform_object_version": PLATFORM_OBJECT_VERSION,
        # display
        "name": name,
        "description": description,
        "category": category,
        "icon": icon,
        "color": color,
        "tags": list(tags or []),
        "version": version,
        # schemas
        "schema": dict(schema or {}),
        "ui_schema": list(ui_schema or []),
        "validation": dict(validation or {}),
        "execution": dict(execution or {}),
        # lifecycle
        "enabled": enabled,
        "visibility": visibility,
        # generic sections
        "metadata": meta,
        "ownership": own,
        "permissions": perms,
        # legacy mirrors (kept for back-compat with pre-PO code paths)
        "author": author,
        "created_at": meta["created_at"],
        "updated_at": meta["updated_at"],
        # catch-all
        "extras": dict(extras or {}),
    }
    return doc


# ----------------------------------------------------------------------
# Normalization / migration of older documents
# ----------------------------------------------------------------------
def is_platform_object(doc: dict | None) -> bool:
    return bool(doc and doc.get("__platform_object__"))


def normalize_platform_object(doc: dict) -> dict:
    """Idempotently bring `doc` to the current PO shape.

    Safe to call on:
        * brand-new PO documents (returns them mostly unchanged)
        * old `make_definition` documents (adds the new sections with defaults)
        * partially-filled documents (fills missing sub-fields)

    Returns a NEW dict; never mutates the input in place.
    """
    if not isinstance(doc, dict):
        return doc

    out = dict(doc)

    # --- type marker / PO version ---
    out["__platform_object__"] = True
    out.setdefault("platform_object_version", PLATFORM_OBJECT_VERSION)

    # --- ensure top-level scalar defaults ---
    out.setdefault("description", "")
    out.setdefault("category", "")
    out.setdefault("icon", "Box")
    out.setdefault("color", "#52525B")
    out.setdefault("version", "1.0.0")
    out.setdefault("tags", [])
    out.setdefault("schema", {})
    out.setdefault("ui_schema", [])
    out.setdefault("validation", {})
    out.setdefault("execution", {})
    out.setdefault("enabled", True)
    out.setdefault("visibility", "public")
    out.setdefault("author", "system")
    out.setdefault("extras", {})

    # --- metadata block ---
    meta = dict(out.get("metadata") or {})
    base_meta = _default_metadata()
    for k, v in base_meta.items():
        meta.setdefault(k, v)
    # Sync top-level legacy timestamps if present
    if out.get("created_at"):
        meta.setdefault("created_at", out["created_at"])
        meta["created_at"] = out["created_at"]
    if out.get("updated_at"):
        meta.setdefault("updated_at", out["updated_at"])
        meta["updated_at"] = out["updated_at"]
    if out.get("author"):
        meta.setdefault("created_by", out["author"])
    out["metadata"] = meta
    # Keep legacy mirrors aligned
    out.setdefault("created_at", meta["created_at"])
    out.setdefault("updated_at", meta["updated_at"])

    # --- ownership block ---
    own = dict(out.get("ownership") or {})
    for k, v in _default_ownership(owner_id=out.get("author", "system")).items():
        own.setdefault(k, v)
    out["ownership"] = own

    # --- permissions block ---
    perms = dict(out.get("permissions") or {})
    for k, v in _default_permissions().items():
        perms.setdefault(k, v)
    out["permissions"] = perms

    return out


def normalize_many(docs: Iterable[dict]) -> list[dict]:
    return [normalize_platform_object(d) for d in docs]


# ----------------------------------------------------------------------
# Permission helpers (lightweight stub - real authz comes later)
# ----------------------------------------------------------------------
def check_permission(
    doc: dict,
    action: str,
    *,
    principal_roles: Iterable[str] = ("public",),
    principal_id: Optional[str] = None,
) -> bool:
    """Check whether `principal_roles` (or `principal_id`) may perform `action`.

    The platform owns no authn yet; this helper exists so future Apps/Tools/
    Workflows can call into a single decision point. Today it returns True
    when the action's role list contains any of `principal_roles`, or contains
    `'public'`, or when the principal is the owner.
    """
    if not isinstance(doc, dict):
        return False
    perms = (doc.get("permissions") or _default_permissions())
    grants = set(perms.get(action) or [])
    if "public" in grants:
        return True
    if principal_id and principal_id == (doc.get("ownership") or {}).get("owner_id"):
        return True
    return bool(grants.intersection(set(principal_roles)))


# ----------------------------------------------------------------------
# Backfill: ensure existing rows in `definitions` collection are PO-shaped.
# Idempotent; safe to run on every startup.
# ----------------------------------------------------------------------
async def backfill_platform_object_fields(db) -> dict:
    """Add PO-only sections to any pre-existing definitions that lack them.

    Returns a summary `{updated: int, scanned: int}`.
    """
    scanned = 0
    updated = 0
    cursor = db.definitions.find({}, {"_id": 0})
    async for doc in cursor:
        scanned += 1
        if is_platform_object(doc) and all(
            doc.get(k) is not None for k in ("metadata", "ownership", "permissions")
        ):
            continue
        normalized = normalize_platform_object(doc)
        # Only $set the fields that meaningfully change to keep writes lean.
        set_payload = {
            "__platform_object__": True,
            "platform_object_version": normalized["platform_object_version"],
            "metadata": normalized["metadata"],
            "ownership": normalized["ownership"],
            "permissions": normalized["permissions"],
        }
        # Also backfill any other previously-optional top-level scalars.
        for k in ("tags", "schema", "ui_schema", "validation", "execution",
                  "category", "icon", "color", "description", "version",
                  "visibility", "extras"):
            if k not in doc:
                set_payload[k] = normalized[k]
        await db.definitions.update_one({"id": doc["id"]}, {"$set": set_payload})
        updated += 1
    return {"scanned": scanned, "updated": updated}


__all__ = [
    "PLATFORM_OBJECT_VERSION",
    "OBJECT_KINDS",
    "VISIBILITY_VALUES",
    "make_platform_object",
    "normalize_platform_object",
    "normalize_many",
    "is_platform_object",
    "check_permission",
    "backfill_platform_object_fields",
]
