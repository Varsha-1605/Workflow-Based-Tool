"""Mocked agent implementations + the AI Agent node.

The AI Agent currently returns a deterministic placeholder; the real model call
(AWS Bedrock Converse) lands in Phase 3. All configuration comes from
`core.settings.settings` — this module never reads `os.environ` directly.
"""
import asyncio
import random
from typing import Any


async def _sleep_jittered(base_ms: int = 250):
    await asyncio.sleep((base_ms + random.randint(0, 200)) / 1000)


async def run_start(config: dict, input_data: Any) -> dict:
    await _sleep_jittered(150)
    trigger_type = config.get("trigger_type", "manual")
    # Manual Start is just a marker — no initial input, ignore any stale payload.
    payload = {} if trigger_type == "manual" else (config.get("payload") or {})
    if isinstance(payload, str):
        import json
        try:
            payload = json.loads(payload)
        except Exception:
            payload = {"raw": payload}
    return {"trigger_type": trigger_type, "payload": payload}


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
    """AI Agent node — calls a real model through AWS Bedrock's Converse API.

    Claude and Amazon Nova both run through the same Converse call, so the model
    is chosen purely by its Bedrock model ID (from the node config, falling back
    to the active provider's default in `settings`). Return shape is
    `{provider, model, output}` (or `{provider, model, error}` on failure).
    """
    from core.settings import settings

    provider = config.get("provider") or settings.LLM_PROVIDER
    model = config.get("model") or settings.active_models.get("chat") or settings.BEDROCK_NOVA_MODEL_ID
    system_prompt = config.get("system_prompt") or "You are a helpful assistant."
    user_prompt = config.get("prompt") or "Say hello."
    temperature = float(config.get("temperature", 0.7))
    max_tokens = int(config.get("max_tokens", 2048))

    # Inject upstream node output as context for the prompt.
    context_str = ""
    if input_data:
        import json
        try:
            context_str = json.dumps(input_data, indent=2)[:2000]
        except Exception:
            context_str = str(input_data)[:2000]
    full_prompt = (
        f"Context from previous steps:\n{context_str}\n\nTask:\n{user_prompt}"
        if context_str else user_prompt
    )

    try:
        # boto3 is blocking; run it off the event loop.
        text = await asyncio.to_thread(
            _bedrock_converse, model, system_prompt, full_prompt, temperature, max_tokens
        )
    except Exception as e:
        return {"provider": provider, "model": model, "error": str(e)}

    return {"provider": provider, "model": model, "output": text}


# ---------------------------------------------------------------------------
# Composable AI nodes (Phase 8): Prompt Template → Chat Model → Output Parser.
# These are python_builtin handlers — they receive the already-resolved config
# (so {{var.x}} is substituted) plus the upstream node's output as input.
# ---------------------------------------------------------------------------
async def run_prompt_template(config: dict, input_data: Any) -> dict:
    """Compose a system + user prompt from templates (variables already filled)."""
    await _sleep_jittered(80)
    return {
        "system": config.get("system_prompt") or "",
        "user": config.get("user_prompt") or "",
    }


async def run_chat_model(config: dict, input_data: Any) -> dict:
    """Call the LLM (AWS Bedrock) with a prompt, usually from a Prompt Template.

    The prompt is taken from the upstream input (`{system, user}`), falling back
    to config or a stringified input. Returns `{model, output}` / `{model, error}`.
    """
    from core.settings import settings

    model = config.get("model") or settings.active_models.get("chat") or settings.BEDROCK_NOVA_MODEL_ID
    temperature = float(config.get("temperature", 0.7))
    max_tokens = int(config.get("max_tokens", 2048))

    system_prompt = config.get("system_prompt") or ""
    user_text = ""
    if isinstance(input_data, dict):
        system_prompt = input_data.get("system") or system_prompt
        user_text = (
            input_data.get("user") or input_data.get("prompt")
            or input_data.get("rendered") or input_data.get("output") or ""
        )
    elif isinstance(input_data, str):
        user_text = input_data
    if not user_text:
        user_text = config.get("user_prompt") or config.get("prompt") or "Say hello."

    try:
        text = await asyncio.to_thread(
            _bedrock_converse, model, system_prompt, user_text, temperature, max_tokens
        )
    except Exception as e:
        return {"model": model, "error": str(e)}
    return {"model": model, "output": text}


async def run_output_parser(config: dict, input_data: Any) -> dict:
    """Parse an upstream model output. `text` returns the raw string; `json`
    parses it into a structured value (or reports an error)."""
    await _sleep_jittered(60)
    fmt = config.get("format", "text")

    text: Any = ""
    if isinstance(input_data, dict):
        text = (
            input_data.get("output") or input_data.get("text")
            or input_data.get("rendered") or input_data.get("value") or ""
        )
    elif isinstance(input_data, str):
        text = input_data

    if fmt == "json":
        import json
        try:
            parsed = json.loads(text) if isinstance(text, str) else text
            return {"format": "json", "parsed": parsed}
        except Exception as e:
            return {"format": "json", "error": f"Invalid JSON: {e}", "text": text}
    return {"format": "text", "text": text if isinstance(text, str) else str(text)}


def _bedrock_converse(
    model_id: str, system_prompt: str, user_text: str, temperature: float, max_tokens: int
) -> str:
    """Blocking AWS Bedrock Converse call. Run via `asyncio.to_thread`.

    Uses the unified Converse API, which is identical for Claude and Nova — only
    the `modelId` differs. Credentials/region come from `settings`.
    """
    import boto3

    from core.settings import settings

    settings.validate_llm()  # ensure the active provider's creds are present

    client = boto3.client(
        "bedrock-runtime",
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID or None,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY or None,
    )
    kwargs = {
        "modelId": model_id,
        "messages": [{"role": "user", "content": [{"text": user_text}]}],
        "inferenceConfig": {"temperature": temperature, "maxTokens": max_tokens},
    }
    if system_prompt:
        kwargs["system"] = [{"text": system_prompt}]
    resp = client.converse(**kwargs)
    return resp["output"]["message"]["content"][0]["text"]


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
    """Exit node — holds the workflow's final result (whatever reached it)."""
    await _sleep_jittered(80)
    return {"status": "completed", "result": input_data}


# Index handlers by both their function name AND node_type for definition-driven dispatch
REGISTRY = {
    "start": run_start, "run_start": run_start,
    # Legacy aliases: workflows saved before the trigger -> start rename.
    "trigger": run_start, "run_trigger": run_start,
    "email_agent": run_email_agent, "run_email_agent": run_email_agent,
    "crm_agent": run_crm_agent, "run_crm_agent": run_crm_agent,
    "knowledge_agent": run_knowledge_agent, "run_knowledge_agent": run_knowledge_agent,
    "slack_agent": run_slack_agent, "run_slack_agent": run_slack_agent,
    "ai_agent": run_ai_agent, "run_ai_agent": run_ai_agent,
    "prompt_template": run_prompt_template, "run_prompt_template": run_prompt_template,
    "chat_model": run_chat_model, "run_chat_model": run_chat_model,
    "output_parser": run_output_parser, "run_output_parser": run_output_parser,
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
