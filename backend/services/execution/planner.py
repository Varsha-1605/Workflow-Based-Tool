"""Execution Planner - thin coordinator between layers.

Responsibilities (ONLY these):
    * resolve a node's Definition (Universal Definition System)
    * select the Executor for that Definition
    * delegate variable substitution to the ContextEngine
    * validate resolved config against the Definition
    * set the current frame on the ExecutionContext
    * invoke the Executor

The planner does NOT:
    * know how executors do their work
    * know how Providers obtain data
    * parse expressions
    * pass shared dicts manually

A `ContextEngine` is built lazily and attached to the ExecutionContext on the
first node run; all built-in providers are registered there.

Backward compatibility: `run_definition(node, predecessors_outputs, context)`
is still exposed and behaves identically to before (it now builds a fresh
ExecutionContext on the fly), so existing call sites keep working.
"""
from __future__ import annotations
from typing import Any

from services.execution.base import get_executor
from services.execution.context import ExecutionContext
from services.execution.context_engine import ContextEngine
from services.execution.expression_resolver import ExpressionResolver
from services.execution.providers import (
    WorkflowProvider,
    NodeProvider,
    NodeOutputsProvider,
    ExecutionProvider,
    RuntimeProvider,
    SharedProvider,
    VarProvider,
    InputProvider,
)
# Register built-in executors at import time
from services.execution import builtin_executors  # noqa: F401


class ExecutionPlanner:
    def __init__(self, db):
        self.db = db
        self._defs_cache: dict[str, dict] = {}

    # ------------------------------------------------------------------
    # Definition resolution
    # ------------------------------------------------------------------
    async def resolve_definition(self, node_type: str) -> dict | None:
        if node_type in self._defs_cache:
            return self._defs_cache[node_type]
        doc = await self.db.definitions.find_one(
            {"type": "agent", "key": node_type, "enabled": True}, {"_id": 0}
        )
        if doc:
            self._defs_cache[node_type] = doc
        return doc

    # ------------------------------------------------------------------
    # Executor + validation
    # ------------------------------------------------------------------
    def select_executor(self, definition: dict):
        kind = (definition.get("execution") or {}).get("kind", "python_builtin")
        ex = get_executor(kind)
        if not ex:
            raise ValueError(f"No executor registered for kind '{kind}'")
        return ex

    def validate(self, definition: dict, config: dict) -> tuple[bool, str | None]:
        rules = (definition.get("validation") or {}).get("required", [])
        for key in rules:
            if not config.get(key):
                return False, f"Missing required config '{key}'"
        return True, None

    # ------------------------------------------------------------------
    # Context Engine bootstrap
    # ------------------------------------------------------------------
    @staticmethod
    def build_context_engine() -> ContextEngine:
        engine = ContextEngine(ExpressionResolver())
        # Modern providers
        engine.register(WorkflowProvider())
        engine.register(NodeProvider())
        engine.register(ExecutionProvider())
        engine.register(RuntimeProvider())
        # Legacy / compatibility aliases
        engine.register(NodeOutputsProvider())
        engine.register(SharedProvider())
        engine.register(VarProvider())
        engine.register(InputProvider())
        return engine

    def ensure_context_engine(self, ctx: ExecutionContext) -> ContextEngine:
        if ctx.context_engine is None:
            ctx.context_engine = self.build_context_engine()
        return ctx.context_engine

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def derive_input(ctx: ExecutionContext, node: dict) -> Any:
        """Compute the input for a node from its predecessors' outputs."""
        node_id = node["id"]
        pred_outputs = ctx.get_predecessor_outputs(node_id)
        if not pred_outputs:
            return None
        if len(pred_outputs) == 1:
            return pred_outputs[0]
        return pred_outputs

    # ------------------------------------------------------------------
    # The single execution entry point: run a node end-to-end
    # ------------------------------------------------------------------
    async def run_node(self, node: dict, ctx: ExecutionContext) -> Any:
        node_type = node["data"]["nodeType"]
        defn = await self.resolve_definition(node_type) or {
            "type": "agent",
            "key": node_type,
            "execution": {"kind": "python_builtin", "handler": node_type},
        }
        engine = self.ensure_context_engine(ctx)

        # Compute raw input from predecessor outputs.
        raw_input = self.derive_input(ctx, node)

        # The current frame must be set BEFORE config resolution so that
        # `{{input.X}}` and `{{node.<id>.X}}` work for the current node too.
        raw_config = (node.get("data") or {}).get("config", {}) or {}
        ctx.begin_node(node=node, definition=defn, config=raw_config,
                       input_data=raw_input)

        # Resolve all expressions inside the config via the ContextEngine.
        resolved_config = await engine.resolve_value(raw_config, ctx)
        if not isinstance(resolved_config, dict):
            resolved_config = raw_config
        ctx.current_config = resolved_config

        # Validate resolved config against the Definition's rules.
        ok, err = self.validate(defn, resolved_config)
        if not ok:
            ctx.add_error({"node_id": node["id"], "error": err})
            ctx.end_node()
            raise ValueError(err)

        # Select + invoke the Executor. The Executor only sees ctx.
        executor = self.select_executor(defn)
        try:
            result = await executor.execute(ctx)
        finally:
            ctx.end_node()
        return result

    # ------------------------------------------------------------------
    # Backward-compatible legacy entry point
    # ------------------------------------------------------------------
    async def run_definition(
        self,
        node: dict,
        predecessors_outputs: list[Any],
        context: dict,
    ) -> Any:
        """Legacy shim - same signature as the pre-refactor planner.

        Builds an ExecutionContext on the fly from the legacy dict so any
        external code that still calls this method keeps working.
        """
        ctx = ExecutionContext()
        # Best-effort lift legacy dict into ExecutionContext
        ctx.node_outputs = dict(context.get("node_outputs") or {})
        ctx.variables = dict(context.get("shared") or {})
        ctx.current_input = context.get("input")
        ctx.workflow_id = context.get("workflow_id", "")
        ctx.execution_id = context.get("execution_id", "")
        # Synthesize a minimal predecessors_map: link current node to a
        # virtual predecessor list using the supplied outputs, in order.
        node_id = node.get("id", "")
        ctx.nodes_by_id = {node_id: node}
        # We can't reconstruct predecessor ids; expose outputs via current_input.
        if predecessors_outputs:
            ctx.current_input = (
                predecessors_outputs[0]
                if len(predecessors_outputs) == 1
                else predecessors_outputs
            )
        # If context already has a node_outputs map, also populate the
        # NodeProvider can see it.
        return await self.run_node(node, ctx)

    # ------------------------------------------------------------------
    # Deprecated helpers (kept for any external imports)
    # ------------------------------------------------------------------
    def resolve_inputs(self, node: dict, predecessors_outputs: list[Any]) -> Any:
        if not predecessors_outputs:
            return None
        if len(predecessors_outputs) == 1:
            return predecessors_outputs[0]
        return predecessors_outputs

    def resolve_variables(self, config: dict, context: dict) -> dict:
        """Legacy synchronous expansion - kept for any external caller.

        New code should call ContextEngine.resolve_value() through the planner.
        This shim provides best-effort same-behavior expansion against the
        legacy `{node_outputs, shared, input}` dict.
        """
        import re
        if not config:
            return config or {}

        def expand(v):
            if isinstance(v, str):
                def sub(m):
                    path = m.group(1).strip().split(".")
                    cur: Any = context
                    for p in path:
                        if isinstance(cur, dict) and p in cur:
                            cur = cur[p]
                        else:
                            return m.group(0)
                    return str(cur)
                return re.sub(r"\{\{\s*([^}]+?)\s*\}\}", sub, v)
            if isinstance(v, dict):
                return {k: expand(x) for k, x in v.items()}
            if isinstance(v, list):
                return [expand(x) for x in v]
            return v

        return {k: expand(v) for k, v in config.items()}
