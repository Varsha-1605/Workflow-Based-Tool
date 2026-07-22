"""Workflow execution engine - topological with true parallel branches + pause/resume.

This is the *Workflow Orchestrator* layer. It only schedules nodes and bridges
runtime state into the database. All per-node execution flows through the
ExecutionPlanner via an ExecutionContext (Agent Canvas 18 architecture).

Layered call:
    WorkflowOrchestrator (this file)
        -> ExecutionPlanner.run_node(node, ExecutionContext)
            -> ContextEngine.resolve_value(config, ctx)
                -> Provider.lookup(path, ctx)
            -> Executor.execute(ctx)
"""
import asyncio
import time
from datetime import datetime, timezone
from typing import Any

from services.validator import validate_workflow
from services.execution.planner import ExecutionPlanner
from services.execution.context import ExecutionContext
from services.execution.status import NodeStatus, ExecutionStatus


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


async def _resume_execution(db, execution_id: str):
    """Internal helper to resume a paused execution after approval/rejection."""
    doc = await db.executions.find_one({"id": execution_id}, {"_id": 0})
    if not doc:
        return
    if not doc.get("approval_decision"):
        return
    wf = await db.workflows.find_one({"id": doc["workflow_id"]}, {"_id": 0})
    if not wf:
        return
    await execute_workflow(
        db, wf, execution_id,
        resume_state={
            "outputs": doc.get("node_outputs", {}),
            "node_status": doc.get("node_status", {}),
            "variables": doc.get("variables", {}),
            "approval_decision": doc.get("approval_decision"),
        },
    )


def _build_execution_context(
    workflow: dict,
    execution_id: str,
    planner: ExecutionPlanner,
) -> ExecutionContext:
    """Construct a fresh ExecutionContext for this workflow execution."""
    nodes = workflow.get("nodes", [])
    edges = workflow.get("edges", [])
    nodes_by_id = {n["id"]: n for n in nodes}
    successors: dict[str, list[dict]] = {n["id"]: [] for n in nodes}
    predecessors: dict[str, list[str]] = {n["id"]: [] for n in nodes}
    for e in edges:
        if e["source"] in successors:
            successors[e["source"]].append(e)
        if e["target"] in predecessors:
            predecessors[e["target"]].append(e["source"])

    ctx = ExecutionContext(
        workflow_id=workflow.get("id", ""),
        execution_id=execution_id,
        workflow=workflow,
        nodes_by_id=nodes_by_id,
        edges=edges,
        predecessors_map=predecessors,
        successors_map=successors,
    )
    # Attach a Context Engine eagerly so executors can introspect available
    # providers / namespaces during their first run.
    ctx.context_engine = planner.build_context_engine()
    return ctx


async def execute_workflow(db, workflow: dict, execution_id: str, resume_state: dict | None = None):
    """Topological execution with parallel sibling dispatch + pause on human_approval."""
    nodes = workflow["nodes"]
    edges = workflow["edges"]
    nodes_by_id = {n["id"]: n for n in nodes}
    planner = ExecutionPlanner(db)

    # The single runtime object flowing through the whole execution.
    ctx = _build_execution_context(workflow, execution_id, planner)
    predecessors = ctx.predecessors_map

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
        ctx.set_node_status(node_id, status)
        await db.executions.update_one(
            {"id": execution_id}, {"$set": {f"node_status.{node_id}": status}}
        )

    # Track which skipped-node statuses we've already persisted (ready_nodes is
    # sync, so it can't write to the DB itself).
    persisted_skips: set[str] = set()

    # Initialize / resume state
    if resume_state:
        ctx.node_outputs = dict(resume_state.get("outputs", {}))
        ctx.node_status = dict(resume_state.get("node_status", {}))
        ctx.variables = dict(resume_state.get("variables", {}))  # durable across pause/resume
        persisted_skips = {nid for nid, st in ctx.node_status.items() if st == NodeStatus.SKIPPED}
        # Clear the awaiting_approval marker so the node can be picked up again
        for nid, st in list(ctx.node_status.items()):
            if st == NodeStatus.AWAITING_APPROVAL:
                del ctx.node_status[nid]
        approval_decision = resume_state.get("approval_decision")
        started = time.time()
        await set_status(ExecutionStatus.RUNNING, pending_node_id=None, approval_decision=None)
        await log("info", f"Resumed (decision={approval_decision})")
    else:
        approval_decision = None
        started = time.time()
        await set_status(ExecutionStatus.RUNNING, node_status={}, node_outputs={}, variables={}, errors=[])
        await log("info", f"Starting workflow '{workflow['name']}'")
        v = validate_workflow(nodes, edges)
        if not v.valid:
            for issue in v.issues:
                await log("error" if issue.severity == "error" else "warn",
                          issue.message, node_id=issue.node_id)
            await set_status(ExecutionStatus.FAILED, finished_at=_now_iso(), error="Validation failed")
            return

    async def run_one(node):
        node_id = node["id"]
        await set_node_status(node_id, NodeStatus.RUNNING)
        await log("info", "Node started", node_id=node_id, node_label=node["data"]["label"])
        t0 = time.time()
        try:
            # Approval gate: inject decision and skip executor
            if node["data"]["nodeType"] == "human_approval" and approval_decision is not None:
                result = {"approver": node["data"].get("config", {}).get("approver", "manager"),
                          "approved": approval_decision == "approved",
                          "decision": approval_decision, "auto": False}
                await asyncio.sleep(0.1)
            else:
                # The Planner handles definition resolution, ContextEngine
                # registration, expression substitution, validation, executor
                # selection, and executor invocation. The orchestrator only
                # passes the node + ExecutionContext.
                result = await planner.run_node(node, ctx)
            duration = int((time.time() - t0) * 1000)
            ctx.set_node_output(node_id, result)
            ctx.set_node_status(node_id, NodeStatus.SUCCESS)
            ctx.record_metric(f"{node_id}.duration_ms", duration)
            # Persist output + status, and the variables map (a node may have
            # written to it via ctx.set_variable — keeps `var.*` durable).
            await db.executions.update_one(
                {"id": execution_id},
                {"$set": {
                    f"node_outputs.{node_id}": result,
                    f"node_status.{node_id}": NodeStatus.SUCCESS,
                    "variables": ctx.variables,
                }},
            )
            await log("success", "Node completed", node_id=node_id,
                      node_label=node["data"]["label"], duration_ms=duration)
            return True, result
        except Exception as e:
            duration = int((time.time() - t0) * 1000)
            ctx.set_node_status(node_id, NodeStatus.FAILED)
            structured_error = {
                "node_id": node_id,
                "node_label": node["data"].get("label"),
                "type": type(e).__name__,
                "message": str(e),
                "timestamp": _now_iso(),
            }
            ctx.add_error(structured_error)
            await set_node_status(node_id, NodeStatus.FAILED)
            await db.executions.update_one(
                {"id": execution_id}, {"$push": {"errors": structured_error}}
            )
            await log("error", f"Node failed: {e}", node_id=node_id,
                      node_label=node["data"]["label"], duration_ms=duration)
            return False, None

    def ready_nodes() -> list[dict]:
        out = []
        for n in nodes:
            nid = n["id"]
            if nid in ctx.node_status:
                continue
            preds = predecessors.get(nid, [])
            if not preds:
                # start node
                out.append(n)
                continue
            # All predecessors must have completed
            pred_states = [ctx.node_status.get(p) for p in preds]
            if any(s is None or s == NodeStatus.RUNNING for s in pred_states):
                continue
            if any(s == NodeStatus.FAILED for s in pred_states):
                # a predecessor failed -> this node can never run
                ctx.set_node_status(nid, NodeStatus.SKIPPED)
                continue
            # Check condition routing - was this edge actually selected?
            incoming_edges = [e for e in edges if e["target"] == nid]
            selectable = False
            for e in incoming_edges:
                src = e["source"]
                src_node = nodes_by_id.get(src)
                if ctx.node_status.get(src) != NodeStatus.SUCCESS:
                    continue
                if src_node and src_node["data"]["nodeType"] == "condition":
                    branch_taken = (ctx.node_outputs.get(src) or {}).get("branch")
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
                ctx.set_node_status(nid, NodeStatus.SKIPPED)
        return out

    async def persist_new_skips():
        """ready_nodes() marks skips in-memory only; flush them to the DB so the
        SSE stream / history reflect skipped nodes."""
        for nid, st in list(ctx.node_status.items()):
            if st == NodeStatus.SKIPPED and nid not in persisted_skips:
                persisted_skips.add(nid)
                await db.executions.update_one(
                    {"id": execution_id}, {"$set": {f"node_status.{nid}": NodeStatus.SKIPPED}}
                )

    def mark_downstream_skips():
        """After a failure, mark every node whose predecessors are all terminal-
        and-non-success (failed/skipped) as skipped, to a fixpoint. A node with
        at least one successful predecessor is left alone (its good branch may
        still be runnable)."""
        while True:
            changed = False
            for n in nodes:
                nid = n["id"]
                if nid in ctx.node_status:
                    continue
                preds = predecessors.get(nid, [])
                if not preds:
                    continue
                pred_states = [ctx.node_status.get(p) for p in preds]
                if all(s in (NodeStatus.FAILED, NodeStatus.SKIPPED) for s in pred_states):
                    ctx.set_node_status(nid, NodeStatus.SKIPPED)
                    changed = True
            if not changed:
                break

    # Main loop - run all currently-ready nodes in parallel each iteration
    while True:
        ready = ready_nodes()
        await persist_new_skips()
        if not ready:
            break

        # Check if any of the ready nodes is a human_approval awaiting decision
        approval_node = next(
            (n for n in ready if n["data"]["nodeType"] == "human_approval" and approval_decision is None),
            None,
        )
        if approval_node:
            await set_status(
                ExecutionStatus.PAUSED,
                pending_node_id=approval_node["id"],
                pending_node_label=approval_node["data"]["label"],
            )
            await log("warn", f"Awaiting human approval on '{approval_node['data']['label']}'",
                      node_id=approval_node["id"], node_label=approval_node["data"]["label"])
            await set_node_status(approval_node["id"], NodeStatus.AWAITING_APPROVAL)
            return  # exits; resumed via /approve endpoint

        # Run all ready nodes truly in parallel
        results = await asyncio.gather(*[run_one(n) for n in ready])
        if any(not ok for ok, _ in results):
            # Surface the most recent structured error onto the execution doc.
            last_error = ctx.errors[-1] if ctx.errors else {"message": "A node failed"}
            mark_downstream_skips()      # propagate skip to everything below the failure
            await persist_new_skips()    # flush those skips to the DB
            await set_status(ExecutionStatus.FAILED, finished_at=_now_iso(),
                             duration_ms=int((time.time() - started) * 1000),
                             error=last_error.get("message", "A node failed"))
            return

        # Reset approval_decision so subsequent approval nodes pause again
        approval_decision = None
        await asyncio.sleep(0.05)

    total_ms = int((time.time() - started) * 1000)
    ctx.record_metric("total_duration_ms", total_ms)
    # Surface the End node's held result as the workflow's final result.
    end_result = next(
        (ctx.node_outputs.get(n["id"]) for n in nodes if n["data"]["nodeType"] == "end"
         and ctx.node_status.get(n["id"]) == NodeStatus.SUCCESS),
        None,
    )
    await set_status(ExecutionStatus.SUCCESS, finished_at=_now_iso(), duration_ms=total_ms,
                     pending_node_id=None, pending_node_label=None, result=end_result)
    await log("success", f"Workflow completed in {total_ms}ms")
