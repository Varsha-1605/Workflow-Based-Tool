"""Public shared-workflow route (read-only)."""
from fastapi import APIRouter, HTTPException
from database import get_db

router = APIRouter(prefix="/shared", tags=["shared"])


@router.get("/{token}")
async def get_shared_workflow(token: str):
    db = get_db()
    doc = await db.workflows.find_one({"share_token": token}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Shared workflow not found")
    # Strip internal fields - only return public-safe data
    return {
        "id": doc["id"],
        "name": doc.get("name", ""),
        "description": doc.get("description", ""),
        "nodes": doc.get("nodes", []),
        "edges": doc.get("edges", []),
        "viewport": doc.get("viewport", {"x": 0, "y": 0, "zoom": 1}),
        "updated_at": doc.get("updated_at"),
    }
