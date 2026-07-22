# Agentic Flow — Architecture

A visual, drag-and-drop platform for building and executing AI / automation workflows, in the spirit of
n8n, Flowise, Langflow, and Dify. Users assemble nodes on a canvas, connect them with edges, configure each
node, and execute the graph through a backend execution engine with live status streaming.

This document describes the system as it exists in the codebase today, and marks the planned direction where
relevant. It has three parts:

1. [System Architecture (End-to-End)](#1-system-architecture-end-to-end)
2. [Backend Architecture](#2-backend-architecture)
3. [Frontend Architecture](#3-frontend-architecture)

> **Conventions**
> - 🟢 **Now** — implemented and verifiable in the current code.
> - 🔜 **Planned** — from the roadmap in [`.claude/plans/01-plan.md`](../.claude/plans/01-plan.md); noted inline so this doc stays honest about current vs. target.
> - Diagrams are Mermaid (render on GitHub and most Markdown viewers).

---

## Abbreviations (full forms)

| Short | Full form | In short — what it does |
|---|---|---|
| **SPA** | Single-Page Application | one web page that updates in place instead of reloading |
| **API** | Application Programming Interface | the backend's set of URLs the frontend calls |
| **REST** | Representational State Transfer | the plain HTTP request style for those calls (GET / POST / PUT / DELETE) |
| **SSE** | Server-Sent Events | a one-way live stream from server → browser; pushes run status/logs without polling |
| **CRUD** | Create · Read · Update · Delete | the four basic operations on a stored record |
| **LLM** | Large Language Model | the AI model (Claude / Nova) that generates text |
| **JSON** | JavaScript Object Notation | the text format used to store and exchange data |
| **UUID** | Universally Unique Identifier | a random unique id string given to each record |
| **DFS** | Depth-First Search | the graph walk used to detect loops during validation |
| **CRA** | Create React App | the React build tooling (with a `craco` config override) |
| **CORS** | Cross-Origin Resource Sharing | the browser rule for which origins may call the API |
| **MCP** | Model Context Protocol | a standard for connecting AI to external tools |
| **JWT** | JSON Web Token | a signed token proving a logged-in user (planned auth) |
| **AWS** | Amazon Web Services | the cloud provider (Bedrock is its managed AI service) |

---

## Tech stack at a glance

| Layer | Technology |
|---|---|
| Frontend | React 19 · React Flow v11 (`reactflow`) · Zustand · Tailwind + shadcn/ui · CRA + craco |
| Backend | FastAPI · Motor (async MongoDB driver) · Python 3.13 |
| Database | MongoDB (collections: `workflows`, `executions`, `definitions`) |
| Transport | REST (axios) + Server-Sent Events (SSE) for live execution |
| LLM | 🟢 AWS Bedrock — Claude (4.5 family) + Amazon Nova, selectable per node (boto3 Converse API) |
| Config | 🟢 Central `core/settings.py` (pydantic-settings) reads `.env` — one source for DB, AWS, timeouts |
| Local run | 🟢 native `uvicorn` (backend :8001) + `npm` (frontend :3000) + MongoDB · 🔜 Docker Compose (deferred) |

## Repository layout

The exact layout as it exists in the codebase today.

```
Workflow-Based-Tool/
├── backend/
│   ├── server.py                      # FastAPI app + startup seeding
│   ├── database.py                    # single Mongo (Motor) client + get_db() / get_client()
│   ├── schemas.py                     # Pydantic models (Workflow · Node · Edge · Execution …)
│   ├── requirements.txt               # Python dependencies
│   ├── pytest.ini                     # test config
│   ├── .env                           # config values (Mongo URL · AWS keys)
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   └── settings.py                # central config (pydantic-settings, reads .env)
│   │
│   ├── routers/                       # HTTP boundary
│   │   ├── __init__.py
│   │   ├── workflows.py               # CRUD · duplicate · validate · share
│   │   ├── executions.py              # execute · list · get · approve/reject · SSE stream
│   │   ├── agents.py                  # node palette catalog
│   │   ├── definitions.py             # generic Platform Object CRUD
│   │   └── shared.py                  # public read-only workflow view
│   │
│   └── services/
│       ├── __init__.py
│       ├── validator.py               # structural graph validation
│       ├── executor.py                # WorkflowOrchestrator (scheduler)
│       ├── agents_runtime.py          # ALL node handlers in one file
│       ├── definitions_seed.py        # ALL built-in node definitions in one file
│       ├── definitions_service.py     # builds a definition document
│       ├── platform_object.py         # generic Platform Object model + permissions scaffold
│       ├── seed.py                    # example workflows
│       └── execution/                 # layered execution runtime
│           ├── __init__.py
│           ├── planner.py             # ExecutionPlanner
│           ├── context.py             # ExecutionContext (outputs · status · variables)
│           ├── context_engine.py      # ContextEngine ({{ }} substitution)
│           ├── expression_resolver.py # parses {{namespace.path}} tokens
│           ├── status.py              # canonical run / node status constants
│           ├── base.py                # Executor registry + interface
│           ├── builtin_executors.py   # python_builtin · set_variable · get_variable · template · rest_call* · mcp_tool* · llm_template
│           ├── NODE_CONTRACT.md       # how a node = Definition + Executor + config
│           └── providers/             # value sources for {{ }}
│               ├── __init__.py
│               ├── base.py
│               ├── workflow_provider.py
│               ├── node_provider.py
│               ├── execution_provider.py
│               ├── runtime_provider.py
│               └── legacy_providers.py  # shared · var · input namespaces
│
└── frontend/
    ├── package.json                   # dependencies + scripts
    ├── craco.config.js                # CRA build override
    ├── tailwind.config.js             # styling config
    ├── postcss.config.js              # CSS pipeline
    ├── components.json                # shadcn/ui config
    ├── jsconfig.json                  # path aliases (@/…)
    ├── .env                           # backend URL
    ├── README.md
    ├── plugins/health-check/          # optional dev health endpoints
    │   ├── health-endpoints.js
    │   └── webpack-health-plugin.js
    ├── public/
    │   └── index.html                 # HTML shell
    └── src/
        ├── index.js                   # React entry
        ├── App.js                     # router root
        ├── index.css                  # global styles
        ├── App.css
        │
        ├── pages/
        │   ├── WorkflowsPage.jsx      # workflow list / dashboard
        │   ├── EditorPage.jsx         # the canvas workspace
        │   └── SharedView.jsx         # public read-only view
        │
        ├── components/
        │   ├── AgenticNode.jsx        # node box on the canvas
        │   ├── NodePalette.jsx        # draggable node list
        │   ├── ConfigPanel.jsx        # selected node's settings form
        │   ├── LogsPanel.jsx          # live run logs
        │   ├── HistoryDrawer.jsx      # past runs
        │   ├── TopNav.jsx             # top toolbar
        │   ├── CreateWorkflowDialog.jsx
        │   └── ui/                    # 46 shadcn/ui primitives (button · input · select · dialog · tabs …)
        │
        ├── store/
        │   ├── flowStore.js           # graph + run state (Zustand)
        │   └── themeStore.js          # light / dark theme
        │
        ├── services/
        │   └── api.js                 # axios REST + SSE URL builder
        │
        ├── lib/
        │   ├── nodeStyles.js          # icon / colour / port resolution
        │   ├── configFields.js        # conditional-field (show_if) helpers
        │   └── utils.js
        │
        ├── hooks/
        │   └── use-toast.js           # toast notifications
        │
        └── constants/testIds/
            ├── auth.js
            ├── home.js
            └── index.js
```
`*` = scaffolded stub, not yet implemented.

---

## 1. System Architecture (End-to-End)

The platform is a classic three-tier app: a React single-page app, a FastAPI backend with a layered execution
engine, and MongoDB for persistence. The only external dependency is the LLM call made by the AI nodes
(**AI Agent** and **Chat Model**) to AWS Bedrock.

### 1.1 Component map

```mermaid
flowchart TB
  U(["User · Browser"]):::actor

  subgraph FE["Frontend — React 19 SPA"]
    PAGES["Pages<br/>WorkflowsPage · EditorPage · SharedView"]:::client
    CANVAS["React Flow Canvas<br/>AgenticNode · edges · minimap"]:::ui
    STORE["Zustand flowStore<br/>nodes · edges · nodeStatus · history"]:::store
    APIJS["services/api.js<br/>axios REST + EventSource SSE"]:::client
  end

  subgraph BE["Backend — FastAPI (/api)"]
    ROUTERS["Routers<br/>workflows · executions · agents · definitions · shared"]:::api
    VALID["validator.py"]:::svc
    ORCH["executor.py — WorkflowOrchestrator"]:::eng
    ENGINE["execution/<br/>Planner · ContextEngine · Providers · Executors"]:::eng
    RT["agents_runtime.py<br/>node handlers"]:::svc
    DEFS["Definition Registry /<br/>Platform Object"]:::svc
  end

  MONGO[("MongoDB<br/>workflows · executions · definitions")]:::data
  LLM["AWS Bedrock<br/>Claude · Nova"]:::ext

  U -->|interacts| PAGES
  PAGES --> CANVAS
  CANVAS <-->|read / write graph| STORE
  PAGES --> APIJS
  STORE --> APIJS
  APIJS -->|"REST: save · validate · run"| ROUTERS
  ROUTERS -.->|"SSE: live logs + status"| APIJS
  ROUTERS --> VALID
  ROUTERS -->|start execution| ORCH
  ORCH --> ENGINE
  ENGINE --> RT
  ENGINE --> DEFS
  RT -->|AI nodes| LLM
  ROUTERS <-->|CRUD| MONGO
  ORCH <-->|persist outputs · status · logs| MONGO
  DEFS <--> MONGO

  classDef actor  fill:#1f2937,stroke:#111827,color:#fff;
  classDef client fill:#eef2ff,stroke:#4f46e5,color:#0f172a;
  classDef ui     fill:#e0f2fe,stroke:#0284c7,color:#0f172a;
  classDef store  fill:#fef3c7,stroke:#d97706,color:#0f172a;
  classDef api    fill:#ede9fe,stroke:#7c3aed,color:#0f172a;
  classDef svc    fill:#ccfbf1,stroke:#0d9488,color:#0f172a;
  classDef eng    fill:#d1fae5,stroke:#059669,color:#0f172a;
  classDef data   fill:#e2e8f0,stroke:#475569,color:#0f172a;
  classDef ext    fill:#ffe4e6,stroke:#e11d48,color:#0f172a;
```

**How it works, step by step:**

1. **User** works in the React SPA; the **Pages** render the UI.
2. The **canvas** reads/writes the graph to the **Zustand store** (single source of truth).
3. Save / validate / run → **`api.js`** sends **REST** to the FastAPI **routers** (`/api`).
4. Routers do **MongoDB** CRUD, run **`validator.py`**, and on "run" hand off to the **Orchestrator**.
5. The Orchestrator drives the **engine** (Planner → ContextEngine → Providers → Executors), reading node metadata from the **Definition Registry** and dispatching to **handlers** (`agents_runtime.py`).
6. **AI nodes** → **AWS Bedrock**; all other nodes run in-process.
7. The Orchestrator persists `outputs / status / logs` to **MongoDB**; routers push them back via **SSE** for live status.

### 1.2 End-to-end flow — running a workflow

```mermaid
sequenceDiagram
  autonumber
  participant U as User
  participant FE as React SPA
  participant API as FastAPI /api
  participant ORCH as Orchestrator
  participant DB as MongoDB
  participant LLM as LLM (Bedrock)

  U->>FE: Click "Run"
  FE->>API: PUT /workflows/:id  (save graph)
  FE->>API: POST /workflows/:id/validate
  API-->>FE: valid / issues
  FE->>API: POST /execute/:id
  API->>DB: insert execution (status=pending)
  API-->>FE: { execution_id }
  API->>ORCH: BackgroundTask execute_workflow
  FE->>API: GET /executions/:id/stream (SSE opens)
  loop each ready wave (parallel)
    ORCH->>ORCH: pick ready nodes
    ORCH->>LLM: AI node → Bedrock (if any)
    ORCH->>DB: $set node_outputs · node_status · $push logs
    API-->>FE: SSE: status + logs + node_status
  end
  ORCH->>DB: status=success (or failed / paused)
  API-->>FE: SSE terminal event → close
```

**How it works, step by step:**

1. Click **Run** → frontend **saves** the graph (`PUT /workflows/:id`).
2. **Validate** (`POST …/validate`) → backend returns any issues (missing Start/End, dangling edges, cycles).
3. If valid → **execute** (`POST /execute/:id`); backend inserts an **execution** doc (`status=pending`), returns `execution_id`.
4. `execute_workflow` runs as a **FastAPI BackgroundTask** (non-blocking; HTTP returns immediately).
5. Frontend opens **SSE** (`GET /executions/:id/stream`).
6. The Orchestrator runs in **waves**: pick every **ready** node (predecessors done + edge selected), run the wave **in parallel** (`asyncio.gather`); AI nodes → **Bedrock**.
7. Each wave persists `node_outputs` / `node_status` / `logs`; **SSE** pushes them → live UI.
8. Ends `success` (or `failed` → downstream `skipped`, or `paused` at a `human_approval` node); SSE closes.

**Human-in-the-loop:** if the orchestrator reaches a `human_approval` node it sets the execution to `paused`
and returns. The UI shows an approval banner; `POST /executions/:id/approve|reject` resumes the run from saved
state.

### 1.3 Run / deployment model

- 🟢 **Today:** backend runs via `uvicorn` on port **8001** (the frontend `.env` targets `http://localhost:8001`);
  frontend runs via CRA/craco dev server; MongoDB must be reachable at `mongodb://localhost:27017`.
- 🔜 **Target (local-first):** a single `docker compose up` brings up **mongo + backend + frontend** — the host
  only needs Docker Desktop; all Python/Node/Mongo dependencies live inside images. **Bedrock is the only cloud
  dependency** (creds passed via env). All other production AWS infra (CloudFront, ECS, EventBridge, Secrets
  Manager, Cognito, CloudWatch…) is deferred to a separate deployment phase, each with a local equivalent
  (`.env`, APScheduler, local JWT, Python logging).

---

## 2. Backend Architecture

FastAPI at the edge, a services layer beneath it, and a small self-contained **execution runtime**
(`services/execution/`) that is the platform's most mature piece — a layered pipeline driven entirely by
metadata from the Definition Registry.

### 2.1 Entry point & lifecycle

`server.py` builds the FastAPI app, mounts all routers under `/api`, reads config + CORS from `settings`, and on
**startup** seeds the system:

1. `seed_definitions(db)` — upserts the built-in node definitions into `db.definitions`, and **refreshes** their
   system-managed fields (name, icon, form, executor) on every start so the catalog stays in sync as nodes evolve.
2. `backfill_platform_object_fields(db)` — normalizes older definition docs to the Platform Object shape.
3. `seed_examples(db)` — inserts two example workflows on first run.

> 🟢 A single Mongo client lives in `database.py`; `server.py` imports it (the earlier duplicate client is gone).

### 2.2 HTTP API surface

| Method & path | Router | Purpose |
|---|---|---|
| `GET /api/health` | server | Liveness check |
| `GET/POST /api/workflows` | workflows | List / create workflows |
| `GET/PUT/DELETE /api/workflows/{id}` | workflows | Read / update / delete |
| `POST /api/workflows/{id}/duplicate` | workflows | Clone a workflow |
| `POST /api/workflows/{id}/validate` | workflows | Structural validation |
| `POST/DELETE /api/workflows/{id}/share` | workflows | Create / revoke public share token |
| `POST /api/execute/{workflow_id}` | executions | Start a run (background task) |
| `GET /api/executions?workflow_id=` | executions | List runs |
| `GET /api/executions/{id}` | executions | Get one run |
| `GET /api/executions/{id}/stream` | executions | **SSE** live status/logs |
| `POST /api/executions/{id}/approve\|reject` | executions | Human-in-the-loop decision |
| `GET /api/agents` | agents | Node palette catalog (from definitions) |
| `GET/POST/PUT/DELETE /api/definitions` | definitions | Generic Platform Object CRUD |
| `GET /api/shared/{token}` | shared | Public read-only workflow |

> 🟢 No authentication today (CORS is wide open). 🔜 A local JWT layer + `check_permission()` enforcement is
> planned (optional for single-user local dev).

### 2.3 Data model (MongoDB)

Three schemaless collections, each keyed by a string UUID `id` (not Mongo's `_id`):

- **`workflows`** — `{ id, name, description, nodes[], edges[], viewport, created_at, updated_at }`. A node is
  `{ id, type:"agentic", position, data:{ label, nodeType, config } }`; an edge is
  `{ id, source, target, sourceHandle?, targetHandle? }`.
- **`executions`** — live run state: `{ id, workflow_id, status, logs[], node_outputs{}, node_status{},
  variables{}, errors[], result, pending_node_id, approval_decision, started_at, finished_at, duration_ms }`.
  (`variables` = the run's variable store; `errors` = structured `{node_id, type, message, timestamp}`; `result` =
  the End node's held output.)
- **`definitions`** — the **Definition / Platform Object** registry (node types and, in future, any extensible
  object). Each carries display metadata, JSON `schema`, `ui_schema`, `validation`, `execution` (dispatch
  metadata), plus `ownership` / `permissions` / `metadata` sections (permission scaffold, not yet enforced).

### 2.4 Node definition system (the registry)

Node types are **data, not code**. `definitions_seed.py` seeds the built-in nodes, grouped by category:

| Category | Nodes |
|---|---|
| Workflow | **Start** (`trigger`) · **End** (`end`, holds the final result) |
| AI | **AI Agent** · **Prompt Template** · **Chat Model** · **Output Parser** |
| Variables | **Set Variable** · **Get Variable** · **Template** |
| Logic | **Condition** · **Loop** · **Merge** |
| Agents (mock) | Email · CRM · Knowledge · Slack |
| Utility | **Human Approval** |

Each definition has an `execution` block naming its executor — e.g. `{ kind: "python_builtin", handler:
"run_chat_model" }` for handler-based nodes, or `{ kind: "set_variable" }` for context-aware executor kinds. The
frontend palette and config forms are generated from these via `GET /api/agents`, so **new node types are mostly
data — no frontend redeploy needed**.

### 2.5 Execution engine (layered runtime)

The engine separates *scheduling* from *per-node execution*. The layered call chain:

```
WorkflowOrchestrator (executor.py)
  └─ ExecutionPlanner.run_node(node, ctx)          # resolve definition · select executor · validate
       ├─ ContextEngine.resolve_value(config, ctx) # expand {{ns.path}} tokens
       │    └─ Provider.lookup(path, ctx)          # per-namespace value source
       └─ Executor.execute(ctx)                    # the actual work
```

```mermaid
flowchart TB
  ORCH["WorkflowOrchestrator (executor.py)<br/>ready-set wavefront · asyncio.gather<br/>pause / resume on human_approval"]:::eng
  PLAN["ExecutionPlanner<br/>resolve definition · select executor · validate"]:::eng
  CTX["ExecutionContext<br/>graph · node outputs · status · current frame"]:::eng
  CE["ContextEngine + ExpressionResolver<br/>{{ ns.path }} substitution"]:::eng
  PROV["Providers<br/>workflow · node · execution · runtime · shared · var · input"]:::eng
  EXR["Executor Registry (base.py)<br/>python_builtin · set_variable · get_variable · template · rest_call* · mcp_tool*"]:::eng
  RT["agents_runtime.py REGISTRY<br/>node handlers (mocks + real AI)"]:::svc
  DB[("MongoDB")]:::data
  LLM["AWS Bedrock (Claude · Nova)"]:::ext

  ORCH -->|run_node| PLAN
  PLAN --> CTX
  PLAN -->|resolve_value| CE
  CE --> PROV
  PROV -.->|read| CTX
  PLAN -->|select by execution.kind| EXR
  EXR -->|python_builtin| RT
  RT -->|AI nodes| LLM
  ORCH <-->|persist status · outputs · logs| DB

  classDef eng  fill:#d1fae5,stroke:#059669,color:#0f172a;
  classDef svc  fill:#ccfbf1,stroke:#0d9488,color:#0f172a;
  classDef data fill:#e2e8f0,stroke:#475569,color:#0f172a;
  classDef ext  fill:#ffe4e6,stroke:#e11d48,color:#0f172a;
```

**How a single node runs, step by step:**

1. Orchestrator calls `ExecutionPlanner.run_node(node, ctx)` with the shared **`ExecutionContext`** (`ctx`).
2. Planner resolves the node's **Definition** (config schema + `execution.kind`).
3. Derives the node's **input** from predecessor outputs held on `ctx`.
4. Runs config through the **ContextEngine** → each `{{namespace.path}}` resolved by its **Provider** (`var`, `input`, `node`…).
5. **Validates** the resolved config, then selects the **Executor** by `execution.kind`.
6. Executor runs: `python_builtin` → a handler (AI → **Bedrock**); `set_variable` / `template` read/write `ctx` variables.
7. Output stored on `ctx` + persisted to **MongoDB**; status → `success` (or `failed` → downstream `skipped`).
8. Repeat until no ready nodes remain.

The layers below make this possible:

- **Orchestrator (`executor.py`)** — not a naive single-pass topological sort but an iterative **ready-set /
  wavefront** scheduler: each tick it finds every node whose predecessors are resolved and whose incoming edge
  was actually selected (respecting `condition` `true`/`false` routing), then runs the whole wave **in parallel**
  via `asyncio.gather`. On failure it records a **structured error**, marks every node below the failure `skipped`,
  and ends cleanly. Run/node states are canonical constants (`status.py`); variables persist after each node
  (durable across pause/resume); the End node's output is surfaced as the run's `result`.
- **ExecutionPlanner (`planner.py`)** — resolves a node's Definition, derives its input from predecessor outputs,
  runs config through the ContextEngine, validates, selects the executor by `execution.kind`, and invokes it.
- **ContextEngine (`context_engine.py`) + Providers** — expands `{{namespace.path}}` expressions by routing each
  namespace to a Provider (`workflow`, `node`, `execution`, `runtime`, `shared`, `var`, `input`), with per-frame
  caching.
- **Executor Registry (`base.py`, `builtin_executors.py`)** — a pluggable registry keyed by `execution.kind`.
  `python_builtin` dispatches to an `agents_runtime` handler; `set_variable`/`get_variable`/`template` are
  context-aware executors (they read/write the run's variables); `llm_template` runs the Bedrock path; `rest_call`
  and `mcp_tool` are **scaffolded stubs**. 🔜 rest_call / mcp_tool get real implementations.
- **ExecutionContext (`context.py`)** — the single structured runtime object carrying the graph, per-node
  outputs/status, variables, metrics, and the current execution frame.

### 2.6 Node handlers & validation

- `agents_runtime.py` holds the node handlers. 🟢 **Real:** AI Agent + Chat Model (AWS Bedrock), Prompt Template,
  Output Parser, and Start/End. The four **Agent** nodes (Email/CRM/Knowledge/Slack) are still **mocks** (return
  sample data). `run_condition` is still a substring heuristic and `run_loop` a no-op — 🔜 both get real
  implementations (safe expression evaluator; real per-item loop).
- `validator.py` performs **structural** validation: must have a Start, warns on missing End, flags orphan nodes
  and dangling edges, and detects cycles via DFS. 🔜 per-node config validation against each Definition's JSON
  schema.

---

## 3. Frontend Architecture

A React SPA whose **single source of truth for the graph is a Zustand store**. The palette, canvas, and config
panel are all **data-driven** from the backend node catalog. UI components never talk to each other directly —
they read from and write to the store, and only `api.js` bridges to the backend.

### 3.1 Structure & routing

`index.js` mounts `App.js`, which wires `BrowserRouter`:

| Route | Page | Purpose |
|---|---|---|
| `/workflows` | `WorkflowsPage` | List / create / duplicate / delete workflows |
| `/workflows/:id` | `EditorPage` | The canvas workspace (main screen) |
| `/shared/:token` | `SharedView` | Public, read-only, locked-down canvas |

### 3.2 Component & data-flow map

```mermaid
flowchart TB
  IDX["index.js → App.js<br/>BrowserRouter"]:::client

  subgraph EDITOR["EditorPage — workspace"]
    TOP["TopNav<br/>save · run · undo/redo · import/export · share"]:::ui
    PAL["NodePalette<br/>categorized · searchable · draggable"]:::ui
    RF["ReactFlow Canvas<br/>AgenticNode · handles · minimap"]:::ui
    CFG["ConfigPanel<br/>dynamic form from ui_schema + JSON tab"]:::ui
    LOG["LogsPanel<br/>live execution logs"]:::ui
    HIST["HistoryDrawer<br/>past executions"]:::ui
  end

  subgraph STATE["State (Zustand)"]
    FS["flowStore<br/>nodes · edges · selectedNodeId<br/>nodeStatus · logs · history/future"]:::store
    TS["themeStore<br/>light/dark (persisted)"]:::store
  end

  API["services/api.js<br/>axios REST + EventSource SSE"]:::client
  BE["Backend /api"]:::api

  IDX --> EDITOR
  PAL -->|"dragstart: dataTransfer"| RF
  RF -->|"onDrop → screenToFlowPosition → addNode"| FS
  RF <-->|"onNodesChange · onConnect · onEdgesChange"| FS
  RF -->|"onNodeClick → selectNode"| FS
  CFG <-->|"read node · updateNodeConfig"| FS
  RF -.->|"nodeStatus → status ring + animated edges"| FS
  TOP -->|"save · validate · run"| API
  HIST --> API
  EDITOR -->|"mount: getWorkflow + listAgents"| API
  API <-->|"REST + SSE"| BE
  API -->|"setGraph · setAgentsCatalog · setNodeStatus · setLogs"| FS
  FS --> LOG
  TS -.->|theme| EDITOR

  classDef client fill:#eef2ff,stroke:#4f46e5,color:#0f172a;
  classDef ui     fill:#e0f2fe,stroke:#0284c7,color:#0f172a;
  classDef store  fill:#fef3c7,stroke:#d97706,color:#0f172a;
  classDef api    fill:#ede9fe,stroke:#7c3aed,color:#0f172a;
```

**How it works, step by step:**

1. **`EditorPage`** mount → `api.js` loads the workflow + node catalog into the **`flowStore`**.
2. **`NodePalette`** drag → puts the catalog entry on `dataTransfer`.
3. Drop on canvas → `screenToFlowPosition` → `flowStore.addNode` (defaults from `config_schema`).
4. Canvas edits (`onNodesChange` / `onConnect` / `onNodeClick`) → the **store** (single source of truth).
5. Select a node → **`ConfigPanel`** form generated from its `ui_schema`; edits → `updateNodeConfig`.
6. **`TopNav`** save / validate / run → `api.js` → backend.
7. On run, `api.js` opens **SSE** → pushes `nodeStatus` / `logs` to the store → live status rings, animated edges, **`LogsPanel`**.

### 3.3 State management (`store/flowStore.js`)

The Zustand store owns: `nodes`, `edges`, `selectedNodeId`, `agentsCatalog`, `nodeStatus`, `logs`,
`executionStatus`, `executionId`, and `history`/`future` (undo/redo). It wraps React Flow's own
`applyNodeChanges` / `applyEdgeChanges` / `addEdge`. The persisted workflow JSON *is* the store's `nodes`/`edges`
arrays — there is no separate serialization step.

### 3.4 Canvas, nodes & drag-and-drop 🟢

- A single React Flow node type is registered — `{ agentic: AgenticNode }`. The semantic type lives in
  `data.nodeType`.
- **Drag-and-drop:** `NodePalette` puts the catalog entry on `dataTransfer` at `dragstart`; the canvas' `onDrop`
  converts screen→flow coordinates via `screenToFlowPosition` and calls `flowStore.addNode`, which builds the
  node with defaults from its `config_schema`.
- **Connecting:** dragging between handles fires `onConnect`, adding a `smoothstep` edge.
- 🟢 **Dynamic ports:** `AgenticNode` renders its input/output handles from the Definition's `inputs`/`outputs`
  (`lib/nodeStyles.js` → `resolvePorts`). Ports can be a count *or* named descriptors — e.g. `condition` declares
  labelled `true`/`false` outputs generically, with no per-node special-case in the component.

### 3.5 Node configuration (`components/ConfigPanel.jsx`) 🟢

Selecting a node opens the inspector, which **generates a form from that node's `ui_schema`** — supported field
types are `text`, `textarea`, `number`, `select`, `boolean`, `json`, and `credential` (plus a raw JSON preview
tab). 🟢 It also does **client-side validation** (required markers, numeric min/max, JSON checks, a NaN guard) and
**conditional fields** (`show_if`, e.g. Start's payload only shows for non-manual modes) via `lib/configFields.js`.
🔜 the credential picker becomes functional when secrets land.

### 3.6 API integration & live execution (`services/api.js`)

`api.js` is a thin axios client for every REST endpoint, plus a `streamExecutionUrl` helper. Execution status is
**streamed, not polled**: once a run starts, `EditorPage` opens a browser `EventSource` on
`/executions/:id/stream`; each SSE message updates `nodeStatus` and `logs` in the store, so nodes light up and
edges animate live until a terminal (`success`/`failed`) event closes the stream. The human-approval banner is
driven by the `paused` + `pending_node_id` fields on those same messages.

> 🟢 No auth headers today. 🔜 A Bearer-token interceptor + `authStore` accompany the optional local JWT layer.

---

## Current limitations (summary) & direction of travel

| Area | Now 🟢 | Planned 🔜 |
|---|---|---|
| LLM | AWS Bedrock — Claude (4.5 family) + Nova, selectable per node | Dormant switch for OpenAI / Gemini / Groq / Ollama |
| Config | Central `settings.py` (`.env`); single Mongo client | — |
| Ports | Schema-driven dynamic ports (count or named true/false) | — |
| Config panel | Rich field types + validation + conditional fields | Credential picker becomes functional (with secrets) |
| Nodes | Workflow · AI · Variables live; 4 Agent nodes mocked; `loop`/`condition` placeholder | Data · Tools · Database · RAG nodes; real loop & safe condition eval |
| Local run | Native `uvicorn` + `npm` + MongoDB | `docker compose up` (deferred) |
| Secrets | Plaintext in node config | `.env` / `python-dotenv` + `{{secret.x}}` provider |
| Scheduling | Trigger modes are config; not yet wired | Webhook endpoint + APScheduler cron |
| Auth | None (CORS open) | Optional local JWT + enforced `check_permission()` |
| Monitoring | Per-execution logs + structured errors | Python logging → rotating files; history page |

For the full phased roadmap see [`.claude/plans/02-plan.md`](../.claude/plans/02-plan.md) and
[`02-implementation-plan.md`](./02-implementation-plan.md).
