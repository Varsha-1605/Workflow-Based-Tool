"""Mocked agent implementations + 1 real LLM-powered AI Agent."""
import os
import asyncio
import random
from typing import Any
from emergentintegrations.llm.chat import LlmChat, UserMessage

EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY", "")


async def _sleep_jittered(base_ms: int = 250):
    await asyncio.sleep((base_ms + random.randint(0, 200)) / 1000)


async def run_trigger(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(150)
    payload = config.get("payload") or {}
    if isinstance(payload, str):
        import json
        try:
            payload = json.loads(payload)
        except Exception:
            payload = {"raw": payload}
    return {"trigger_type": config.get("trigger_type", "manual"), "payload": payload}


async def run_email_agent(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(400)
    return {
        "mailbox": config.get("mailbox", "support@company.com"),
        "from": "john.doe@gmail.com",
        "subject": "Internet is down",
        "body": "Hi, my internet has been down since yesterday. Please help.",
        "classification": {"intent": "support", "priority": "high"},
    }


async def run_crm_agent(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(400)
    return {
        "crm_provider": config.get("crm_provider", "salesforce"),
        "customer": "John Doe",
        "email": "john.doe@gmail.com",
        "plan": "Premium",
        "previous_tickets": random.randint(0, 8),
        "status": "Active",
    }


async def run_knowledge_agent(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(450)
    return {
        "index": config.get("index", "support-sop"),
        "matches": [
            {"title": "Router reboot procedure", "score": 0.92},
            {"title": "Modem reset SOP", "score": 0.81},
        ],
        "solution": "Restart router and reset modem. If issue persists, escalate to ISP.",
    }


async def run_slack_agent(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(300)
    return {
        "channel": config.get("channel", "#support"),
        "delivered": True,
        "ts": "1707740000.000200",
    }


async def run_ai_agent(config: dict, input_data: Any) -> dict:
    """Real LLM call via Emergent Universal Key."""
    provider = config.get("provider", "openai")
    model = config.get("model", "gpt-5.4")
    system_prompt = config.get("system_prompt") or "You are a helpful assistant."
    user_prompt = config.get("prompt") or "Say hello."

    # Inject previous step context
    context_str = ""
    if input_data:
        import json
        try:
            context_str = json.dumps(input_data, indent=2)[:2000]
        except Exception:
            context_str = str(input_data)[:2000]
    full_prompt = f"Context from previous steps:\n{context_str}\n\nTask:\n{user_prompt}"

    if not EMERGENT_KEY:
        return {"provider": provider, "model": model, "output": "[no EMERGENT_LLM_KEY configured]"}

    import uuid as _uuid
    chat = LlmChat(
        api_key=EMERGENT_KEY,
        session_id=f"workflow-{_uuid.uuid4().hex[:8]}",
        system_message=system_prompt,
    ).with_model(provider, model)

    try:
        resp = await chat.send_message(UserMessage(text=full_prompt))
        text = resp if isinstance(resp, str) else getattr(resp, "content", str(resp))
    except Exception as e:
        return {"provider": provider, "model": model, "error": str(e)}

    return {"provider": provider, "model": model, "output": text}


async def run_condition(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(120)
    expr = config.get("expression", "true")
    # Very simple heuristic: check for "priority" keyword
    result = True
    try:
        text = str(input_data).lower()
        if "high" in expr.lower():
            result = "high" in text
        elif "low" in expr.lower():
            result = "low" in text
    except Exception:
        result = True
    return {"expression": expr, "result": result, "branch": "true" if result else "false"}


async def run_loop(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(150)
    return {"iterations": int(config.get("iterations", 3)), "completed": True}


async def run_merge(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(100)
    return {"merged": True, "inputs": input_data if isinstance(input_data, list) else [input_data]}


async def run_human_approval(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(800)
    return {"approver": config.get("approver", "manager@company.com"), "approved": True, "auto": True}


async def run_end(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(80)
    return {"status": "completed"}


# Index handlers by both their function name AND node_type for definition-driven dispatch
REGISTRY = {
    "trigger": run_trigger, "run_trigger": run_trigger,
    "email_agent": run_email_agent, "run_email_agent": run_email_agent,
    "crm_agent": run_crm_agent, "run_crm_agent": run_crm_agent,
    "knowledge_agent": run_knowledge_agent, "run_knowledge_agent": run_knowledge_agent,
    "slack_agent": run_slack_agent, "run_slack_agent": run_slack_agent,
    "ai_agent": run_ai_agent, "run_ai_agent": run_ai_agent,
    "condition": run_condition, "run_condition": run_condition,
    "loop": run_loop, "run_loop": run_loop,
    "merge": run_merge, "run_merge": run_merge,
    "human_approval": run_human_approval, "run_human_approval": run_human_approval,
    "end": run_end, "run_end": run_end,
}


async def run_agent(node_type: str, config: dict, input_data: Any) -> dict:
    """Resolve execution via the Definition Registry (metadata-driven dispatch).

    Falls back to the in-memory REGISTRY for system handlers. Future execution
    kinds (rest_call, mcp_tool, llm_template) can be added without changing the
    workflow executor.
    """
    # Try definition-driven resolution first
    try:
        from database import get_db
        db = get_db()
        defn = await db.definitions.find_one(
            {"type": "agent", "key": node_type}, {"_id": 0}
        )
    except Exception:
        defn = None

    if defn and defn.get("enabled", True):
        ex = defn.get("execution") or {}
        kind = ex.get("kind", "python_builtin")
        if kind == "python_builtin":
            handler_name = ex.get("handler")
            fn = REGISTRY.get(handler_name) or REGISTRY.get(node_type)
            if fn:
                return await fn(config or {}, input_data)
        # Future kinds: rest_call, mcp_tool, llm_template (PR 2)

    fn = REGISTRY.get(node_type)
    if not fn:
        raise ValueError(f"Unknown node type: {node_type}")
    return await fn(config or {}, input_data)
