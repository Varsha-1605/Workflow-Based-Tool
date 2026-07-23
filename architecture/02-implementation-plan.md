# Implementation Plan — Agentic Workflow Builder (from scratch)

*How to build the whole system from an empty folder, step by step — backend first, then frontend.
Each step is one line, in build order. Written for progress updates. Kept simple and to the point.*

**What we're building:** a visual tool to design and run AI workflows — drag nodes onto a canvas,
connect them, configure each, and press Run (like n8n / Langflow / Dify).

**Stack:** Backend = FastAPI + MongoDB (Python). Frontend = React + React Flow. AI = AWS Bedrock (Claude + Nova).

---

## Folder structure

Two top-level folders — `backend/` (the API + engine) and `frontend/` (the visual editor) — plus a
`README.md`, a `docker-compose.yml` (database + backend + frontend in one command) and `.gitignore` at the root.

### Backend (`backend/`)

Grouped by **feature**, so a change touches one folder instead of five.

```
backend/
├── run.py                        Starts the API server
├── requirements.txt              Python dependencies
├── pytest.ini                    Test config
├── Dockerfile                    Container image for the API
├── .env                          Real config values (never committed)
├── .env.example                  Template listing every required setting
├── README.md                     Backend setup notes
├── tests/                        Tests, mirroring the app/ folders
│
└── app/
    ├── main.py                   Builds the app: mounts feature routes, CORS, startup seeding
    ├── routes.py                 Public read-only share links
    ├── service.py                Share-link logic
    │
    ├── core/                     Shared foundations used by every feature
    │   ├── settings.py           Central config (reads .env)
    │   ├── db.py                 The single MongoDB client
    │   ├── llm.py                AWS Bedrock client (Claude · Nova)
    │   ├── status.py             Canonical run / node status values
    │   └── platform_object.py    Generic object model (ownership · permissions · metadata)
    │
    ├── workflows/                FEATURE — build & store workflows
    │   ├── routes.py             Create · read · update · delete · duplicate
    │   ├── service.py            Workflow logic
    │   ├── models.py             Workflow · Node · Edge shapes
    │   ├── validator.py          Structural checks (Start/End · edges · loops)
    │   └── examples.py           Example workflows seeded on first run
    │
    ├── executions/               FEATURE — run workflows & report progress
    │   ├── routes.py             Run · list · get · approve/reject · live stream
    │   ├── service.py            Execution records + live (SSE) stream
    │   ├── models.py             Execution shape (status · outputs · logs · variables)
    │   └── engine/               The execution engine
    │       ├── orchestrator.py   Scheduler: ready waves · parallel · pause/resume
    │       ├── planner.py        Per node: definition → config → executor
    │       ├── context.py        ExecutionContext (outputs · status · variables)
    │       ├── expressions.py    Resolves {{ }} placeholders
    │       └── providers/        Where {{ }} values come from (var · input · node · workflow …)
    │
    └── nodes/                    FEATURE — the node library
        ├── routes.py             Node catalog served to the palette
        ├── registry.py           Executor registry (node kind → code that runs it)
        ├── builder.py            Helper that builds a node definition
        ├── seed.py               Loads / refreshes all node definitions on startup
        ├── NODE_CONTRACT.md      How to add a node (definition + handler + settings form)
        ├── workflow/             Start · End
        │   ├── definitions.py      What the node IS (name, icon, settings form)
        │   └── handlers.py         What the node DOES (the code that runs)
        ├── ai/                   Chat Model · Prompt Template · AI Agent · Output Parser · Memory
        ├── variables/            Set Variable · Get Variable · Template
        ├── logic/                If · Switch · Loop · Merge
        ├── data/                 JSON · Read File · Write File
        ├── tools/                HTTP Request · MCP Tool · Tool Calling · Code
        ├── knowledge/            Text Splitter · Embeddings · Vector Store · Retriever
        ├── database/             Query · Insert · Update · Delete
        └── human/                Human Approval
                                  (every category folder has definitions.py + handlers.py)
```

### Frontend (`frontend/`)

Grouped by **what the user is doing** on screen, not by file type.

```
frontend/
├── package.json                  Dependencies + scripts
├── craco.config.js               Build config (Create-React-App override)
├── tailwind.config.js            Styling config
├── postcss.config.js             CSS pipeline
├── components.json               UI component config
├── jsconfig.json                 Path aliases (@/…)
├── Dockerfile                    Container image for the web app
├── .env                          Real config (backend URL) — never committed
├── .env.example                  Template listing every required setting
├── README.md                     Frontend setup notes
├── plugins/                      Build-time plugins (e.g. dev health check)
├── public/
│   └── index.html                App HTML shell
│
└── src/
    ├── index.js                  React entry point
    ├── App.js                    Routes + top-level layout
    ├── index.css                 Global styles
    ├── App.css                   App-level styles
    │
    ├── pages/                    One file per screen
    │   ├── WorkflowsPage.jsx     Workflow list / dashboard
    │   ├── EditorPage.jsx        The canvas workspace (main screen)
    │   └── SharedView.jsx        Public read-only view
    │
    ├── features/                 Grouped by what the user is doing
    │   ├── canvas/               The node boxes, their ports, the edges
    │   ├── palette/              The draggable list of node types
    │   ├── inspector/            The selected node's settings form
    │   ├── execution/            Run logs, run history, approval banner
    │   └── workflows/            Workflow list screen pieces (e.g. create dialog)
    │
    ├── components/               Shared UI building blocks
    │   ├── layout/               Top toolbar, shells
    │   └── ui/                   Primitives (button · input · select · dialog …)
    │
    ├── store/                    flowStore (graph + run state) · themeStore
    ├── services/                 api.js — all backend calls (REST + live stream)
    ├── lib/                      Node styling/ports · config-field helpers · utils
    ├── hooks/                    Reusable React hooks (e.g. toasts)
    ├── constants/                Shared constants (e.g. test ids)
    └── assets/                   Icons, images
```

---

## BACKEND — build order (start here)

| # | Step | What to build / what it does |
|---|------|------------------------------|
| 1 | Project setup | Create the FastAPI app (`app/main.py`), `requirements.txt`, and a `run.py` that starts it with `uvicorn`. |
| 2 | Database connection | Connect to MongoDB once (shared client), pick the database, expose it to the app. |
| 3 | Central configuration | One settings file for everything (DB URL, AWS keys, timeouts) read from `.env`. |
| 4 | Data models (schemas) | Define the shapes: Workflow, Node, Edge, Execution, Definition. |
| 5 | Node registry (Definitions) | A "catalog" collection describing every node type: name, icon, colour, settings form, and which code runs it. Seed the built-in nodes on startup. |
| 6 | Workflow CRUD APIs | Create / read / update / delete / duplicate workflows; import & export as JSON. |
| 7 | Validation | Check a workflow before running: has a Start, has an End, no broken edges, no loops. |
| 8 | Execution engine | The core: read the graph, run nodes in the right order, run independent branches in parallel, handle branch (true/false) routing. |
| 9 | Node runtime (handlers) | The actual code each node runs. Start with built-in handlers; make it pluggable so new node types slot in. |
| 10 | Execution states | Track each run: `pending → running → paused → success / failed / skipped`. |
| 11 | Error handling | On failure: record a structured error, mark downstream nodes skipped, stop cleanly. |
| 12 | Variables | Store values mid-run so later nodes can read them; keep them across pause/resume. |
| 13 | Live execution stream (SSE) | Push run progress (node statuses, logs) to the UI in real time. |
| 14 | Pause / resume (approvals) | Pause a run for a human decision, then continue. |
| 15 | AI integration (AWS Bedrock) | The AI node calls a real model — Claude and Amazon Nova, selectable per node. |
| 16 | Start / End nodes | Every workflow clearly begins at Start and ends at End (End holds the final result). |
| 17 | Node contract (docs) | Document how a node = Definition + Handler + settings form, so adding nodes is repeatable. |
| 18 | Variable nodes | Set / Get Variable + Template (carry values across the workflow). |
| 19 | AI nodes | Chat Model, Prompt, AI Agent, Output Parser as separate nodes. **← First Functional MVP** |
| 20 | Data nodes | JSON parse/build, read/write file. |
| 21 | Logic nodes | If / Switch / Loop / Merge / Retry / Error handler. |
| 22 | Tool nodes | HTTP request, MCP tools, code execution. |
| 23 | Database nodes | Query / insert / update / delete. |
| 24 | Knowledge / RAG nodes | Text splitter, embeddings, vector store, retriever. |
| 25 | Config validation | Check each node's settings against its schema before running. |
| 26 | Secrets & credentials | Keep API keys out of node config; reference them safely at run time. |
| 27 | Triggers (webhook) | Start a workflow from an external HTTP call. |
| 28 | Scheduling | Run workflows on a time schedule (e.g. every hour). |
| 29 | Authentication | Login + access control (optional for internal use). |
| 30 | Monitoring & history | Structured logs + saved run history. |

---

## FRONTEND — build order (start here)

| # | Step | What to build / what it does |
|---|------|------------------------------|
| 1 | Project setup | Create the React app, routing, and the base layout (top bar + main area). |
| 2 | API service layer | One place that talks to the backend (list nodes, load/save workflow, run, stream). |
| 3 | State store | Central store (Zustand) for nodes, edges, selection, run status, undo/redo history. |
| 4 | Canvas | Set up React Flow — pan/zoom, grid, minimap, controls. |
| 5 | Node component | How each node looks: title, icon, a few config values, connection points. |
| 6 | Node palette | A sidebar listing all node types (grouped by category), each draggable. |
| 7 | Drag-and-drop | Drag a node from the palette onto the canvas to create it. |
| 8 | Connect nodes | Draw edges between node connection points. |
| 9 | Config panel | A settings form for the selected node (fields come from its definition). |
| 10 | Save / load / import / export | Persist the workflow; download/upload as JSON; undo/redo. |
| 11 | Run + live status | Press Run, then show node status (running/success/failed) and logs live via the stream. |
| 12 | Approval banner | When a run pauses for approval, show Approve / Reject. |
| 13 | Dynamic ports | Draw connection points from each node's definition — many inputs/outputs, labelled true/false branches. |
| 14 | Config field types | Text, number, dropdown, checkbox, JSON editor, secret field. |
| 15 | Config validation | Required markers, number min/max, JSON checks, and a guard against saving invalid numbers. |
| 16 | Conditional fields | Show/hide fields based on other choices (e.g. Start "manual" mode shows no extra config). |
| 17 | Centralised styling | One place decides each node's icon and colour (from its definition) — no duplicated maps. |
| 18 | Run history page | Review and reopen past executions. |
| 19 | Login gate | Sign-in screen (paired with backend auth). |

> The frontend is **data-driven**: the palette and each node's settings form are generated from what the
> backend sends. So most new node types need **no new frontend code** — they appear automatically.

---
