"""Built-in executors. Each is a plugin; the runtime only sees the interface.

After the Agent Canvas 18 refactor, every executor receives an
ExecutionContext and reads its working set via:
    ctx.current_definition
    ctx.current_config
    ctx.current_input
    ctx.legacy_context_dict()   # for legacy python handlers below the line

Executors never inspect workflow structure or storage.
"""
from typing import Any
from services.execution.base import ExecutorBase, register_executor
from services.execution.context import ExecutionContext
from services.agents_runtime import REGISTRY as PY_HANDLERS


@register_executor("python_builtin")
class PythonBuiltinExecutor(ExecutorBase):
    """Resolves execution.handler -> a Python coroutine in the legacy registry."""

    async def execute(self, ctx: ExecutionContext) -> Any:
        definition = ctx.current_definition or {}
        config = ctx.current_config or {}
        input_data = ctx.current_input
        ex = definition.get("execution", {}) or {}
        handler_name = ex.get("handler") or definition.get("key")
        fn = PY_HANDLERS.get(handler_name) or PY_HANDLERS.get(definition.get("key"))
        if not fn:
            raise ValueError(
                f"No python handler '{handler_name}' for {definition.get('key')}"
            )
        return await fn(config, input_data)


@register_executor("rest_call")
class RestExecutor(ExecutorBase):
    async def execute(self, ctx: ExecutionContext) -> Any:
        cfg = ctx.current_config or {}
        return {
            "executor": "rest_call",
            "stub": True,
            "note": "implement in PR 2",
            "config_seen": list(cfg.keys()),
        }


@register_executor("mcp_tool")
class McpExecutor(ExecutorBase):
    async def execute(self, ctx: ExecutionContext) -> Any:
        return {"executor": "mcp_tool", "stub": True}


@register_executor("llm_template")
class LlmTemplateExecutor(ExecutorBase):
    async def execute(self, ctx: ExecutionContext) -> Any:
        definition = ctx.current_definition or {}
        config = ctx.current_config or {}
        input_data = ctx.current_input
        fn = PY_HANDLERS.get("run_ai_agent")
        if not fn:
            raise ValueError("AI agent handler not available for llm_template executor")
        merged = {**(definition.get("execution", {}).get("template") or {}), **config}
        return await fn(merged, input_data)


# ---------------------------------------------------------------------------
# Variables (Phase 7). These need the ExecutionContext to read/write ctx.variables,
# which python_builtin handlers can't reach — hence dedicated executor kinds.
# Config is already expression-resolved by the planner before execute() runs.
# ---------------------------------------------------------------------------
@register_executor("set_variable")
class SetVariableExecutor(ExecutorBase):
    """Store a value under a name so later nodes can read it via {{var.<name>}}."""

    async def execute(self, ctx: ExecutionContext) -> Any:
        cfg = ctx.current_config or {}
        name = cfg.get("name") or cfg.get("key")
        if not name:
            raise ValueError("Set Variable requires a variable name")
        # If no explicit value is given, fall back to this node's input.
        value = cfg.get("value") if cfg.get("value") not in (None, "") else ctx.current_input
        ctx.set_variable(name, value)
        return {"name": name, "value": value}


@register_executor("get_variable")
class GetVariableExecutor(ExecutorBase):
    """Read a previously-set variable and pass it downstream as this node's output."""

    async def execute(self, ctx: ExecutionContext) -> Any:
        cfg = ctx.current_config or {}
        name = cfg.get("name") or cfg.get("key")
        if not name:
            raise ValueError("Get Variable requires a variable name")
        return {"name": name, "value": ctx.get_variable(name)}


@register_executor("template")
class TemplateExecutor(ExecutorBase):
    """Render a text template. `{{...}}` tokens (incl. {{var.x}}) are already
    substituted by the planner, so this returns the resolved string."""

    async def execute(self, ctx: ExecutionContext) -> Any:
        cfg = ctx.current_config or {}
        return {"rendered": cfg.get("template", "")}
