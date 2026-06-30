"""Built-in executors. Each is a plugin; the runtime only sees the interface."""
from typing import Any
from services.execution.base import ExecutorBase, register_executor
from services.agents_runtime import REGISTRY as PY_HANDLERS


@register_executor("python_builtin")
class PythonBuiltinExecutor(ExecutorBase):
    """Resolves execution.handler -> a Python coroutine in the legacy registry."""
    async def execute(self, definition, config, input_data, context):
        ex = definition.get("execution", {}) or {}
        handler_name = ex.get("handler") or definition.get("key")
        fn = PY_HANDLERS.get(handler_name) or PY_HANDLERS.get(definition.get("key"))
        if not fn:
            raise ValueError(f"No python handler '{handler_name}' for {definition.get('key')}")
        return await fn(config or {}, input_data)


# Stub executors so the runtime can talk to them today; PR 2 wires real backends.
@register_executor("rest_call")
class RestExecutor(ExecutorBase):
    async def execute(self, definition, config, input_data, context):
        return {"executor": "rest_call", "stub": True, "note": "implement in PR 2",
                "config_seen": list((config or {}).keys())}


@register_executor("mcp_tool")
class McpExecutor(ExecutorBase):
    async def execute(self, definition, config, input_data, context):
        return {"executor": "mcp_tool", "stub": True}


@register_executor("llm_template")
class LlmTemplateExecutor(ExecutorBase):
    async def execute(self, definition, config, input_data, context):
        # Delegate to the existing ai_agent handler so users can already build
        # LLM-template-style agents through the Definition Registry today.
        fn = PY_HANDLERS.get("run_ai_agent")
        merged = {**(definition.get("execution", {}).get("template") or {}), **(config or {})}
        return await fn(merged, input_data)
