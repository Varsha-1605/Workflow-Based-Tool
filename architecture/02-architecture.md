# Agentic Flow — Architecture

A visual, drag-and-drop platform for building and executing AI / automation workflows, in the spirit of
n8n, Flowise, Langflow, and Dify. Users assemble nodes on a canvas, connect them with edges, configure each
node, and execute the graph through a backend execution engine with live status streaming.

This document describes the overall architecture in three parts:

1. System Architecture (End-to-End)
2. Backend Architecture
3. Frontend Architecture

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
| **AWS** | Amazon Web Services | the cloud provider (Bedrock is its managed AI service) |

---

## Tech stack at a glance

| Layer | Technology |
|---|---|
| Frontend | React 19 · React Flow v11 (`reactflow`) · Zustand · Tailwind + shadcn/ui · CRA + craco |
| Backend | FastAPI · Motor (async MongoDB driver) · Python 3.13 |
| Database | MongoDB (collections: `workflows`, `executions`, `definitions`) |
| Transport | REST (axios) + Server-Sent Events (SSE) for live execution |
| LLM | AWS Bedrock — Claude (4.5 family) + Amazon Nova, selectable per node (boto3 Converse API) |
| Config | Central `core/settings.py` (pydantic-settings) reads `.env` — one source for DB, AWS, timeouts |
| Runtime | Native `uvicorn` (backend :8001) + `npm` (frontend :3000) + MongoDB, or a single `docker compose up` |

## Repository layout

The code is organised **by feature, not by file type** — everything needed for one capability lives in one
folder (its endpoints, its logic, its data shapes), and anything shared by all features lives in `core/`.
Adding a capability means adding a folder, not editing files scattered across the tree.

```
Workflow-Based-Tool/
├── backend/
│   ├── run.py                        # starts the API server
│   ├── requirements.txt              # Python dependencies
│   ├── pytest.ini                    # test config
│   ├── .env                          # config values (database URL, AWS keys)
│   ├── tests/                        # tests, mirroring the app/ folders
│   │
│   └── app/
│       ├── main.py                   # builds the app: mounts feature routes, CORS, startup seeding
│       │
│       ├── core/                     # shared foundations used by every feature
│       │   ├── settings.py           # central config (reads .env)
│       │   ├── db.py                 # the single MongoDB client
│       │   ├── llm.py                # AWS Bedrock client (Claude · Nova)
│       │   ├── status.py             # canonical run / node status values
│       │   └── platform_object.py    # generic object model (ownership · permissions · metadata)
│       │
│       ├── workflows/                # FEATURE — build & store workflows
│       │   ├── routes.py             # create · read · update · delete · duplicate
│       │   ├── service.py            # workflow logic
│       │   ├── models.py             # Workflow · Node · Edge shapes
│       │   ├── validator.py          # structural checks (Start/End · edges · loops)
│       │   └── examples.py           # example workflows seeded on first run
│       │
│       ├── executions/               # FEATURE — run workflows & report progress
│       │   ├── routes.py             # run · list · get · approve/reject · live stream
│       │   ├── service.py            # execution records + live (SSE) stream
│       │   ├── models.py             # Execution shape (status · outputs · logs · variables)
│       │   └── engine/               # the execution engine
│       │       ├── orchestrator.py   # scheduler: ready waves · parallel · pause/resume
│       │       ├── planner.py        # per node: definition → config → executor
│       │       ├── context.py        # ExecutionContext (outputs · status · variables)
│       │       ├── expressions.py    # resolves {{ }} placeholders
│       │       └── providers/        # where {{ }} values come from (var · input · node · workflow …)
│       │
│       ├── nodes/                    # FEATURE — the node library
│       │   ├── routes.py             # node catalog served to the palette
│       │   ├── registry.py           # executor registry (node kind → code that runs it)
│       │   ├── definition.py         # how a node definition is built
│       │   ├── seed.py               # loads / refreshes all node definitions on startup
│       │   ├── workflow/             # Start · End
│       │   │   ├── definitions.py    #   what the node IS (name, icon, settings form)
│       │   │   └── handlers.py       #   what the node DOES (the code that runs)
│       │   ├── ai/                   # Chat Model · Prompt Template · AI Agent · Output Parser
│       │   ├── variables/            # Set Variable · Get Variable · Template
│       │   ├── logic/                # If · Switch · Loop · Merge
│       │   ├── data/                 # JSON · Read File · Write File
│       │   ├── tools/                # HTTP Request · MCP Tool · Code
│       │   ├── agents/               # Email · CRM · Knowledge · Slack
│       │   └── human/                # Human Approval
│       │                             #   (every category folder has definitions.py + handlers.py)
│       │
│       └── sharing/                  # FEATURE — public read-only share links
│           ├── routes.py
│           └── service.py
│
└── frontend/
    ├── package.json                  # dependencies + scripts
    ├── craco.config.js               # build config
    ├── tailwind.config.js            # styling config
    ├── postcss.config.js             # CSS pipeline
    ├── components.json               # UI component config
    ├── jsconfig.json                 # path aliases (@/…)
    ├── .env                          # backend URL
    ├── public/
    │   └── index.html                # HTML shell
    └── src/
        ├── index.js                  # entry point
        ├── App.js                    # routes + top-level layout
        ├── index.css                 # global styles
        │
        ├── pages/                    # one file per screen
        │   ├── WorkflowsPage.jsx     # workflow list / dashboard
        │   ├── EditorPage.jsx        # the canvas workspace
        │   └── SharedView.jsx        # public read-only view
        │
        ├── features/                 # grouped by what the user is doing
        │   ├── canvas/               # the node boxes, their ports, the edges
        │   ├── palette/              # the draggable list of node types
        │   ├── inspector/            # the selected node's settings form
        │   ├── execution/            # run logs, run history, approval banner
        │   └── workflows/            # workflow list screen pieces (e.g. create dialog)
        │
        ├── components/               # shared UI building blocks
        │   ├── layout/               # top toolbar, shells
        │   └── ui/                   # primitives (button · input · select · dialog …)
        │
        ├── store/                    # flowStore (graph + run state) · themeStore
        ├── services/                 # api.js — all backend calls (REST + live stream)
        ├── lib/                      # node styling/ports · config-field helpers · utils
        ├── hooks/                    # reusable React hooks (e.g. toasts)
        ├── constants/                # shared constants (e.g. test ids)
        └── assets/                   # icons, images
```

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
    ROUTERS["Feature routes<br/>workflows · executions · nodes · sharing"]:::api
    VALID["workflows/validator"]:::svc
    ORCH["executions/engine<br/>Orchestrator"]:::eng
    ENGINE["engine internals<br/>Planner · Expressions · Providers"]:::eng
    RT["nodes/…/handlers<br/>the code each node runs"]:::svc
    DEFS["nodes registry<br/>node definitions"]:::svc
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

1. The **user** works in the React SPA in the browser; the **Pages** (`WorkflowsPage`, `EditorPage`) render the UI.
2. The **React Flow canvas** reads and writes the graph (nodes + edges) to the **Zustand store** (`flowStore`) — the single source of truth on the client.
3. When the user saves, validates, or runs, the app calls **`services/api.js`**, which sends **REST** requests to the FastAPI **feature routes** under `/api`.
4. The routes do CRUD against **MongoDB**, run the **validator** (`workflows/validator.py`) for structural checks, and on "run" hand off to the **Orchestrator** (`executions/engine/orchestrator.py`).
5. The **Orchestrator** drives the **execution engine** (Planner → Expressions → Providers → Executors), which reads each node's metadata from the **node registry** and dispatches the work to that node's **handler** (`nodes/<category>/handlers.py`).
6. **AI nodes** call **AWS Bedrock** (Claude / Nova); every other node runs in-process.
7. As it runs, the Orchestrator persists `node_outputs`, `node_status`, and `logs` to **MongoDB**, and the routers stream those updates back to the browser over **SSE** — so the canvas shows live status without polling.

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

1. The user clicks **Run**; the frontend first **saves** the current graph (`PUT /workflows/:id`).
2. It calls **validate** (`POST /workflows/:id/validate`); the backend returns any structural issues (missing Start/End, dangling edges, cycles).
3. If valid, the frontend calls **execute** (`POST /execute/:id`). The backend inserts an **execution** document (`status=pending`) and returns its `execution_id`.
4. The backend launches `execute_workflow` as a **FastAPI BackgroundTask**, so the HTTP call returns immediately (the run happens in the background).
5. The frontend opens an **SSE** connection (`GET /executions/:id/stream`) to receive live updates.
6. The Orchestrator runs the graph in **waves**: each tick it picks every **ready** node (all predecessors finished *and* its incoming edge was actually selected) and runs the whole wave **in parallel** via `asyncio.gather`; AI nodes call **Bedrock**.
7. After each wave it writes `node_outputs` + `node_status` and appends `logs` to the execution doc; the **SSE** stream pushes those to the UI, so nodes light up and edges animate live.
8. When no nodes remain it sets `status=success`. If a node throws it sets `status=failed` (and marks everything downstream `skipped`); if it hits a **`human_approval`** node it sets `status=paused` and waits. The terminal event closes the SSE stream.

**Human-in-the-loop:** if the orchestrator reaches a `human_approval` node it sets the execution to `paused`
and returns. The UI shows an approval banner; `POST /executions/:id/approve|reject` resumes the run from saved
state.

### 1.3 Run / deployment model

The system is **local-first**. Backend runs via `uvicorn` on port **8001** (the frontend `.env` targets
`http://localhost:8001`); the frontend runs via the CRA/craco dev server on port **3000**; MongoDB is reachable at
`mongodb://localhost:27017`. A single `docker compose up` brings up **mongo + backend + frontend** together — the
host then only needs Docker Desktop, with all Python/Node/Mongo dependencies inside images. **AWS Bedrock is the
only external dependency** (credentials via env). For cloud deployment, each local piece maps to an AWS equivalent
(CloudFront + S3 for the frontend, ECS for the backend, DocumentDB/Atlas for the database, Secrets Manager,
EventBridge, CloudWatch).

---

## 2. Backend Architecture

FastAPI at the edge, feature modules beneath it (`workflows`, `executions`, `nodes`, `sharing`), and a small
self-contained **execution engine** (`executions/engine/`) that is the platform's core — a layered pipeline
driven entirely by metadata from the node registry.

### 2.1 Entry point & lifecycle

`app/main.py` builds the FastAPI app, mounts each feature's routes under `/api`, reads config + CORS from
`core/settings.py`, and on **startup** seeds the system:

1. **Seed node definitions** (`nodes/seed.py`) — writes the built-in node definitions to the database and
   **refreshes** their system-managed fields (name, icon, settings form, executor) on every start, so the catalog
   stays in sync as the node library grows.
2. **Normalise older records** — brings any earlier definition documents up to the current shape.
3. **Seed example workflows** (`workflows/examples.py`) — inserts a couple of sample workflows on first run.

A single MongoDB client lives in `core/db.py` and is imported wherever the database is needed.

### 2.2 HTTP API surface

| Method & path | Feature | Purpose |
|---|---|---|
| `GET /api/health` | app | Liveness check |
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
| `GET /api/nodes` | nodes | Node catalog for the palette |
| `GET/POST/PUT/DELETE /api/definitions` | nodes | Node definition records |
| `GET /api/shared/{token}` | sharing | Public read-only workflow |

### 2.3 Data model (MongoDB)

Three schemaless collections, each keyed by a string UUID `id` (not Mongo's `_id`):

- **`workflows`** — `{ id, name, description, nodes[], edges[], viewport, created_at, updated_at }`. A node is
  `{ id, type:"agentic", position, data:{ label, nodeType, config } }`; an edge is
  `{ id, source, target, sourceHandle?, targetHandle? }`.
- **`executions`** — live run state: `{ id, workflow_id, status, logs[], node_outputs{}, node_status{},
  variables{}, errors[], result, pending_node_id, approval_decision, started_at, finished_at, duration_ms }`.
  (`variables` = the run's variable store; `errors` = structured `{node_id, type, message, timestamp}`; `result` =
  the End node's held output.)
- **`definitions`** — the **Definition / Platform Object** registry (node types and any extensible object). Each
  carries display metadata, JSON `schema`, `ui_schema`, `validation`, `execution` (dispatch metadata), plus
  `ownership` / `permissions` / `metadata` sections.

### 2.4 Node definition system (the registry)

Node types are **data, not code**. Each category folder under `nodes/` declares its own definitions
(`definitions.py`) and the code that runs them (`handlers.py`); `nodes/seed.py` loads them all on startup:

| Category | Nodes |
|---|---|
| Workflow | **Start** (`trigger`) · **End** (`end`, holds the final result) |
| AI | **AI Agent** · **Prompt Template** · **Chat Model** · **Output Parser** |
| Variables | **Set Variable** · **Get Variable** · **Template** |
| Logic | **Condition** · **Loop** · **Merge** |
| Agents | **Email** · **CRM** · **Knowledge** · **Slack** |
| Utility | **Human Approval** |

Each definition has an `execution` block naming its executor — e.g. `{ kind: "handler", handler:
"run_chat_model" }` for handler-based nodes, or `{ kind: "set_variable" }` for executors that need the run
context. The frontend palette and settings forms are generated from these via `GET /api/nodes`, so **new node
types are mostly data — no frontend redeploy needed**.

### 2.5 Execution engine (layered runtime)

The engine separates *scheduling* from *per-node execution*. The layered call chain:

```
Orchestrator (executions/engine/orchestrator.py)
  └─ Planner.run_node(node, ctx)                   # resolve definition · select executor · validate
       ├─ Expressions.resolve(config, ctx)         # expand {{ns.path}} tokens
       │    └─ Provider.lookup(path, ctx)          # per-namespace value source
       └─ Executor.execute(ctx)                    # the actual work
```

```mermaid
flowchart TB
  ORCH["Orchestrator (orchestrator.py)<br/>ready-set wavefront · asyncio.gather<br/>pause / resume on human approval"]:::eng
  PLAN["Planner (planner.py)<br/>resolve definition · select executor · validate"]:::eng
  CTX["ExecutionContext (context.py)<br/>graph · node outputs · status · variables"]:::eng
  CE["Expressions (expressions.py)<br/>{{ ns.path }} substitution"]:::eng
  PROV["Providers<br/>workflow · node · execution · runtime · shared · var · input"]:::eng
  EXR["Executor registry (nodes/registry.py)<br/>handler · set_variable · get_variable · template · rest_call · mcp_tool"]:::eng
  RT["nodes/&lt;category&gt;/handlers.py<br/>the code each node runs"]:::svc
  DB[("MongoDB")]:::data
  LLM["AWS Bedrock (Claude · Nova)"]:::ext

  ORCH -->|run_node| PLAN
  PLAN --> CTX
  PLAN -->|resolve_value| CE
  CE --> PROV
  PROV -.->|read| CTX
  PLAN -->|select by execution.kind| EXR
  EXR -->|handler| RT
  RT -->|AI nodes| LLM
  ORCH <-->|persist status · outputs · logs| DB

  classDef eng  fill:#d1fae5,stroke:#059669,color:#0f172a;
  classDef svc  fill:#ccfbf1,stroke:#0d9488,color:#0f172a;
  classDef data fill:#e2e8f0,stroke:#475569,color:#0f172a;
  classDef ext  fill:#ffe4e6,stroke:#e11d48,color:#0f172a;
```

**How a single node runs, step by step:**

1. The **Orchestrator** picks the next ready node and calls the **Planner**'s `run_node(node, ctx)`, passing the shared **`ExecutionContext`** (`ctx`).
2. The **Planner** resolves the node's **Definition** (by its `nodeType`) to learn its settings schema and its `execution.kind`.
3. It derives the node's **input** from its predecessors' outputs, which are held in `ctx`.
4. It runs the node's **config through Expressions**: every `{{namespace.path}}` token is expanded by routing the namespace to its **Provider** (e.g. `var` → the run's variables, `input` → this node's input, `node` → another node's output).
5. It **validates** the resolved config against the Definition, then selects the **Executor** from the registry by `execution.kind`.
6. The **Executor runs**: `handler` calls that node's function in `nodes/<category>/handlers.py` (AI nodes → **Bedrock**); `set_variable` / `get_variable` / `template` read or write the run's variables directly on `ctx`.
7. The return value is stored as the node's **output** on `ctx` and persisted to **MongoDB**; the node's status becomes `success` (or `failed`, which propagates `skipped` to everything downstream).
8. Control returns to the Orchestrator, which repeats until no ready nodes remain.

The layers below make this possible:

- **Orchestrator (`orchestrator.py`)** — not a naive single-pass topological sort but an iterative **ready-set /
  wavefront** scheduler: each tick it finds every node whose predecessors are resolved and whose incoming edge
  was actually selected (respecting `condition` `true`/`false` routing), then runs the whole wave **in parallel**
  via `asyncio.gather`. On failure it records a **structured error**, marks every node below the failure `skipped`,
  and ends cleanly. Run/node states are canonical constants (`core/status.py`); variables persist after each node
  (durable across pause/resume); the End node's output is surfaced as the run's `result`.
- **Planner (`planner.py`)** — resolves a node's Definition, derives its input from predecessor outputs,
  runs config through Expressions, validates, selects the executor by `execution.kind`, and invokes it.
- **Expressions (`expressions.py`) + Providers** — expands `{{namespace.path}}` placeholders by routing each
  namespace to a Provider (`workflow`, `node`, `execution`, `runtime`, `shared`, `var`, `input`), with per-frame
  caching.
- **Executor registry (`nodes/registry.py`)** — a pluggable registry keyed by `execution.kind`. `handler`
  dispatches to that node's function in `nodes/<category>/handlers.py`; `set_variable`/`get_variable`/`template`
  are context-aware executors (they read/write the run's variables); `rest_call` and `mcp_tool` integrate external
  HTTP / MCP tools.
- **ExecutionContext (`context.py`)** — the single structured runtime object carrying the graph, per-node
  outputs/status, variables, metrics, and the current execution frame.

### 2.6 Node handlers & validation

- Each category folder holds its own handlers (`nodes/<category>/handlers.py`): **AI** nodes (AI Agent, Chat Model)
  call AWS Bedrock, while **Prompt Template** and **Output Parser** transform prompts and model output;
  **Workflow** holds Start/End; **Variables**, **Logic**, **Data**, **Tools** and **Human** each hold their own.
  A handler receives the resolved config plus the upstream node's output.
- `workflows/validator.py` performs **structural** validation: a workflow must have a Start, should have an End,
  must have no orphan nodes or dangling edges, and no cycles (detected via DFS). The Planner additionally validates
  each node's config against its Definition before the node runs.

---

## 3. Frontend Architecture

A React SPA whose **single source of truth for the graph is a Zustand store**. The palette, canvas, and config
panel are all **data-driven** from the backend node catalog. UI components never talk to each other directly —
they read from and write to the store, and only `api.js` bridges to the backend.

### 3.1 Structure & routing

`index.js` mounts `App.js`, which wires the router:

| Route | Page | Purpose |
|---|---|---|
| `/workflows` | `WorkflowsPage` | List / create / duplicate / delete workflows |
| `/workflows/:id` | `EditorPage` | The canvas workspace (main screen) |
| `/shared/:token` | `SharedView` | Public, read-only, locked-down canvas |

### 3.2 Component & data-flow map

```mermaid
flowchart TB
  IDX["index.js → App.js<br/>router"]:::client

  subgraph EDITOR["EditorPage — workspace"]
    TOP["layout/TopNav<br/>save · run · undo/redo · import/export · share"]:::ui
    PAL["palette/<br/>categorized · searchable · draggable"]:::ui
    RF["canvas/<br/>node boxes · ports · edges · minimap"]:::ui
    CFG["inspector/<br/>settings form from the node definition"]:::ui
    LOG["execution/LogsPanel<br/>live run logs"]:::ui
    HIST["execution/HistoryDrawer<br/>past runs"]:::ui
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

1. On mount, **`EditorPage`** calls `api.js` to load the workflow (`getWorkflow`) and the node catalog (`listAgents`), and stores both in the **`flowStore`** (`setGraph`, `setAgentsCatalog`).
2. The **`NodePalette`** lists catalog nodes grouped by category; starting a drag puts that node's catalog entry on the browser's `dataTransfer`.
3. Dropping on the **canvas** fires `onDrop`, which converts screen→flow coordinates via `screenToFlowPosition` and calls `flowStore.addNode` — building the node with default config from its `config_schema`.
4. Canvas edits (move, connect, select) go through React Flow callbacks (`onNodesChange`, `onConnect`, `onNodeClick`) straight into the **store** — components never mutate each other, they only read/write the store.
5. Selecting a node opens the **`ConfigPanel`**, whose form is generated from that node's `ui_schema`; edits write back with `updateNodeConfig` / `setNodeConfig`.
6. **`TopNav`** actions (save, validate, run) call `api.js`, which sends REST requests to the backend.
7. During a run, `api.js` opens an **`EventSource` (SSE)** and pushes `nodeStatus` + `logs` into the store — so nodes show status rings, edges animate, and the **`LogsPanel`** updates live until a terminal event closes the stream.

### 3.3 State management (`store/flowStore.js`)

The Zustand store owns: `nodes`, `edges`, `selectedNodeId`, `agentsCatalog`, `nodeStatus`, `logs`,
`executionStatus`, `executionId`, and `history`/`future` (undo/redo). It wraps React Flow's own
`applyNodeChanges` / `applyEdgeChanges` / `addEdge`. The persisted workflow JSON *is* the store's `nodes`/`edges`
arrays — there is no separate serialization step.

### 3.4 Canvas, nodes & drag-and-drop

- A single React Flow node type is registered — `{ agentic: AgenticNode }`. The semantic type lives in
  `data.nodeType`.
- **Drag-and-drop:** `NodePalette` puts the catalog entry on `dataTransfer` at `dragstart`; the canvas' `onDrop`
  converts screen→flow coordinates via `screenToFlowPosition` and calls `flowStore.addNode`, which builds the
  node with defaults from its `config_schema`.
- **Connecting:** dragging between handles fires `onConnect`, adding a `smoothstep` edge.
- **Dynamic ports:** `AgenticNode` renders its input/output handles from the Definition's `inputs`/`outputs`
  (`lib/nodeStyles.js` → `resolvePorts`). Ports can be a count *or* named descriptors — e.g. `condition` declares
  labelled `true`/`false` outputs generically, with no per-node special-case in the component.

### 3.5 Node configuration (`features/inspector/`)

Selecting a node opens the inspector, which **generates a form from that node's `ui_schema`** — supported field
types are `text`, `textarea`, `number`, `select`, `boolean`, `json`, and `credential` (plus a raw JSON preview
tab). It also does **client-side validation** (required markers, numeric min/max, JSON checks, a NaN guard) and
**conditional fields** (`show_if`, e.g. Start's payload only shows for non-manual modes) via `lib/configFields.js`.

### 3.6 API integration & live execution (`services/api.js`)

`api.js` is a thin axios client for every REST endpoint, plus a `streamExecutionUrl` helper. Execution status is
**streamed, not polled**: once a run starts, `EditorPage` opens a browser `EventSource` on
`/executions/:id/stream`; each SSE message updates `nodeStatus` and `logs` in the store, so nodes light up and
edges animate live until a terminal (`success`/`failed`) event closes the stream. The human-approval banner is
driven by the `paused` + `pending_node_id` fields on those same messages.
