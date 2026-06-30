"""NodeProvider - resolves `node.*` namespace.

Supported paths:
    node.<node_id>                -> the full node output
    node.<node_id>.<field>...     -> walked field within the output
    node.<node_id>.config.<key>   -> read original node config (definition-time)
    node.<node_id>.status         -> current node status

NodeOutputsProvider is a legacy-named alias mapped to the same data so the
existing `{{node_outputs.<id>.<field>}}` expressions continue to work.
"""
from __future__ import annotations
from typing import Any
from services.execution.providers.base import ContextProviderBase, MISSING


class NodeProvider(ContextProviderBase):
    namespace = "node"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        if not path:
            return ctx.node_outputs
        node_id, *rest = path
        # Special accessors
        if not rest:
            return ctx.node_outputs.get(node_id, MISSING)
        head = rest[0]
        tail = tuple(rest[1:])
        if head == "status":
            return ctx.node_status.get(node_id, MISSING)
        if head == "config":
            node = ctx.nodes_by_id.get(node_id)
            if not node:
                return MISSING
            cfg = (node.get("data") or {}).get("config", {})
            return self._walk(cfg, tail) if tail else cfg
        if head in ("output", "outputs", "result"):
            out = ctx.node_outputs.get(node_id, MISSING)
            return self._walk(out, tail) if tail else out
        # Default: head is a field of the node's output
        out = ctx.node_outputs.get(node_id, MISSING)
        if out is MISSING:
            return MISSING
        return self._walk(out, (head, *tail))


class NodeOutputsProvider(NodeProvider):
    """Legacy alias: `{{node_outputs.<id>.<field>}}` resolves the same way as
    `{{node.<id>.<field>}}`."""
    namespace = "node_outputs"
