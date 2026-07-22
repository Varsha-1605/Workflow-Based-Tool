# Implementation Plan — Agentic Workflow Builder (from scratch)

*How to build the whole system from an empty folder, step by step — backend first, then frontend.
Each step is one line, in build order. Written for progress updates. Kept simple and to the point.*

**What we're building:** a visual tool to design and run AI workflows — drag nodes onto a canvas,
connect them, configure each, and press Run (like n8n / Langflow / Dify).

**Stack:** Backend = FastAPI + MongoDB (Python). Frontend = React + React Flow. AI = AWS Bedrock (Claude + Nova).

**Status legend:** ✅ Done · 🔄 In progress · ⬜ Planned · ⏭️ Deferred

---

## Folder structure

Two top-level folders: `backend/` (the API + engine) and `frontend/` (the visual editor).

### Backend (`backend/`)

```
backend/
├── server.py                     FastAPI app entry — startup seeding, routers, CORS
├── database.py                   Single shared MongoDB client
├── schemas.py                    Data models (Workflow, Node, Edge, Execution, ...)
├── requirements.txt              Python dependencies
├── pytest.ini                    Test config
├── .env                          Config values (DB URL, AWS keys) — not committed
│
├── core/
│   ├── __init__.py
│   └── settings.py               Central configuration (DB, AWS/Bedrock, timeouts, LLM provider)
│
├── routers/                      HTTP API endpoints
│   ├── workflows.py              Create / read / update / delete / duplicate workflows
│   ├── executions.py             Start runs + live stream (SSE) + approve / reject
│   ├── agents.py                 Node catalog served to the frontend palette
│   ├── definitions.py            Node definition registry API
│   └── shared.py                 Public read-only share links
│
└── services/                     Business logic
    ├── definitions_service.py    Builds a node definition (metadata)
    ├── definitions_seed.py       Seeds built-in node definitions on startup
    ├── platform_object.py        Generic object model (ownership / permissions / metadata)
    ├── seed.py                   Seeds example workflows
    ├── validator.py              Workflow checks (has Start / End, valid edges, no loops)
    ├── agents_runtime.py         Node handler functions (incl. AI Agent → AWS Bedrock)
    ├── executor.py               Workflow Orchestrator — schedules & runs nodes
    └── execution/                The layered execution engine
        ├── planner.py            Resolves definition + config + executor for each node
        ├── context.py            ExecutionContext — runtime state of one run
        ├── context_engine.py     Resolves {{expressions}} through providers
        ├── expression_resolver.py  Parses {{namespace.path}} tokens
        ├── base.py               Executor registry (pluggable node kinds)
        ├── builtin_executors.py  Built-in executor kinds
        ├── status.py             Canonical run / node status values
        ├── NODE_CONTRACT.md      Docs: how a node is defined + run
        └── providers/            Value sources for expressions
            ├── base.py
            ├── workflow_provider.py
            ├── node_provider.py
            ├── execution_provider.py
            ├── runtime_provider.py
            └── legacy_providers.py   (shared / var / input namespaces)
```

### Frontend (`frontend/`)

```
frontend/
├── package.json                  Dependencies + scripts
├── craco.config.js               Build config (Create-React-App override)
├── tailwind.config.js            Styling config
├── postcss.config.js             CSS pipeline
├── components.json               UI component config
├── jsconfig.json                 Path aliases (@/…)
├── .env                          Backend URL
├── public/
│   └── index.html                App HTML shell
│
└── src/
    ├── index.js                  React entry point
    ├── App.js                    Routes + top-level layout
    ├── index.css / App.css       Global styles
    │
    ├── pages/
    │   ├── WorkflowsPage.jsx      Workflow list / dashboard
    │   ├── EditorPage.jsx         The canvas editor (main screen)
    │   └── SharedView.jsx         Public read-only view
    │
    ├── components/
    │   ├── AgenticNode.jsx        How a node looks on the canvas (+ dynamic ports)
    │   ├── NodePalette.jsx        Draggable node list (sidebar)
    │   ├── ConfigPanel.jsx        Selected node's settings form (+ validation)
    │   ├── LogsPanel.jsx          Live execution logs
    │   ├── HistoryDrawer.jsx      Past runs
    │   ├── TopNav.jsx             Top toolbar (save / run / undo / export …)
    │   ├── CreateWorkflowDialog.jsx  New-workflow dialog
    │   └── ui/                    Reusable UI primitives (button, input, select,
    │                              dialog, tabs, … ~50 shadcn/ui files)
    │
    ├── store/
    │   ├── flowStore.js           Canvas state (nodes / edges / undo / execution)
    │   └── themeStore.js          Light / dark theme
    │
    ├── services/
    │   └── api.js                 All backend API calls
    │
    ├── lib/
    │   ├── nodeStyles.js          Node icon / colour + port resolution
    │   ├── configFields.js        Conditional-field (show_if) helpers
    │   └── utils.js               Small helpers
    │
    ├── hooks/
    │   └── use-toast.js           Toast notifications
    │
    └── constants/testIds/         Test-id constants (auth.js, home.js, index.js)
```

---

## BACKEND — build order (start here)

| # | Step | What to build / what it does | Status |
|---|------|------------------------------|--------|
| 1 | Project setup | Create the FastAPI app, `requirements.txt`, and a `server.py` that starts with `uvicorn`. | ✅ |
| 2 | Database connection | Connect to MongoDB once (shared client), pick the database, expose it to the app. | ✅ |
| 3 | Central configuration | One settings file for everything (DB URL, AWS keys, timeouts) read from `.env`. | ✅ |
| 4 | Data models (schemas) | Define the shapes: Workflow, Node, Edge, Execution, Definition. | ✅ |
| 5 | Node registry (Definitions) | A "catalog" collection describing every node type: name, icon, colour, settings form, and which code runs it. Seed the built-in nodes on startup. | ✅ |
| 6 | Workflow CRUD APIs | Create / read / update / delete / duplicate workflows; import & export as JSON. | ✅ |
| 7 | Validation | Check a workflow before running: has a Start, has an End, no broken edges, no loops. | ✅ |
| 8 | Execution engine | The core: read the graph, run nodes in the right order, run independent branches in parallel, handle branch (true/false) routing. | ✅ |
| 9 | Node runtime (handlers) | The actual code each node runs. Start with built-in handlers; make it pluggable so new node types slot in. | ✅ |
| 10 | Execution states | Track each run: `pending → running → paused → success / failed / skipped`. | ✅ |
| 11 | Error handling | On failure: record a structured error, mark downstream nodes skipped, stop cleanly. | ✅ |
| 12 | Variables | Store values mid-run so later nodes can read them; keep them across pause/resume. | ✅ |
| 13 | Live execution stream (SSE) | Push run progress (node statuses, logs) to the UI in real time. | ✅ |
| 14 | Pause / resume (approvals) | Pause a run for a human decision, then continue. | ✅ |
| 15 | AI integration (AWS Bedrock) | The AI node calls a real model — Claude and Amazon Nova, selectable per node. | ✅ |
| 16 | Start / End nodes | Every workflow clearly begins at Start and ends at End (End holds the final result). | ✅ |
| 17 | Node contract (docs) | Document how a node = Definition + Handler + settings form, so adding nodes is repeatable. | ✅ |
| 18 | Variable nodes | Set / Get Variable + Template (carry values across the workflow). | ⬜ |
| 19 | AI nodes | Chat Model, Prompt, AI Agent, Output Parser as separate nodes. **← First Functional MVP** | ⬜ |
| 20 | Data nodes | JSON parse/build, read/write file. | ⬜ |
| 21 | Logic nodes | If / Switch / Loop / Merge / Retry / Error handler. | ⬜ |
| 22 | Tool nodes | HTTP request, MCP tools, code execution. | ⬜ |
| 23 | Database nodes | Query / insert / update / delete. | ⬜ |
| 24 | Knowledge / RAG nodes | Text splitter, embeddings, vector store, retriever. | ⬜ |
| 25 | Config validation | Check each node's settings against its schema before running. | ⬜ |
| 26 | Secrets & credentials | Keep API keys out of node config; reference them safely at run time. | ⬜ |
| 27 | Triggers (webhook) | Start a workflow from an external HTTP call. | ⬜ |
| 28 | Scheduling | Run workflows on a time schedule (e.g. every hour). | ⬜ |
| 29 | Authentication | Login + access control (optional for internal use). | ⬜ |
| 30 | Monitoring & history | Structured logs + saved run history. | ⬜ |

---

## FRONTEND — build order (start here)

| # | Step | What to build / what it does | Status |
|---|------|------------------------------|--------|
| 1 | Project setup | Create the React app, routing, and the base layout (top bar + main area). | ✅ |
| 2 | API service layer | One place that talks to the backend (list nodes, load/save workflow, run, stream). | ✅ |
| 3 | State store | Central store (Zustand) for nodes, edges, selection, run status, undo/redo history. | ✅ |
| 4 | Canvas | Set up React Flow — pan/zoom, grid, minimap, controls. | ✅ |
| 5 | Node component | How each node looks: title, icon, a few config values, connection points. | ✅ |
| 6 | Node palette | A sidebar listing all node types (grouped by category), each draggable. | ✅ |
| 7 | Drag-and-drop | Drag a node from the palette onto the canvas to create it. | ✅ |
| 8 | Connect nodes | Draw edges between node connection points. | ✅ |
| 9 | Config panel | A settings form for the selected node (fields come from its definition). | ✅ |
| 10 | Save / load / import / export | Persist the workflow; download/upload as JSON; undo/redo. | ✅ |
| 11 | Run + live status | Press Run, then show node status (running/success/failed) and logs live via the stream. | ✅ |
| 12 | Approval banner | When a run pauses for approval, show Approve / Reject. | ✅ |
| 13 | Dynamic ports | Draw connection points from each node's definition — many inputs/outputs, labelled true/false branches. | ✅ |
| 14 | Config field types | Text, number, dropdown, checkbox, JSON editor, secret field. | ✅ |
| 15 | Config validation | Required markers, number min/max, JSON checks, and a guard against saving invalid numbers. | ✅ |
| 16 | Conditional fields | Show/hide fields based on other choices (e.g. Start "manual" mode shows no extra config). | ✅ |
| 17 | Centralised styling | One place decides each node's icon and colour (from its definition) — no duplicated maps. | ✅ |
| 18 | Run history page | Review and reopen past executions. | ⬜ |
| 19 | Login gate | Sign-in screen (paired with backend auth). | ⬜ |

> The frontend is **data-driven**: the palette and each node's settings form are generated from what the
> backend sends. So most new node types need **no new frontend code** — they appear automatically.

---

## Cross-cutting / infrastructure

| Item | What it does | Status |
|------|--------------|--------|
| Containerisation (Docker) | One command to run the whole app locally (Mongo + backend + frontend). | ⏭️ Deferred |
| AWS deployment | Move from laptop to cloud (each local piece → its cloud equivalent). | ⬜ Last step |

---

## Summary

- **Backend foundations + engine are done** (steps 1–17): the app runs on our own infrastructure, config is
  centralised, the execution engine is solid (order, parallel branches, states, errors, variables, live streaming),
  and real AI calls work through AWS Bedrock.
- **Frontend editor is done** (steps 1–17): full drag-and-drop canvas, dynamic connection points, a complete
  settings panel with validation, and clear Start/End nodes.
- **Next:** build out the node library (Variables → AI → Data → Logic → Tools …) to reach the
  **First Functional MVP** — a real AI workflow built and run entirely in the UI.
