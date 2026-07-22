"""Agent catalog route - now backed by the Definition Registry for backward
compatibility with the existing frontend palette."""
from fastapi import APIRouter
from database import get_db

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("")
async def list_agents():
    db = get_db()
    defs = await db.definitions.find(
        {"type": "agent", "enabled": True}, {"_id": 0}
    ).to_list(500)
    # Adapt Definition -> legacy AGENT_CATALOG shape consumed by the React palette
    out = []
    for d in defs:
        extras = d.get("extras") or {}
        out.append({
            "type": d["key"],
            "label": d["name"],
            "category": d.get("category", "Other"),
            "icon": d.get("icon", "Box"),
            "color": d.get("color", "#52525B"),
            "description": d.get("description", ""),
            "inputs": extras.get("inputs", 1),
            "outputs": extras.get("outputs", 1),
            "config_schema": d.get("ui_schema", []),
            "definition_id": d["id"],
            "version": d.get("version", "1.0.0"),
        })
    return out
