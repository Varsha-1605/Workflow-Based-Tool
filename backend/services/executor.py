"""Workflow execution engine - topological with true parallel branches + pause/resume."""
import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from services.agents_runtime import run_agent
from services.validator import validate_workflow
from services.execution.planner import ExecutionPlanner


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


async def _resume_execution(db, execution_id: str):
    """Internal helper to resume a paused execution after approval/rejection."""
    doc = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not doc:
        return
    # We're called right after the API sets status=running + approval_decision,
    # so check that approval_decision is present (not the paused status itself).
    if not doc.get("approval_decision"):
        return
    wf = await db.workflows.find_one({"id": doc["workflow_id"]}, {"_id": 0})
    if not wf:
        return
    # Build inputs from current outputs to feed back into the loop
    await execute_workflow(
        db, wf, execution_id,
        resume_state={
            "outputs": doc.get("node_outputs", {}),
            "node_status": doc.get("node_status", {}),
            "approval_decision": doc.get("approval_decision"),
        },
    )


async def execute_workflow(db, workflow: dict, execution_id: str, resume_state: dict | None = None):
    """Topological execution with parallel sibling dispatch + pause on human_approval."""
    nodes = workflow["nodes"]
    edges = workflow["edges"]
    nodes_by_id = {n["id"]: n for n in nodes}
    planner = ExecutionPlanner(db)
    shared_context: dict = {"node_outputs": {}, "shared": {}}

    # Adjacency + predecessor counts
    successors: dict[str, list[dict]] = {n["id"]: [] for n in nodes}
    predecessors: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for e in edges:
        if e["source"] in successors:
            successors[e["source"]].append(e)
        if e["target"] in predecessors:
            predecessors[e["target"]].append(e["source"])

    async def log(level: str, message: str, node_id: str = None, node_label: str = None, duration_ms: int = None):
        entry = {
            "timestamp": _now_iso(),
            "node_id": node_id,
            "node_label": node_label,
            "level": level,
            "message": message,
            "duration_ms": duration_ms,
        }
        await db.executions.update_one({"id": execution_id}, {"$push": {"logs": entry}})

    async def set_status(status: str, **extras):
        await db.executions.update_one({"id": execution_id}, {"$set": {"status": status, **extras}})

    async def set_node_status(node_id: str, status: str):
        await db.executions.update_one(
            {"id": execution_id}, {"$set": {f"node_status.{node_id}": status}}
        )

    # Initialize / resume state
    if resume_state:
        outputs: dict[str, Any] = dict(resume_state.get("outputs", {}))
        node_status: dict[str, str] = dict(resume_state.get("node_status", {}))
        # Clear the awaiting_approval marker so the node can be picked up again
        for nid, st in list(node_status.items()):
            if st == "awaiting_approval":
                del node_status[nid]
        approval_decision = resume_state.get("approval_decision")
        started = time.time()
        await set_status("running", pending_node_id=None, approval_decision=None)
        await log("info", f"Resumed (decision={approval_decision})")
    else:
        outputs = {}
        node_status = {}
        approval_decision = None
        started = time.time()
        await set_status("running", node_status={}, node_outputs={})
        await log("info", f"Starting workflow '{workflow['name']}'")
        v = validate_workflow(nodes, edges)
        if not v.valid:
            for issue in v.issues:
                await log("error" if issue.severity == "error" else "warn",
                          issue.message, node_id=issue.node_id)
            await set_status("failed", finished_at=_now_iso(), error="Validation failed")
            return

    async def run_one(node):
        node_id = node["id"]
        await set_node_status(node_id, "running")
        node_status[node_id] = "running"
        await log("info", "Node started", node_id=node_id, node_label=node["data"]["label"])
        t0 = time.time()
        try:
            preds = predecessors.get(node_id, [])
            if not preds:
                input_data = None
            elif len(preds) == 1:
                input_data = outputs.get(preds[0])
            else:
                input_data = [outputs.get(p) for p in preds]
            # Approval gate: inject decision
            if node["data"]["nodeType"] == "human_approval" and approval_decision is not None:
                result = {"approver": node["data"].get("config", {}).get("approver", "manager"),
                          "approved": approval_decision == "approved",
                          "decision": approval_decision, "auto": False}
                await asyncio.sleep(0.1)
            else:
                preds_list = predecessors.get(node_id, [])
                pred_outputs = [outputs.get(p) for p in preds_list] if preds_list else []
                shared_context["node_outputs"] = outputs
                shared_context["input"] = pred_outputs[0] if len(pred_outputs) == 1 else pred_outputs
                result = await planner.run_definition(node, pred_outputs, shared_context)
            duration = int((time.time() - t0) * 1000)
            outputs[node_id] = result
            node_status[node_id] = "success"
            await db.executions.update_one(
                {"id": execution_id},
                {"$set": {f"node_outputs.{node_id}": result, f"node_status.{node_id}": "success"}},
            )
            await log("success", "Node completed", node_id=node_id,
                      node_label=node["data"]["label"], duration_ms=duration)
            return True, result
        except Exception as e:
            duration = int((time.time() - t0) * 1000)
            node_status[node_id] = "failed"
            await set_node_status(node_id, "failed")
            await log("error", f"Node failed: {e}", node_id=node_id,
                      node_label=node["data"]["label"], duration_ms=duration)
            return False, None

    def ready_nodes() -> list[dict]:
        out = []
        for n in nodes:
            nid = n["id"]
            if nid in node_status:
                continue
            preds = predecessors.get(nid, [])
            if not preds:
                # start node
                out.append(n)
                continue
            # All predecessors must have completed
            pred_states = [node_status.get(p) for p in preds]
            if any(s is None or s in ("running",) for s in pred_states):
                continue
            if any(s == "failed" for s in pred_states):
                # mark this node as skipped (do not run)
                node_status[nid] = "skipped"
                continue
            # Check condition routing - was this edge actually selected?
            incoming_edges = [e for e in edges if e["target"] == nid]
            selectable = False
            for e in incoming_edges:
                src = e["source"]
                src_node = nodes_by_id.get(src)
                if node_status.get(src) != "success":
                    continue
                if src_node and src_node["data"]["nodeType"] == "condition":
                    branch_taken = outputs.get(src, {}).get("branch")
                    handle = e.get("sourceHandle") or "true"
                    if handle == branch_taken:
                        selectable = True
                        break
                else:
                    selectable = True
                    break
            if selectable:
                out.append(n)
            else:
                # All predecessors success, but none routed here -> skip
                node_status[nid] = "skipped"
        return out

    # Main loop - run all currently-ready nodes in parallel each iteration
    while True:
        ready = ready_nodes()
        if not ready:
            break

        # Check if any of the ready nodes is a human_approval awaiting decision
        approval_node = next(
            (n for n in ready if n["data"]["nodeType"] == "human_approval" and approval_decision is None),
            None,
        )
        if approval_node:
            await set_status(
                "paused",
                pending_node_id=approval_node["id"],
                pending_node_label=approval_node["data"]["label"],
            )
            await log("warn", f"Awaiting human approval on '{approval_node['data']['label']}'",
                      node_id=approval_node["id"], node_label=approval_node["data"]["label"])
            await set_node_status(approval_node["id"], "awaiting_approval")
            return  # exits; resumed via /approve endpoint

        # Run all ready nodes truly in parallel
        results = await asyncio.gather(*[run_one(n) for n in ready])
        if any(not ok for ok, _ in results):
            await set_status("failed", finished_at=_now_iso(),
                             duration_ms=int((time.time() - started) * 1000),
                             error="A node failed")
            return

        # Reset approval_decision so subsequent approval nodes pause again
        approval_decision = None
        await asyncio.sleep(0.05)

    total_ms = int((time.time() - started) * 1000)
    await set_status("success", finished_at=_now_iso(), duration_ms=total_ms,
                     pending_node_id=None, pending_node_label=None)
    await log("success", f"Workflow completed in {total_ms}ms")
