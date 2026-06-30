"""Execution routes - start, list, get, stream, approve/reject."""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from datetime import datetime, timezone
import asyncio
import json
import uuid

from database import get_db
from services.executor import execute_workflow, _resume_execution

router = APIRouter(tags=["executions"])


@router.post("/execute/{workflow_id}")
async def start_execution(workflow_id: str, background: BackgroundTasks):
    db = get_db()
    wf = await db.workflows.find_one({"id": workflow_id}, {"_id": 0})
    if not wf:
        raise HTTPException(404, "Workflow not found")

    execution_id = str(uuid.uuid4())
    exec_doc = {
        "id": execution_id, "workflow_id": workflow_id, "workflow_name": wf.get("name", ""),
        "status": "pending", "started_at": datetime.now(timezone.utc).isoformat(),
        "finished_at": None, "duration_ms": None, "logs": [],
        "node_outputs": {}, "node_status": {}, "error": None,
        "pending_node_id": None, "pending_node_label": None, "approval_decision": None,
    }
    await db.executions.insert_one(exec_doc)
    background.add_task(execute_workflow, db, wf, execution_id)
    return {"execution_id": execution_id, "status": "started"}


@router.get("/executions")
async def list_executions(workflow_id: str | None = None, limit: int = 50):
    db = get_db()
    q = {"workflow_id": workflow_id} if workflow_id else {}
    return await db.executions.find(q, {"_id": 0}).sort("started_at", -1).to_list(limit)


@router.get("/executions/{execution_id}")
async def get_execution(execution_id: str):
    db = get_db()
    doc = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Execution not found")
    return doc


@router.post("/executions/{execution_id}/approve")
async def approve_execution(execution_id: str, background: BackgroundTasks):
    return await _decide(execution_id, "approved", background)


@router.post("/executions/{execution_id}/reject")
async def reject_execution(execution_id: str, background: BackgroundTasks):
    return await _decide(execution_id, "rejected", background)


async def _decide(execution_id: str, decision: str, background: BackgroundTasks):
    db = get_db()
    doc = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Execution not found")
    if doc["status"] != "paused":
        raise HTTPException(400, f"Execution is not paused (status={doc['status']})")
    await db.executions.update_one(
        {"id": execution_id},
        {"$set": {"approval_decision": decision, "status": "running"}},
    )
    background.add_task(_resume_execution, db, execution_id)
    return {"ok": True, "decision": decision}


@router.get("/executions/{execution_id}/stream")
async def stream_execution(execution_id: str):
    db = get_db()

    async def event_generator():
        last_signature = None
        for _ in range(600):  # up to 2.5 minutes
            doc = await db.executions.find_one({"id": execution_id}, {"_id": 0})
            if not doc:
                yield f"event: error\ndata: {json.dumps({'error': 'not found'})}\n\n"
                return
            sig = (
                doc["status"],
                len(doc.get("logs", [])),
                json.dumps(doc.get("node_status", {}), sort_keys=True),
                doc.get("pending_node_id"),
            )
            if sig != last_signature:
                last_signature = sig
                payload = {
                    "status": doc["status"],
                    "logs": doc.get("logs", []),
                    "node_status": doc.get("node_status", {}),
                    "duration_ms": doc.get("duration_ms"),
                    "error": doc.get("error"),
                    "pending_node_id": doc.get("pending_node_id"),
                    "pending_node_label": doc.get("pending_node_label"),
                }
                yield f"data: {json.dumps(payload)}\n\n"
            if doc["status"] in ("success", "failed"):
                return
            await asyncio.sleep(0.25)

    return StreamingResponse(
        event_generator(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )
