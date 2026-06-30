"""Pluggable Executor interface + Registry.

Executors implement a single common interface; the runtime only ever talks to
that interface. New executors register themselves via @register_executor and
become available to the planner without any runtime code changes.
"""
from __future__ import annotations
from typing import Any, Callable


class ExecutorBase:
    """Common interface every executor implements."""
    kind: str = "base"

    async def execute(
        self,
        definition: dict,
        config: dict,
        input_data: Any,
        context: dict,
    ) -> Any:
        raise NotImplementedError


EXECUTORS: dict[str, ExecutorBase] = {}


def register_executor(kind: str) -> Callable[[type], type]:
    def wrapper(cls: type) -> type:
        inst = cls()
        inst.kind = kind
        EXECUTORS[kind] = inst
        return cls
    return wrapper


def get_executor(kind: str) -> ExecutorBase | None:
    return EXECUTORS.get(kind)
