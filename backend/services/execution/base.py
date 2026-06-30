"""Pluggable Executor interface + Registry.

The new contract (Agent Canvas 18):
    Executors receive ONLY an ExecutionContext.
    Everything else (definition, config, input_data) is exposed via the
    `current_*` frame on the context. Executors must not know about workflow
    structure, predecessor nodes, variable storage, or context sources.

Legacy contract is still supported via an automatic adapter, so any
third-party executors that implemented the 4-argument signature continue to
work without modification.
"""
from __future__ import annotations
import inspect
from typing import Any, Callable

from services.execution.context import ExecutionContext


class ExecutorBase:
    """Common interface every executor implements.

    The single primary method is `execute(ctx)`. For backwards compatibility
    we still ship `_legacy_execute(definition, config, input_data, context)`
    which the runtime will call automatically when an older executor only
    overrides that method.
    """
    kind: str = "base"

    async def execute(self, ctx: ExecutionContext) -> Any:
        # Default: bridge to a legacy 4-arg signature if the subclass
        # implements one.
        if hasattr(self, "_legacy_execute"):
            return await self._legacy_execute(
                ctx.current_definition or {},
                ctx.current_config or {},
                ctx.current_input,
                ctx.legacy_context_dict(),
            )
        raise NotImplementedError


EXECUTORS: dict[str, ExecutorBase] = {}


def register_executor(kind: str) -> Callable[[type], type]:
    def wrapper(cls: type) -> type:
        inst = cls()
        inst.kind = kind
        # If the subclass only overrides the legacy 4-arg `execute`, auto-bind
        # it as `_legacy_execute` and let ExecutorBase.execute(ctx) bridge.
        sig = inspect.signature(cls.execute)
        # `self` + 4 params is the legacy contract; `self` + 1 param is the new one.
        if len(sig.parameters) == 5 and "ctx" not in sig.parameters:
            inst._legacy_execute = cls.execute.__get__(inst, cls)
            # Reset execute to the base bridge so the runtime always calls execute(ctx)
            inst.execute = ExecutorBase.execute.__get__(inst, ExecutorBase)
        EXECUTORS[kind] = inst
        return cls
    return wrapper


def get_executor(kind: str) -> ExecutorBase | None:
    return EXECUTORS.get(kind)


def list_executors() -> list[str]:
    return sorted(EXECUTORS.keys())
