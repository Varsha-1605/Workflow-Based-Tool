"""Seed built-in Definitions on startup. Idempotent (upsert by (type, key)).

Migrates the previously-hardcoded AGENT_CATALOG into the unified `definitions`
collection so the runtime can resolve execution through metadata instead of a
hardcoded Python registry. The Python handler functions still exist - they are
now referenced by name via `execution.handler` (kind="python_builtin").
"""
from services.definitions_service import make_definition


def _agent(key, name, icon, color, category, description, ui_schema,
           handler=None, schema=None, kind="python_builtin"):
    execution = {"kind": kind}
    if handler:
        execution["handler"] = handler
    return make_definition(
        type="agent", key=key, name=name, description=description,
        category=category, icon=icon, color=color,
        ui_schema=ui_schema,
        schema=schema or {"type": "object", "properties": {f["key"]: {"type": f["type"]} for f in ui_schema}},
        execution=execution,
        author="system", enabled=True, visibility="public",
    )


# Bedrock model IDs offered on AI nodes. Claude (4.5 family) via us. inference
# profiles + Amazon Nova. Account model-access governs what actually runs.
_BEDROCK_MODELS = [
    "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
    "us.anthropic.claude-haiku-4-5-20251001-v1:0",
    "us.anthropic.claude-opus-4-1-20250805-v1:0",
    "amazon.nova-pro-v1:0",
    "amazon.nova-lite-v1:0",
    "amazon.nova-micro-v1:0",
]
_DEFAULT_MODEL = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"


BUILTIN_AGENTS = [
    _agent("start", "Start", "Play", "#EAB308", "Workflow",
        "Entry point — starts the workflow and provides its initial input.",
        [{"key":"trigger_type","label":"Start Mode","type":"select",
          "options":["manual","webhook","schedule","email"],"default":"manual"},
         # Initial input only applies to non-manual modes (webhook/schedule/email).
         # In manual mode the Start node is just a marker — no configuration.
         {"key":"payload","label":"Initial Input (JSON)","type":"json",
          "show_if":{"field":"trigger_type","not":"manual"}}],
        handler="run_start"),
    _agent("email_agent","Email Agent","Mail","#2563EB","Agents","Reads and classifies incoming email (mocked)",
        [{"key":"mailbox","label":"Mailbox","type":"text","default":"support@company.com"},
         {"key":"provider","label":"Provider","type":"select","options":["gmail","outlook","imap"],"default":"gmail"}],
        handler="run_email_agent"),
    _agent("crm_agent","CRM Agent","Users","#2563EB","Agents","Looks up customer record (mocked)",
        [{"key":"crm_provider","label":"CRM Provider","type":"select","options":["salesforce","hubspot","zoho"],"default":"salesforce"}],
        handler="run_crm_agent"),
    _agent("knowledge_agent","Knowledge Agent","BookOpen","#2563EB","Agents","Returns retrieved knowledge / RAG (mocked)",
        [{"key":"index","label":"Knowledge Index","type":"text","default":"support-sop"},
         {"key":"top_k","label":"Top K","type":"number","default":3}],
        handler="run_knowledge_agent"),
    _agent("slack_agent","Slack Agent","MessageSquare","#2563EB","Agents","Posts a Slack notification (mocked)",
        [{"key":"channel","label":"Channel","type":"text","default":"#support"},
         {"key":"message_template","label":"Message Template","type":"textarea","default":"New ticket: {{issue}}"}],
        handler="run_slack_agent"),
    _agent("ai_agent","AI Agent","Bot","#2563EB","AI","All-in-one LLM agent via AWS Bedrock (Claude + Nova)",
        [{"key":"provider","label":"Provider","type":"select","options":["bedrock"],"default":"bedrock"},
         {"key":"model","label":"Model","type":"select","options":_BEDROCK_MODELS,"default":_DEFAULT_MODEL},
         {"key":"system_prompt","label":"System Prompt","type":"textarea","default":"You are a helpful AI assistant in a workflow."},
         {"key":"prompt","label":"User Prompt","type":"textarea","default":"Summarize the previous step output in one sentence."},
         {"key":"temperature","label":"Temperature","type":"number","default":0.7,"min":0,"max":1},
         {"key":"max_tokens","label":"Max Tokens","type":"number","default":2048,"min":1}],
        handler="run_ai_agent"),
    _agent("prompt_template","Prompt Template","FileText","#2563EB","AI",
        "Builds a system + user prompt (fill values with {{var.name}} or {{input.field}}).",
        [{"key":"system_prompt","label":"System Prompt","type":"textarea","default":"You are a helpful assistant."},
         {"key":"user_prompt","label":"User Prompt","type":"textarea","default":"Summarize: {{var.text}}"}],
        handler="run_prompt_template"),
    _agent("chat_model","Chat Model","Sparkles","#2563EB","AI",
        "Calls an LLM (AWS Bedrock) with the incoming prompt.",
        [{"key":"model","label":"Model","type":"select","options":_BEDROCK_MODELS,"default":_DEFAULT_MODEL},
         {"key":"temperature","label":"Temperature","type":"number","default":0.7,"min":0,"max":1},
         {"key":"max_tokens","label":"Max Tokens","type":"number","default":2048,"min":1}],
        handler="run_chat_model"),
    _agent("output_parser","Output Parser","FileOutput","#2563EB","AI",
        "Parses the model output — raw text or structured JSON.",
        [{"key":"format","label":"Format","type":"select","options":["text","json"],"default":"text"}],
        handler="run_output_parser"),
    _agent("set_variable","Set Variable","Variable","#7C3AED","Variables",
        "Stores a value under a name for later nodes to read (via {{var.name}}).",
        [{"key":"name","label":"Variable Name","type":"text","default":"","required":True},
         {"key":"value","label":"Value (blank = use input)","type":"text","default":""}],
        kind="set_variable"),
    _agent("get_variable","Get Variable","Variable","#7C3AED","Variables",
        "Reads a previously-set variable and passes it downstream.",
        [{"key":"name","label":"Variable Name","type":"text","default":"","required":True}],
        kind="get_variable"),
    _agent("template","Template","Braces","#7C3AED","Variables",
        "Fills variables into a text template — reference values with {{var.name}}.",
        [{"key":"template","label":"Template","type":"textarea","default":"Hello {{var.name}}"}],
        kind="template"),
    _agent("condition","Condition","GitBranch","#EA580C","Logic","Branches based on an expression",
        [{"key":"expression","label":"JS-like expression","type":"text","default":"input.priority == 'high'"}],
        handler="run_condition"),
    _agent("loop","Loop","Repeat","#EA580C","Logic","Repeats downstream nodes N times",
        [{"key":"iterations","label":"Iterations","type":"number","default":3}],
        handler="run_loop"),
    _agent("merge","Merge","GitMerge","#EA580C","Logic","Combines multiple inputs into one",
        [], handler="run_merge"),
    _agent("human_approval","Human Approval","UserCheck","#52525B","Utility","Pauses for human approval",
        [{"key":"approver","label":"Approver","type":"text","default":"manager@company.com"}],
        handler="run_human_approval"),
    _agent("end","End","Flag","#52525B","Workflow","Exit point — holds the workflow's final result.",
        [], handler="run_end"),
]

# I/O hints stored in extras. `inputs`/`outputs` are either a count (int) or a
# list of named port descriptors `{id,label,color}`. Named ports let a node like
# `condition` declare true/false branches the canvas renders generically — no
# per-node special-casing in the frontend.
_IO = {
    "start": (0, 1), "end": (1, 0), "merge": (2, 1),
}
_NAMED_OUTPUTS = {
    "condition": [
        {"id": "true", "label": "true", "color": "#10b981"},
        {"id": "false", "label": "false", "color": "#ef4444"},
    ],
}
for d in BUILTIN_AGENTS:
    ins, outs = _IO.get(d["key"], (1, 1))
    d["extras"]["inputs"] = ins
    d["extras"]["outputs"] = _NAMED_OUTPUTS.get(d["key"], outs)


# System-managed fields refreshed from code on every start. Platform Object
# sections (ownership/permissions/metadata/PO marker) are never touched here.
_MANAGED_FIELDS = (
    "name", "description", "category", "icon", "color",
    "ui_schema", "schema", "execution", "enabled", "visibility",
)


async def seed_definitions(db):
    """Upsert built-in definitions.

    New definitions are inserted whole. For existing ones, the system-managed
    presentation/execution fields are refreshed from code (so built-ins stay in
    sync as the catalog evolves), while user/platform sections are preserved.
    """
    for d in BUILTIN_AGENTS:
        existing = await db.definitions.find_one({"type": d["type"], "key": d["key"]}, {"_id": 0})
        if not existing:
            await db.definitions.insert_one(d)
            continue
        set_doc = {k: d[k] for k in _MANAGED_FIELDS if k in d}
        # Merge the I/O hints into extras without clobbering other extras keys.
        set_doc["extras.inputs"] = d["extras"]["inputs"]
        set_doc["extras.outputs"] = d["extras"]["outputs"]
        await db.definitions.update_one(
            {"type": d["type"], "key": d["key"]}, {"$set": set_doc}
        )


async def migrate_trigger_to_start(db) -> dict:
    """Rename the Start node's key from `trigger` to `start`. Idempotent.

    Drops the superseded `trigger` definition and rewrites `nodeType` on every
    saved workflow node. Runs on every start; a no-op once nothing matches.
    """
    removed = (await db.definitions.delete_one({"type": "agent", "key": "trigger"})).deleted_count
    rewritten = 0
    async for wf in db.workflows.find({"nodes.data.nodeType": "trigger"}, {"id": 1, "nodes": 1}):
        nodes = wf.get("nodes") or []
        for n in nodes:
            if (n.get("data") or {}).get("nodeType") == "trigger":
                n["data"]["nodeType"] = "start"
        await db.workflows.update_one({"id": wf["id"]}, {"$set": {"nodes": nodes}})
        rewritten += 1
    return {"definitions_removed": removed, "workflows_rewritten": rewritten}
