"""Workflow CRUD + duplicate + validate + share routes."""
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone
import secrets
import uuid

from schemas import Workflow, WorkflowCreate, WorkflowUpdate, ValidationResult
from database import get_db
from services.validator import validate_workflow

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _now():
    return datetime.now(timezone.utc).isoformat()


@router.get("", response_model=list[Workflow])
async def list_workflows():
    db = get_db()
    docs = await db.workflows.find({}, {"_id": 0}).sort("updated_at", -1).to_list(500)
    return [Workflow(**d) for d in docs]


@router.post("", response_model=Workflow)
async def create_workflow(payload: WorkflowCreate):
    db = get_db()
    wf = Workflow(**payload.model_dump())
    await db.workflows.insert_one(wf.model_dump())
    return wf


@router.get("/{workflow_id}", response_model=Workflow)
async def get_workflow(workflow_id: str):
    db = get_db()
    doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Workflow not found")
    return Workflow(**doc)


@router.put("/{workflow_id}", response_model=Workflow)
async def update_workflow(workflow_id: str, payload: WorkflowUpdate):
    db = get_db()
    doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Workflow not found")

    update_dict = {k: v for k, v in payload.model_dump(exclude_unset=True).items() if v is not None}
    # Pydantic models inside need to be dict for Mongo
    for k in ("nodes", "edges"):
        if k in update_dict:
            update_dict[k] = [item.model_dump() if hasattr(item, "model_dump") else item for item in update_dict[k]]
    update_dict["updated_at"] = _now()
    await db.workflows.update_one({"id": workflow_id}, {"$set": update_dict})
    new_doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    return Workflow(**new_doc)


@router.delete("/{workflow_id}")
async def delete_workflow(workflow_id: str):
    db = get_db()
    res = await db.workflows.delete_one({"id": workflow_id})
    if res.deleted_count == 0:
        raise HTTPException(404, "Workflow not found")
    return {"ok": True}


@router.post("/{workflow_id}/duplicate", response_model=Workflow)
async def duplicate_workflow(workflow_id: str):
    db = get_db()
    doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Workflow not found")
    new_wf = Workflow(
        name=f"{doc['name']} (Copy)",
        description=doc.get("description", ""),
        nodes=doc.get("nodes", []),
        edges=doc.get("edges", []),
        viewport=doc.get("viewport", {"x": 0, "y": 0, "zoom": 1}),
    )
    await db.workflows.insert_one(new_wf.model_dump())
    return new_wf


@router.post("/{workflow_id}/validate", response_model=ValidationResult)
async def validate(workflow_id: str):
    db = get_db()
    doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Workflow not found")
    return validate_workflow(doc["nodes"], doc["edges"])


@router.post("/{workflow_id}/share")
async def create_share_link(workflow_id: str):
    db = get_db()
    doc = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Workflow not found")
    token = doc.get("share_token") or secrets.token_urlsafe(12)
    await db.workflows.update_one(
        {"id": workflow_id},
        {"$set": {"share_token": token, "updated_at": _now()}},
    )
    return {"share_token": token}


@router.delete("/{workflow_id}/share")
async def revoke_share_link(workflow_id: str):
    db = get_db()
    await db.workflows.update_one(
        {"id": workflow_id},
        {"$unset": {"share_token": ""}, "$set": {"updated_at": _now()}},
    )
    return {"ok": True}
