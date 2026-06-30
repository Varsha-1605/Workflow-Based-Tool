"""Execution Planner - the brain between Definitions and Executors.

Pipeline per node:
  resolve_definition -> resolve_inputs -> resolve_variables -> validate
  -> select_executor -> execute -> process_outputs -> update_context

The workflow-level orchestration (dependency / next-node selection) lives in
WorkflowOrchestrator. The Planner is per-node and executor-agnostic.
"""
from __future__ import annotations
import re
from typing import Any
from services.execution.base import get_executor
# Register built-in executors at import time
from services.execution import builtin_executors  # noqa: F401


class ExecutionPlanner:
    def __init__(self, db):
        self.db = db
        self._defs_cache: dict[str, dict] = {}

    async def resolve_definition(self, node_type: str) -> dict | None:
        if node_type in self._defs_cache:
            return self._defs_cache[node_type]
        doc = await self.db.definitions.find_one(
            {"type": "agent", "key": node_type, "enabled": True}, {"_id": 0}
        )
        if doc:
            self._defs_cache[node_type] = doc
        return doc

    def resolve_inputs(self, node: dict, predecessors_outputs: list[Any]) -> Any:
        if not predecessors_outputs:
            return None
        if len(predecessors_outputs) == 1:
            return predecessors_outputs[0]
        return predecessors_outputs

    def resolve_variables(self, config: dict, context: dict) -> dict:
        """Expand {{var.path}} tokens against the context.shared and input."""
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

    def validate(self, definition: dict, config: dict) -> tuple[bool, str | None]:
        rules = (definition.get("validation") or {}).get("required", [])
        for key in rules:
            if not config.get(key):
                return False, f"Missing required config '{key}'"
        return True, None

    def select_executor(self, definition: dict):
        kind = (definition.get("execution") or {}).get("kind", "python_builtin")
        ex = get_executor(kind)
        if not ex:
            raise ValueError(f"No executor registered for kind '{kind}'")
        return ex

    async def run_definition(
        self, node: dict, predecessors_outputs: list[Any], context: dict
    ) -> Any:
        node_type = node["data"]["nodeType"]
        defn = await self.resolve_definition(node_type)
        if not defn:
            # Fallback: synthetic definition pointing at python_builtin by key
            defn = {"type": "agent", "key": node_type,
                    "execution": {"kind": "python_builtin", "handler": node_type}}
        input_data = self.resolve_inputs(node, predecessors_outputs)
        config = self.resolve_variables(node["data"].get("config", {}), context)
        ok, err = self.validate(defn, config)
        if not ok:
            raise ValueError(err)
        executor = self.select_executor(defn)
        result = await executor.execute(defn, config, input_data, context)
        # process_outputs hook (clamp / strip secrets / etc.) - identity for now
        return result
