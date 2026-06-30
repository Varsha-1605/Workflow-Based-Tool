"""Execution runtime - layered architecture (Agent Canvas 18).

Layers (top -> bottom):
    Workflow
      |
      v
    Execution Planner          (planner.py)
      |
      v
    Expression Resolver        (expression_resolver.py)
      |
      v
    Execution Context          (context.py)
      |
      v
    Context Engine             (context_engine.py)
      |
      v
    Context Providers          (providers/*.py)
      |
      v
    Executor Resolver          (base.py - get_executor)
      |
      v
    Executor                   (builtin_executors.py)
      |
      v
    Execution Context          (mutated in-place)
      |
      v
    Scheduler (future)         (workflow orchestrator picks the next node)

Each layer has a single responsibility and communicates only through the
typed interfaces above. Every layer is independently replaceable.
"""
from services.execution.context import ExecutionContext
from services.execution.expression_resolver import (
    ExpressionResolver,
    LookupRequest,
)
from services.execution.context_engine import ContextEngine
from services.execution.base import (
    ExecutorBase,
    register_executor,
    get_executor,
    list_executors,
)
from services.execution.planner import ExecutionPlanner
from services.execution.providers import (
    ContextProviderBase,
    MISSING,
    WorkflowProvider,
    NodeProvider,
    NodeOutputsProvider,
    ExecutionProvider,
    RuntimeProvider,
    SharedProvider,
    VarProvider,
    InputProvider,
)

__all__ = [
    "ExecutionContext",
    "ExpressionResolver",
    "LookupRequest",
    "ContextEngine",
    "ExecutorBase",
    "register_executor",
    "get_executor",
    "list_executors",
    "ExecutionPlanner",
    "ContextProviderBase",
    "MISSING",
    "WorkflowProvider",
    "NodeProvider",
    "NodeOutputsProvider",
    "ExecutionProvider",
    "RuntimeProvider",
    "SharedProvider",
    "VarProvider",
    "InputProvider",
]
