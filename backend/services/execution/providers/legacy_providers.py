"""Legacy / compatibility providers.

These map the pre-refactor expression namespaces (`shared`, `var`, `input`)
to their new home in ExecutionContext so existing seed workflows keep working
without any modification.
"""
from __future__ import annotations
from typing import Any
from services.execution.providers.base import ContextProviderBase, MISSING


class SharedProvider(ContextProviderBase):
    """`{{shared.X}}` -> ctx.variables[X]"""
    namespace = "shared"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        return self._walk(ctx.variables, path) if path else ctx.variables


class VarProvider(SharedProvider):
    """`{{var.X}}` -> same as `{{shared.X}}`"""
    namespace = "var"


class InputProvider(ContextProviderBase):
    """`{{input.X}}` -> walks the current node's input.

    For backward compatibility with the legacy planner, when `input` is a dict
    a path lookup walks it; for non-dict inputs, `{{input}}` returns the value
    directly and any subpath returns MISSING (matching legacy behavior).
    """
    namespace = "input"

    async def lookup(self, path: tuple[str, ...], ctx) -> Any:
        cur = ctx.current_input
        if not path:
            return cur
        return self._walk(cur, path)
