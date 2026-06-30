"""Workflow execution engine - graph traversal + agent invocation."""
import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from services.agents_runtime import run_agent
from services.validator import validate_workflow


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


async def execute_workflow(db, workflow: dict, execution_id: str):
    """Run the workflow and emit logs to MongoDB execution document."""
    nodes = workflow["nodes"]
    edges = workflow["edges"]

    # Build adjacency
    adj: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    incoming: dict[str, int] = {n["id"]: 0 for n in nodes}
    for e in edges:
        if e["source"] in adj:
            adj[e["source"]].append(e["target"])
            incoming[e["target"]] = incoming.get(e["target"], 0) + 1
    nodes_by_id = {n["id"]: n for n in nodes}

    async def log(level: str, message: str, node_id: str = None, node_label: str = None, duration_ms: int = None):
        entry = {
            "timestamp": _now_iso(),
            "node_id": node_id,
            "node_label": node_label,
            "level": level,
            "message": message,
            "duration_ms": duration_ms,
        }
        await db.executions.update_one(
            {"id": execution_id},
            {"$push": {"logs": entry}},
        )

    async def set_status(status: str, **extras):
        upd = {"status": status, **extras}
        await db.executions.update_one({"id": execution_id}, {"$set": upd})

    async def set_node_status(node_id: str, status: str):
        await db.executions.update_one(
            {"id": execution_id},
            {"$set": {f"node_status.{node_id}": status}},
        )

    started = time.time()
    await set_status("running", node_status={})
    await log("info", f"Starting workflow '{workflow['name']}'")

    # Validate first
    v = validate_workflow(nodes, edges)
    if not v.valid:
        for issue in v.issues:
            await log("error" if issue.severity == "error" else "warn", issue.message, node_id=issue.node_id)
        await set_status("failed", finished_at=_now_iso(), error="Validation failed")
        return

    # Find start nodes (no incoming)
    queue = [n["id"] for n in nodes if incoming.get(n["id"], 0) == 0]
    visited: set[str] = set()
    outputs: dict[str, Any] = {}

    while queue:
        node_id = queue.pop(0)
        if node_id in visited:
            continue
        node = nodes_by_id.get(node_id)
        if not node:
            continue
        visited.add(node_id)

        node_label = node["data"]["label"]
        node_type = node["data"]["nodeType"]
        config = node["data"].get("config", {})

        # Collect inputs from predecessors
        preds = [e["source"] for e in edges if e["target"] == node_id]
        if not preds:
            input_data = None
        elif len(preds) == 1:
            input_data = outputs.get(preds[0])
        else:
            input_data = [outputs.get(p) for p in preds]

        await set_node_status(node_id, "running")
        await log("info", f"Node started", node_id=node_id, node_label=node_label)
        node_start = time.time()
        try:
            result = await run_agent(node_type, config, input_data)
            duration = int((time.time() - node_start) * 1000)
            outputs[node_id] = result
            await db.executions.update_one(
                {"id": execution_id},
                {"$set": {f"node_outputs.{node_id}": result}},
            )
            await set_node_status(node_id, "success")
            await log("success", "Node completed", node_id=node_id, node_label=node_label, duration_ms=duration)
        except Exception as e:
            duration = int((time.time() - node_start) * 1000)
            await set_node_status(node_id, "failed")
            await log("error", f"Node failed: {e}", node_id=node_id, node_label=node_label, duration_ms=duration)
            await set_status("failed", finished_at=_now_iso(), error=str(e),
                             duration_ms=int((time.time() - started) * 1000))
            return

        # Enqueue successors. For condition nodes, only follow the matching branch.
        out_edges = [e for e in edges if e["source"] == node_id]
        if node_type == "condition":
            branch = "true" if result.get("result") else "false"
            out_edges = [e for e in out_edges if (e.get("sourceHandle") or "true") == branch]
        for e in out_edges:
            queue.append(e["target"])

        # Pacing - lets the UI animate
        await asyncio.sleep(0.15)

    total_ms = int((time.time() - started) * 1000)
    await set_status("success", finished_at=_now_iso(), duration_ms=total_ms)
    await log("success", f"Workflow completed in {total_ms}ms")
