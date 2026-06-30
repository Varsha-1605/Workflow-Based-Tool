"""ContextProviderBase - the single interface every context provider implements.

Providers translate a (namespace, path) pair into a concrete value drawn from
somewhere (workflow, runtime, secrets store, vector DB, ...).

They should never:
    * parse expressions
    * call other providers directly (route via ContextEngine if needed)
    * mutate ExecutionContext (they are read-only views)
"""
from __future__ import annotations
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from services.execution.context import ExecutionContext


class _Missing:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __bool__(self):
        return False

    def __repr__(self):
        return "<MISSING>"


MISSING = _Missing()


class ProviderLookupError(KeyError):
    """Raised when a provider cannot resolve a lookup."""


class ContextProviderBase:
    """All providers implement this single method."""

    namespace: str = ""

    def supports(self, namespace: str) -> bool:
        return namespace == self.namespace

    async def lookup(self, path: tuple[str, ...], ctx: "ExecutionContext") -> Any:
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Shared helpers (subclasses may reuse)
    # ------------------------------------------------------------------
    @staticmethod
    def _walk(source: Any, path: tuple[str, ...]) -> Any:
        cur: Any = source
        for p in path:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
            elif isinstance(cur, list) and p.isdigit() and int(p) < len(cur):
                cur = cur[int(p)]
            elif hasattr(cur, p):
                cur = getattr(cur, p)
            else:
                return MISSING
        return cur
