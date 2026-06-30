"""Seed example workflows on first run."""
from datetime import datetime, timezone
import uuid


def _now():
    return datetime.now(timezone.utc).isoformat()


def _node(node_id, node_type, label, x, y, config=None):
    return {
        "id": node_id,
        "type": "agentic",
        "position": {"x": x, "y": y},
        "data": {
            "label": label,
            "nodeType": node_type,
            "config": config or {},
        },
    }


def _edge(eid, source, target):
    return {
        "id": eid,
        "source": source,
        "target": target,
        "sourceHandle": None,
        "targetHandle": None,
        "animated": False,
        "type": "smoothstep",
    }


def _support_triage():
    nodes = [
        _node("n1", "trigger", "Email Trigger", 80, 200,
              {"trigger_type": "email",
               "payload": '{"customer":"john@example.com","message":"Internet down"}'}),
        _node("n2", "email_agent", "Read Email", 360, 200,
              {"mailbox": "support@company.com", "provider": "gmail"}),
        _node("n3", "crm_agent", "Lookup CRM", 640, 120,
              {"crm_provider": "salesforce"}),
        _node("n4", "knowledge_agent", "Search SOPs", 640, 280,
              {"index": "support-sop", "top_k": 3}),
        _node("n5", "ai_agent", "Draft Reply", 940, 200,
              {"provider": "openai", "model": "gpt-5.4-mini",
               "system_prompt": "You draft concise support replies in 2 sentences.",
               "prompt": "Based on the CRM data and knowledge base hits, draft a reply.",
               "temperature": 0.4, "timeout": 30}),
        _node("n6", "slack_agent", "Notify #support", 1220, 200,
              {"channel": "#support", "message_template": "New ticket from {{customer}}"}),
        _node("n7", "end", "End", 1500, 200),
    ]
    edges = [
        _edge("e1", "n1", "n2"),
        _edge("e2", "n2", "n3"),
        _edge("e3", "n2", "n4"),
        _edge("e4", "n3", "n5"),
        _edge("e5", "n4", "n5"),
        _edge("e6", "n5", "n6"),
        _edge("e7", "n6", "n7"),
    ]
    return {
        "id": str(uuid.uuid4()),
        "name": "Customer Support Triage",
        "description": "Reads inbound email, enriches with CRM + SOPs, drafts AI reply, notifies Slack.",
        "nodes": nodes,
        "edges": edges,
        "viewport": {"x": 0, "y": 0, "zoom": 0.85},
        "created_at": _now(),
        "updated_at": _now(),
    }


def _lead_enrichment():
    nodes = [
        _node("n1", "trigger", "Manual Trigger", 80, 200,
              {"trigger_type": "manual", "payload": '{"lead_email":"alice@acme.com"}'}),
        _node("n2", "crm_agent", "Find Customer", 380, 200, {"crm_provider": "hubspot"}),
        _node("n3", "ai_agent", "Score Lead", 680, 200,
              {"provider": "anthropic", "model": "claude-sonnet-4-6",
               "system_prompt": "You are a lead scoring assistant.",
               "prompt": "Score this lead 0-100 and explain in one line.",
               "temperature": 0.2, "timeout": 30}),
        _node("n4", "condition", "Score > 70?", 980, 200,
              {"expression": "input.score > 70"}),
        _node("n5", "slack_agent", "Alert Sales", 1280, 120, {"channel": "#sales-hot-leads"}),
        _node("n6", "end", "End", 1280, 280),
    ]
    edges = [
        _edge("e1", "n1", "n2"),
        _edge("e2", "n2", "n3"),
        _edge("e3", "n3", "n4"),
        _edge("e4", "n4", "n5"),
        _edge("e5", "n4", "n6"),
        _edge("e6", "n5", "n6"),
    ]
    return {
        "id": str(uuid.uuid4()),
        "name": "Lead Enrichment & Scoring",
        "description": "Looks up a lead, scores it via LLM, and alerts sales if hot.",
        "nodes": nodes,
        "edges": edges,
        "viewport": {"x": 0, "y": 0, "zoom": 0.85},
        "created_at": _now(),
        "updated_at": _now(),
    }


async def seed_examples(db):
    count = await db.workflows.count_documents({})
    if count > 0:
        return
    await db.workflows.insert_many([_support_triage(), _lead_enrichment()])
