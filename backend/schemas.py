"""Pydantic schemas for workflows, nodes, edges, executions."""
from pydantic import BaseModel, Field, model_validator
from typing import Any, Optional
from datetime import datetime, timezone
import re
import uuid


def _now_iso():
    return datetime.now(timezone.utc).isoformat()


# Node types renamed over time; old payloads heal on load.
NODE_TYPE_ALIASES = {"trigger": "start"}


class NodeData(BaseModel):
    label: str = ""
    # Optional so the portable export format (which derives the type from the
    # node id) validates; WorkflowNode fills it in below.
    nodeType: Optional[str] = None
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowNode(BaseModel):
    id: str
    # Canvas-only fields. Defaulted so the portable format — which carries no
    # layout — can be POSTed directly, not just imported through the editor.
    type: str = "agentic"  # React Flow node component type
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0})
    data: NodeData

    @model_validator(mode="after")
    def _fill_node_type(self):
        """Derive `data.nodeType` from the id when absent, and apply renames.

        Ids in the portable format are the node type, suffixed only when the
        type repeats (`ai_agent`, `ai_agent_2`).
        """
        raw = self.data.nodeType or re.sub(r"_\d+$", "", self.id)
        self.data.nodeType = NODE_TYPE_ALIASES.get(raw, raw)
        if not self.data.label:
            self.data.label = self.data.nodeType
        return self


class WorkflowEdge(BaseModel):
    id: str
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None
    animated: Optional[bool] = False
    type: Optional[str] = "smoothstep"


class WorkflowBase(BaseModel):
    name: str
    description: str = ""
    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)
    viewport: dict[str, float] = Field(default_factory=lambda: {"x": 0, "y": 0, "zoom": 1})


class WorkflowCreate(WorkflowBase):
    pass


class WorkflowUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    nodes: Optional[list[WorkflowNode]] = None
    edges: Optional[list[WorkflowEdge]] = None
    viewport: Optional[dict[str, float]] = None


class Workflow(WorkflowBase):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    created_at: str = Field(default_factory=_now_iso)
    updated_at: str = Field(default_factory=_now_iso)


class ExecutionLog(BaseModel):
    timestamp: str = Field(default_factory=_now_iso)
    node_id: Optional[str] = None
    node_label: Optional[str] = None
    level: str = "info"  # info | success | error | warn
    message: str
    duration_ms: Optional[int] = None


class Execution(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    workflow_id: str
    workflow_name: str = ""
    status: str = "pending"  # pending | running | success | failed
    started_at: str = Field(default_factory=_now_iso)
    finished_at: Optional[str] = None
    duration_ms: Optional[int] = None
    logs: list[ExecutionLog] = Field(default_factory=list)
    node_outputs: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class ValidationIssue(BaseModel):
    node_id: Optional[str] = None
    severity: str = "error"  # error | warning
    message: str


class ValidationResult(BaseModel):
    valid: bool
    issues: list[ValidationIssue] = Field(default_factory=list)
