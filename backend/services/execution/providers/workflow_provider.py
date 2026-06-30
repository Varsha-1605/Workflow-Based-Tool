"""WorkflowProvider - resolves `workflow.*` namespace.

Supported paths:
    workflow.id              -> workflow_id
    workflow.name            -> workflow.name
    workflow.description     -> workflow.description
    workflow.inputs.<key>    -> workflow_inputs[<key>]
    workflow.outputs.<key>   -> workflow_outputs[<key>]
    workflow.nodes           -> list of nodes
    workflow.edges           -> list of edges
"""
from __future__ import annotations
from typing import Any
from services.execution.providers.base import ContextProviderBase, MISSING


class WorkflowProvider(ContextProviderBase):
    namespace = "workflow"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        if not path:
            return {
                "id": ctx.workflow_id,
                "name": ctx.workflow.get("name"),
                "description": ctx.workflow.get("description"),
            }
        head = path[0]
        rest = path[1:]
        if head == "id":
            return ctx.workflow_id
        if head == "name":
            return ctx.workflow.get("name", MISSING)
        if head == "description":
            return ctx.workflow.get("description", MISSING)
        if head == "nodes":
            return ctx.workflow.get("nodes", [])
        if head == "edges":
            return ctx.workflow.get("edges", [])
        if head == "inputs":
            return self._walk(ctx.workflow_inputs, rest) if rest else ctx.workflow_inputs
        if head == "outputs":
            return self._walk(ctx.workflow_outputs, rest) if rest else ctx.workflow_outputs
        # Fallback: try walking the workflow document itself
        return self._walk(ctx.workflow, path)
