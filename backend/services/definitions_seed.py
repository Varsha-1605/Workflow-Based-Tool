"""Seed built-in Definitions on startup. Idempotent (upsert by (type, key)).

Migrates the previously-hardcoded AGENT_CATALOG into the unified `definitions`
collection so the runtime can resolve execution through metadata instead of a
hardcoded Python registry. The Python handler functions still exist - they are
now referenced by name via `execution.handler` (kind="python_builtin").
"""
from services.definitions_service import make_definition


def _agent(key, name, icon, color, category, description, ui_schema, handler, schema=None):
    return make_definition(
        type="agent", key=key, name=name, description=description,
        category=category, icon=icon, color=color,
        ui_schema=ui_schema,
        schema=schema or {"type": "object", "properties": {f["key"]: {"type": f["type"]} for f in ui_schema}},
        execution={"kind": "python_builtin", "handler": handler},
        author="system", enabled=True, visibility="public",
    )


BUILTIN_AGENTS = [
    _agent("trigger", "Trigger", "Zap", "#EAB308", "Trigger", "Starts the workflow execution",
        [{"key":"trigger_type","label":"Trigger Type","type":"select",
          "options":["manual","webhook","schedule","email"],"default":"manual"},
         {"key":"payload","label":"Sample Payload (JSON)","type":"textarea",
          "default":'{"customer":"john@example.com","message":"My internet is down"}'}],
        handler="run_trigger"),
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
    _agent("ai_agent","AI Agent","Bot","#2563EB","Agents","Real LLM-powered agent (Emergent Universal Key)",
        [{"key":"provider","label":"Provider","type":"select","options":["openai","anthropic","gemini"],"default":"openai"},
         {"key":"model","label":"Model","type":"select",
          "options":["gpt-5.4","gpt-5.4-mini","claude-sonnet-4-6","gemini-3-flash-preview"],"default":"gpt-5.4"},
         {"key":"system_prompt","label":"System Prompt","type":"textarea","default":"You are a helpful AI assistant in a workflow."},
         {"key":"prompt","label":"User Prompt","type":"textarea","default":"Summarize the previous step output in one sentence."},
         {"key":"temperature","label":"Temperature","type":"number","default":0.7},
         {"key":"timeout","label":"Timeout (s)","type":"number","default":30}],
        handler="run_ai_agent"),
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
    _agent("end","End","Flag","#52525B","Utility","Terminates the workflow",
        [], handler="run_end"),
]

# I/O hints: trigger has 0 inputs, end has 0 outputs, merge has 2 inputs. Stored in extras.
_IO = {
    "trigger": (0,1), "end": (1,0), "merge": (2,1),
}
for d in BUILTIN_AGENTS:
    ins, outs = _IO.get(d["key"], (1,1))
    d["extras"]["inputs"] = ins
    d["extras"]["outputs"] = outs


async def seed_definitions(db):
    """Upsert built-in definitions; never overwrites user fields (only fills if missing)."""
    for d in BUILTIN_AGENTS:
        existing = await db.definitions.find_one({"type": d["type"], "key": d["key"]}, {"_id": 0})
        if existing:
            continue
        await db.definitions.insert_one(d)
