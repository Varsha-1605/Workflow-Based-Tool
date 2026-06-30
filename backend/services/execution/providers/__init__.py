"""Built-in Context Providers.

Providers are pluggable - new providers (Secret, Environment, Memory,
Knowledge, VectorStore, ConnectedApp, User, PreviousExecution, ...) can be
added by subclassing ContextProviderBase and registering with ContextEngine.
The engine never needs to be modified.
"""
from services.execution.providers.base import (
    ContextProviderBase,
    MISSING,
    ProviderLookupError,
)
from services.execution.providers.workflow_provider import WorkflowProvider
from services.execution.providers.node_provider import (
    NodeProvider,
    NodeOutputsProvider,
)
from services.execution.providers.execution_provider import ExecutionProvider
from services.execution.providers.runtime_provider import RuntimeProvider
from services.execution.providers.legacy_providers import (
    SharedProvider,
    VarProvider,
    InputProvider,
)

__all__ = [
    "ContextProviderBase",
    "MISSING",
    "ProviderLookupError",
    "WorkflowProvider",
    "NodeProvider",
    "NodeOutputsProvider",
    "ExecutionProvider",
    "RuntimeProvider",
    "SharedProvider",
    "VarProvider",
    "InputProvider",
]
