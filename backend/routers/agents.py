"""Agent registry route - exposes available node types to the frontend palette."""
from fastapi import APIRouter

router = APIRouter(prefix="/agents", tags=["agents"])

AGENT_CATALOG = [
    {"type": "trigger", "label": "Trigger", "category": "Trigger", "icon": "Zap",
     "description": "Starts the workflow execution",
     "inputs": 0, "outputs": 1,
     "config_schema": [
         {"key": "trigger_type", "label": "Trigger Type", "type": "select",
          "options": ["manual", "webhook", "schedule", "email"], "default": "manual"},
         {"key": "payload", "label": "Sample Payload (JSON)", "type": "textarea",
          "default": '{"customer":"john@example.com","message":"My internet is down"}'},
     ]},

    {"type": "email_agent", "label": "Email Agent", "category": "Agents", "icon": "Mail",
     "description": "Reads and classifies incoming email (mocked)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "mailbox", "label": "Mailbox", "type": "text", "default": "support@company.com"},
         {"key": "provider", "label": "Provider", "type": "select",
          "options": ["gmail", "outlook", "imap"], "default": "gmail"},
     ]},
    {"type": "crm_agent", "label": "CRM Agent", "category": "Agents", "icon": "Users",
     "description": "Looks up customer record (mocked)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "crm_provider", "label": "CRM Provider", "type": "select",
          "options": ["salesforce", "hubspot", "zoho"], "default": "salesforce"},
     ]},
    {"type": "knowledge_agent", "label": "Knowledge Agent", "category": "Agents", "icon": "BookOpen",
     "description": "Returns retrieved knowledge / RAG (mocked)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "index", "label": "Knowledge Index", "type": "text", "default": "support-sop"},
         {"key": "top_k", "label": "Top K", "type": "number", "default": 3},
     ]},
    {"type": "slack_agent", "label": "Slack Agent", "category": "Agents", "icon": "MessageSquare",
     "description": "Posts a Slack notification (mocked)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "channel", "label": "Channel", "type": "text", "default": "#support"},
         {"key": "message_template", "label": "Message Template", "type": "textarea",
          "default": "New ticket: {{issue}}"},
     ]},
    {"type": "ai_agent", "label": "AI Agent", "category": "Agents", "icon": "Bot",
     "description": "Real LLM-powered agent (Emergent Universal Key)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "provider", "label": "Provider", "type": "select",
          "options": ["openai", "anthropic", "gemini"], "default": "openai"},
         {"key": "model", "label": "Model", "type": "select",
          "options": ["gpt-5.4", "gpt-5.4-mini", "claude-sonnet-4-6", "gemini-3-flash-preview"],
          "default": "gpt-5.4"},
         {"key": "system_prompt", "label": "System Prompt", "type": "textarea",
          "default": "You are a helpful AI assistant in a workflow."},
         {"key": "prompt", "label": "User Prompt", "type": "textarea",
          "default": "Summarize the previous step output in one sentence."},
         {"key": "temperature", "label": "Temperature", "type": "number", "default": 0.7},
         {"key": "timeout", "label": "Timeout (s)", "type": "number", "default": 30},
     ]},

    {"type": "condition", "label": "Condition", "category": "Logic", "icon": "GitBranch",
     "description": "Branches based on an expression",
     "inputs": 1, "outputs": 2,
     "config_schema": [
         {"key": "expression", "label": "JS-like expression", "type": "text",
          "default": "input.priority == 'high'"},
     ]},
    {"type": "loop", "label": "Loop", "category": "Logic", "icon": "Repeat",
     "description": "Repeats downstream nodes N times",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "iterations", "label": "Iterations", "type": "number", "default": 3},
     ]},
    {"type": "merge", "label": "Merge", "category": "Logic", "icon": "GitMerge",
     "description": "Combines multiple inputs into one",
     "inputs": 2, "outputs": 1,
     "config_schema": []},

    {"type": "human_approval", "label": "Human Approval", "category": "Utility", "icon": "UserCheck",
     "description": "Pauses for human approval (auto-approved in prototype)",
     "inputs": 1, "outputs": 1,
     "config_schema": [
         {"key": "approver", "label": "Approver", "type": "text", "default": "manager@company.com"},
     ]},
    {"type": "end", "label": "End", "category": "Utility", "icon": "Flag",
     "description": "Terminates the workflow",
     "inputs": 1, "outputs": 0,
     "config_schema": []},
]


@router.get("")
async def list_agents():
    return AGENT_CATALOG
