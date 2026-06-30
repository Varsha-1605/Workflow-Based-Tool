"""Generic Definition Registry routes - works with ANY definition type.

The registry has no hardcoded logic for individual entities. Frontend and other
services request definitions through these endpoints and dynamically render /
execute based on the returned metadata.

As of the Generic Platform Object milestone, every response is normalized
through `normalize_platform_object` so legacy documents always come out in
the canonical PO shape (metadata / ownership / permissions sections present).
"""
from fastapi import APIRouter, HTTPException, Query
from datetime import datetime, timezone
from typing import Optional

from database import get_db
from services.definitions_service import (
    make_definition,
    DEFINITION_TYPES,
    normalize_definition,
)
from services.platform_object import normalize_many

router = APIRouter(prefix="/definitions", tags=["definitions"])


def _now():
    return datetime.now(timezone.utc).isoformat()


# Fields accepted on POST/PUT. Includes both the legacy fields AND the new
# Platform Object sections so external clients can manage them.
_WRITABLE_FIELDS = {
    # core / display
    "type", "key", "name", "description", "category", "icon", "color",
    "version", "schema", "ui_schema", "execution", "validation", "tags",
    "author", "visibility", "enabled", "extras",
    # PO additions
    "ownership", "permissions", "metadata",
}


@router.get("")
async def list_definitions(
    type: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    enabled: Optional[bool] = Query(None),
):
    db = get_db()
    q = {}
    if type:
        if type not in DEFINITION_TYPES:
            raise HTTPException(400, f"Unknown type. Allowed: {sorted(DEFINITION_TYPES)}")
        q["type"] = type
    if category:
        q["category"] = category
    if enabled is not None:
        q["enabled"] = enabled
    docs = await db.definitions.find(q, {"_id": 0}).sort("name", 1).to_list(1000)
    return normalize_many(docs)


@router.get("/{def_id}")
async def get_definition(def_id: str):
    db = get_db()
    # Accept either id or (type+key) lookup via "type:key" form
    if ":" in def_id:
        type_, key = def_id.split(":", 1)
        doc = await db.definitions.find_one({"type": type_, "key": key}, {"_id": 0})
    else:
        doc = await db.definitions.find_one({"id": def_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Definition not found")
    return normalize_definition(doc)


@router.post("")
async def create_definition(payload: dict):
    db = get_db()
    if "type" not in payload or "key" not in payload or "name" not in payload:
        raise HTTPException(400, "type, key, and name are required")
    if payload["type"] not in DEFINITION_TYPES:
        raise HTTPException(400, f"Unknown type. Allowed: {sorted(DEFINITION_TYPES)}")
    existing = await db.definitions.find_one({"type": payload["type"], "key": payload["key"]})
    if existing:
        raise HTTPException(409, f"Definition ({payload['type']}, {payload['key']}) already exists")
    doc = make_definition(**{k: v for k, v in payload.items() if k in _WRITABLE_FIELDS})
    await db.definitions.insert_one(doc)
    # Remove MongoDB's _id before returning (ObjectId is not JSON serializable)
    doc.pop("_id", None)
    return normalize_definition(doc)


@router.put("/{def_id}")
async def update_definition(def_id: str, payload: dict):
    db = get_db()
    doc = await db.definitions.find_one({"id": def_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Definition not found")
    if doc.get("author") == "system" and payload.get("key") and payload["key"] != doc["key"]:
        raise HTTPException(400, "Cannot change key of a system definition")
    updates = {k: v for k, v in payload.items() if k != "id" and k != "_id"}
    ts = _now()
    updates["updated_at"] = ts
    # Keep PO metadata.updated_at in sync without overwriting other metadata fields.
    if isinstance(updates.get("metadata"), dict):
        updates["metadata"] = {**(doc.get("metadata") or {}), **updates["metadata"], "updated_at": ts}
    else:
        new_meta = dict(doc.get("metadata") or {})
        new_meta["updated_at"] = ts
        updates["metadata"] = new_meta
    await db.definitions.update_one({"id": def_id}, {"$set": updates})
    out = await db.definitions.find_one({"id": def_id}, {"_id": 0})
    return normalize_definition(out)


@router.delete("/{def_id}")
async def delete_definition(def_id: str):
    db = get_db()
    doc = await db.definitions.find_one({"id": def_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Definition not found")
    if doc.get("author") == "system":
        raise HTTPException(400, "Cannot delete a system definition; set enabled=false instead")
    await db.definitions.delete_one({"id": def_id})
    return {"ok": True}
