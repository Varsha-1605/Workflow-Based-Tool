"""ExecutionContext - the single structured runtime object that flows through
the execution pipeline.

Replaces the legacy `shared_context` dict. Owns all runtime state (workflow,
nodes, outputs, variables, metrics, errors, events) and exposes a typed API
so executors never manipulate raw dictionaries.

Backward compatibility:
    `legacy_context_dict()` returns a dict in the same shape the old planner
    used (`{node_outputs, shared, input}`), so any external code that still
    expects the old context shape keeps working.
"""
from __future__ import annotations
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional, TYPE_CHECKING

if TYPE_CHECKING:
    from services.execution.context_engine import ContextEngine


def _iso_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ExecutionContext:
    """Single runtime object flowing through the execution pipeline.

    Layer:    Workflow -> Planner -> ExpressionResolver -> ExecutionContext
              -> ContextEngine -> Providers -> Executor -> ExecutionContext
    """

    # ---- Identity
    workflow_id: str = ""
    execution_id: str = ""

    # ---- Workflow
    workflow: dict = field(default_factory=dict)
    workflow_inputs: dict = field(default_factory=dict)
    workflow_outputs: dict = field(default_factory=dict)

    # ---- Graph (immutable for one execution)
    nodes_by_id: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)
    predecessors_map: dict = field(default_factory=dict)   # node_id -> [pred_id]
    successors_map: dict = field(default_factory=dict)     # node_id -> [edge]

    # ---- Per-node runtime state
    node_outputs: dict = field(default_factory=dict)       # node_id -> Any
    node_status: dict = field(default_factory=dict)        # node_id -> str

    # ---- User-visible shared state (legacy `shared`)
    variables: dict = field(default_factory=dict)

    # ---- Diagnostics
    metadata: dict = field(default_factory=dict)
    metrics: dict = field(default_factory=dict)
    errors: list = field(default_factory=list)
    events: list = field(default_factory=list)
    shared: dict = field(default_factory=dict)             # temporary storage

    # ---- Current execution frame (set by planner before each executor call)
    current_node: Optional[dict] = None
    current_node_id: Optional[str] = None
    current_input: Any = None
    current_definition: Optional[dict] = None
    current_config: Optional[dict] = None

    # ---- Back-reference to the ContextEngine (set by planner)
    context_engine: Optional["ContextEngine"] = None

    # ---- Wall-clock
    started_at: str = field(default_factory=_iso_now)
    _t0: float = field(default_factory=time.time)

    # ------------------------------------------------------------------
    # Graph helpers
    # ------------------------------------------------------------------
    def get_predecessors(self, node_id: str) -> list[str]:
        return list(self.predecessors_map.get(node_id, []))

    def get_predecessor_outputs(self, node_id: str) -> list[Any]:
        return [self.node_outputs.get(p) for p in self.get_predecessors(node_id)]

    def get_node(self, node_id: str) -> Optional[dict]:
        return self.nodes_by_id.get(node_id)

    # ------------------------------------------------------------------
    # State mutation
    # ------------------------------------------------------------------
    def set_node_output(self, node_id: str, value: Any) -> None:
        self.node_outputs[node_id] = value

    def set_node_status(self, node_id: str, status: str) -> None:
        self.node_status[node_id] = status

    def set_variable(self, key: str, value: Any) -> None:
        self.variables[key] = value

    def get_variable(self, key: str, default: Any = None) -> Any:
        return self.variables.get(key, default)

    def add_error(self, error: Any) -> None:
        self.errors.append(error)

    def add_event(self, kind: str, payload: dict | None = None) -> None:
        self.events.append({
            "kind": kind,
            "timestamp": _iso_now(),
            "payload": payload or {},
        })

    def record_metric(self, key: str, value: Any) -> None:
        self.metrics[key] = value

    # ------------------------------------------------------------------
    # Frame management
    # ------------------------------------------------------------------
    def begin_node(
        self,
        node: dict,
        definition: dict | None,
        config: dict | None,
        input_data: Any,
    ) -> None:
        """Set the current execution frame to `node`."""
        self.current_node = node
        self.current_node_id = node.get("id") if node else None
        self.current_definition = definition
        self.current_config = config
        self.current_input = input_data
        # Invalidate per-frame cache on the context engine, if attached
        if self.context_engine is not None:
            self.context_engine.invalidate_cache()

    def end_node(self) -> None:
        self.current_node = None
        self.current_node_id = None
        self.current_definition = None
        self.current_config = None
        self.current_input = None

    # ------------------------------------------------------------------
    # Snapshot / legacy bridge
    # ------------------------------------------------------------------
    def snapshot(self) -> dict:
        """Lightweight snapshot for diagnostics/logging."""
        return {
            "workflow_id": self.workflow_id,
            "execution_id": self.execution_id,
            "current_node_id": self.current_node_id,
            "node_status": dict(self.node_status),
            "node_outputs_keys": list(self.node_outputs.keys()),
            "variables_keys": list(self.variables.keys()),
            "errors_count": len(self.errors),
            "events_count": len(self.events),
        }

    def legacy_context_dict(self) -> dict:
        """Return a dict in the legacy `shared_context` shape.

        Used as a bridge for any external code or executor still expecting the
        old `{node_outputs, shared, input, ...}` dictionary. Mutations to this
        dict do NOT mutate the ExecutionContext - this is a read-only view.
        """
        return {
            "node_outputs": dict(self.node_outputs),
            "shared": dict(self.variables),
            "input": self.current_input,
            "workflow_id": self.workflow_id,
            "execution_id": self.execution_id,
        }
