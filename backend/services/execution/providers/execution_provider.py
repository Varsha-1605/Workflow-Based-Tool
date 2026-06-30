"""ExecutionProvider - resolves `execution.*` namespace.

Supported paths:
    execution.id              -> execution_id
    execution.workflow_id     -> workflow_id
    execution.started_at      -> started_at iso
    execution.metadata.<key>  -> metadata[<key>]
    execution.metrics.<key>   -> metrics[<key>]
    execution.errors          -> list of errors
    execution.events          -> list of events
"""
from __future__ import annotations
from typing import Any
from services.execution.providers.base import ContextProviderBase, MISSING


class ExecutionProvider(ContextProviderBase):
    namespace = "execution"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        if not path:
            return {
                "id": ctx.execution_id,
                "workflow_id": ctx.workflow_id,
                "started_at": ctx.started_at,
            }
        head = path[0]
        rest = path[1:]
        if head == "id":
            return ctx.execution_id
        if head == "workflow_id":
            return ctx.workflow_id
        if head == "started_at":
            return ctx.started_at
        if head == "metadata":
            return self._walk(ctx.metadata, rest) if rest else ctx.metadata
        if head == "metrics":
            return self._walk(ctx.metrics, rest) if rest else ctx.metrics
        if head == "errors":
            return ctx.errors
        if head == "events":
            return ctx.events
        return MISSING
