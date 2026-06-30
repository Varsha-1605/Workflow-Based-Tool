# Agentic Flow — Visual Agentic AI Workflow Platform

## Original Problem Statement
Build a modern, polished working prototype of a Visual Agentic AI Workflow Platform
inspired by n8n, Flowise, Langflow, and Dify. Users should visually build AI workflows
via drag-and-drop nodes, configure them, save/load/duplicate, validate, and execute
them through a backend execution engine. Architecture document attached as primary
source of truth.

## User Choices (Feb 2026)
- Stack: React (CRA/JS) + FastAPI + MongoDB (environment-fixed)
- LLM: Real LLM-powered "AI Agent" node via Emergent Universal Key (in addition to mocks)
- Theme: Both light + dark with toggle
- Seeding: Pre-seeded example workflows ("Customer Support Triage", "Lead Enrichment & Scoring")

## Architecture (Prototype)
- **Frontend** — React + React Flow + Zustand + Tailwind + shadcn/ui
  - `/workflows` — list/create/duplicate/delete
  - `/workflows/:id` — editor (TopNav + Palette + Canvas + ConfigPanel + LogsPanel)
- **Backend** — FastAPI + Motor (MongoDB)
  - Routers: workflows (CRUD+validate+duplicate), executions (start/list/get), agents (catalog)
  - Services: `validator.py` (start/end/orphans/cycles), `executor.py` (BFS graph traversal with live status), `agents_runtime.py` (mock agents + real LLM AI Agent via `emergentintegrations.LlmChat`), `seed.py` (example workflows)
- **Storage** — MongoDB collections: `workflows`, `executions`

## What's Implemented (2026-02 Initial Release)
- Workflows list page with cards, search, create, duplicate, delete
- Visual editor: drag-drop palette → React Flow canvas with grid, minimap, controls, zoom/pan
- 11 node types: trigger, email_agent, crm_agent, knowledge_agent, slack_agent, ai_agent (real LLM), condition, loop, merge, human_approval, end
- Dynamic configuration panel with form fields (text/textarea/number/select) + live JSON preview
- Save (PUT), Run (validate+execute), undo/redo, snap-to-grid, keyboard shortcuts (⌘S/⌘Z/⌘⇧Z/⌘Enter)
- Live execution: BFS traversal, animated edges between running→completed nodes, node status rings, live-streaming logs panel
- Validation: missing trigger, orphan nodes, cycles, invalid edges
- Light/Dark theme toggle (persisted)
- 2 pre-seeded example workflows demonstrating multi-branch fan-out/fan-in and conditional routing

## Tested & Verified
- 100% backend, 100% frontend (iteration_1.json) — CRUD, validate, execute (incl. real LLM call), UI flows

## Backlog (P1)
- Streaming logs over SSE (currently 600ms polling)
- Conditional edge labelling (true/false handles on Condition node)
- True parallelism for fan-out branches (currently sequential BFS)
- Workflow JSON import/export to `.json` file
- Execution history page per workflow
- Webhook trigger endpoint to fire workflows externally

## Backlog (P2)
- Plugin/marketplace agent registration UI
- Per-node retry config + dead-letter queue
- Version pinning for saved workflows
- Multi-user auth + workspace concept
