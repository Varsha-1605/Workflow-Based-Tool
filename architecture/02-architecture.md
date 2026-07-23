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

```
Workflow-Based-Tool/
├── README.md                         # what the project is + how to run it
├── docker-compose.yml                # brings up database + backend + frontend together
├── .gitignore
│
├── backend/
│   ├── run.py                        # starts the API server
│   ├── requirements.txt              # Python dependencies
│   ├── pytest.ini                    # test config
│   ├── Dockerfile                    # container image for the API
│   ├── .env                          # real config values (never committed)
│   ├── .env.example                  # template listing every required setting
│   ├── README.md                     # backend setup notes
│   ├── tests/                        # tests, mirroring the app/ folders
│   │
│   └── app/
│       ├── main.py                   # builds the app: mounts feature routes, CORS, startup seeding
│       ├── routes.py                 # public read-only share links
│       ├── service.py                # share-link logic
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
│           ├── routes.py             # node catalog served to the palette
│           ├── registry.py           # executor registry (node kind → code that runs it)
│           ├── builder.py            # helper that builds a node definition
│           ├── seed.py               # loads / refreshes all node definitions on startup
│           ├── NODE_CONTRACT.md      # how to add a node (definition + handler + settings form)
│           ├── workflow/             # Start · End
│           │   ├── definitions.py    #   what the node IS (name, icon, settings form)
│           │   └── handlers.py       #   what the node DOES (the code that runs)
│           ├── ai/                   # Chat Model · Prompt Template · AI Agent · Output Parser
│           ├── variables/            # Set Variable · Get Variable · Template
│           ├── logic/                # If · Switch · Loop · Merge
│           ├── data/                 # JSON · Read File · Write File
│           ├── tools/                # HTTP Request · MCP Tool · Code
│           └── human/                # Human Approval
│                                    #   (every category folder has definitions.py + handlers.py)
│
└── frontend/
    ├── package.json                  # dependencies + scripts
    ├── craco.config.js               # build config
    ├── tailwind.config.js            # styling config
    ├── postcss.config.js             # CSS pipeline
    ├── components.json               # UI component config
    ├── jsconfig.json                 # path aliases (@/…)
    ├── Dockerfile                    # container image for the web app
    ├── .env                          # real config (backend URL) — never committed
    ├── .env.example                  # template listing every required setting
    ├── README.md                     # frontend setup notes
    ├── plugins/                      # build-time plugins (e.g. dev health check)
    ├── public/
    │   └── index.html                # HTML shell
    └── src/
        ├── index.js                  # entry point
        ├── App.js                    # routes + top-level layout
        ├── index.css                 # global styles
        ├── App.css                   # app-level styles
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

1. The **user** builds the workflow in the browser — dragging nodes onto the canvas and connecting them.
2. The canvas keeps everything in **one shared store** — the single place the frontend holds the workflow.
3. Saving, validating or running sends a request to the **backend**.
4. The backend **stores** workflows in the database, **checks** them before a run, and hands the run to the **orchestrator**.
5. The **orchestrator** works through the graph — for each node it looks up what that node is and calls the code that runs it.
6. **AI nodes** call **AWS Bedrock**; every other node runs on the server itself.
7. Results and logs are **saved as the run goes** and streamed straight back to the browser, so the canvas updates live.

### 1.2 End-to-end flow — running a workflow

```mermaid
sequenceDiagram
  participant U as User
  participant FE as Frontend
  participant BE as Backend
  participant DB as MongoDB

  U->>FE: Click "Run"
  FE->>BE: Save the workflow
  FE->>BE: Validate it
  BE-->>FE: OK (or a list of issues)
  FE->>BE: Start the run
  BE-->>FE: Run id
  FE->>BE: Open the live stream

  loop until the workflow finishes
    BE->>BE: Run the next ready nodes (in parallel)
    BE->>DB: Save their outputs + status
    BE-->>FE: Live update — status + logs
  end

  BE-->>FE: Finished: success / failed / paused
```

**How it works, step by step:**

1. The user clicks **Run** — the frontend saves the workflow first.
2. The backend checks it can run: has a Start and an End, no broken links, no loops.
3. If it's fine, the frontend asks the backend to start the run; the backend creates a run record and returns its id.
4. The run happens in the background, so the browser isn't left waiting.
5. The frontend opens a **live stream** to follow along.
6. The backend repeatedly picks every node that's **ready** and runs those together; AI nodes call **AWS Bedrock**.
7. After each round it saves the results and pushes them to the screen — nodes light up and edges animate.
8. The run ends as **success**, **failed** (everything after the failure is skipped), or **paused** (waiting for a person to approve), and the stream closes.

### 1.3 Run / deployment model

The system is **local-first** — it runs entirely on one machine, and moves to the cloud unchanged.

- **Local:** backend on port **8001**, frontend on port **3000**, database on **27017**.
- **Local, one command:** `docker compose up` starts the database, backend and frontend together.
- **Production:** frontend as static hosting, backend as a container, managed database.
- **Only external dependency:** AWS Bedrock — credentials come from config.

---

## 2. Backend Architecture

FastAPI at the edge, feature modules beneath it (`workflows`, `executions`, `nodes`, `sharing`), and a small
self-contained **execution engine** (`executions/engine/`) that is the platform's core — a layered pipeline
driven entirely by metadata from the node registry.

### 2.1 Entry point & lifecycle

What happens when the backend starts:

1. **Build the app** — read the config and wire up each feature's routes under `/api`.
2. **Connect to the database** — one shared connection, used everywhere.
3. **Load the node library** — write every built-in node to the database, refreshing it on each start so the catalog always matches the code.
4. **Add example workflows** — a couple of samples, on the very first run only.
5. **Ready** — the API starts serving requests.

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

Three collections, each record identified by its own unique id:

1. **Workflows** — what the user built: the nodes, their settings, how they're connected, and where they sit on the canvas.
2. **Runs** — one record per execution: its status, each node's output and status, the variables, any errors, and the final result.
3. **Node definitions** — the node library: each node's name, icon, settings form, and which code runs it.

### 2.4 Node definition system (the registry)

Node types are **data, not code**. Each category folder under `nodes/` declares its own definitions
(`definitions.py`) and the code that runs them (`handlers.py`); `nodes/seed.py` loads them all on startup:

| Category | Nodes |
|---|---|
| Workflow | **Start** · **End** (holds the final result) |
| AI | **Chat Model** · **Prompt Template** · **AI Agent** · **Output Parser** |
| Variables | **Set Variable** · **Get Variable** · **Template** |
| Logic | **If** · **Switch** · **Loop** · **Merge** |
| Data | **JSON** · **Read File** · **Write File** |
| Tools | **HTTP Request** · **MCP Tool** · **Code** |
| Human | **Human Approval** |

Every definition also names **which code should run it** — either a handler in its own category, or one of the
built-in executors (for example the one that reads and writes the run's variables). The palette and the settings
forms are generated from these definitions, so **a new node type is mostly data — no frontend change needed**.

### 2.5 Execution engine (layered runtime)

The engine separates *scheduling* from *per-node execution*.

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

1. The **Orchestrator** picks the next node that's ready to run.
2. It looks up **what that node is** — its settings and which code should run it.
3. It collects the node's **input** from the nodes that ran before it.
4. It fills in the node's settings, replacing any **placeholders** with real values (a variable, the input, another node's output).
5. It **checks the settings are valid**, then picks the right code to run.
6. The node **runs** — AI nodes call **AWS Bedrock**, variable nodes read or write the run's values.
7. The result is **saved** as that node's output, and the node is marked **success** (or **failed**, which skips everything after it).
8. Control returns to the Orchestrator, which repeats until no nodes are left.

The layers below make this possible:

- **Orchestrator** — decides what runs and when. Each round it takes every node whose inputs are ready and runs
  them together. If one fails, it records the error, skips everything after it, and ends the run cleanly.
- **Planner** — prepares one node: looks up what it is, gathers its input, fills in its settings, and hands it to
  the right code.
- **Placeholders + providers** — replace `{{ ... }}` in a node's settings with real values, taken from the run's
  variables, the node's input, or another node's output.
- **Executor registry** — maps a node's kind to the code that runs it, so new kinds plug in without touching the engine.
- **Run context** — the one object carried through a run: every node's output and status, plus the variables.

### 2.6 Node handlers & validation

- **Handlers** — every node category keeps its own code: AI nodes call AWS Bedrock, variable nodes read and write
  the run's values, logic nodes decide the path, and so on. Each one receives its settings plus the previous
  node's output, and returns a result.
- **Two checks before anything runs** — the whole workflow is checked first (has a Start and an End, nothing left
  unconnected, no loops), then each node's settings are checked just before that node runs.

---

## 3. Frontend Architecture

Three rules shape the whole frontend:

- Every part of the screen reads and writes **one shared store** — components never talk to each other directly.
- **One API client** is the only thing that talks to the backend.
- The palette, the node boxes and the settings form are all **built from what the backend sends**, so new node
  types appear on their own.

### 3.1 Screens

| Route | Screen | Purpose |
|---|---|---|
| `/workflows` | Workflow list | create · open · duplicate · delete |
| `/workflows/:id` | Editor | the canvas workspace — the main screen |
| `/shared/:token` | Shared view | public, read-only canvas |

### 3.2 Component & data-flow map

```mermaid
flowchart TB
  subgraph UI["Editor screen"]
    TOP["Toolbar"]:::ui
    PAL["Palette"]:::ui
    CANVAS["Canvas"]:::ui
    INSP["Inspector"]:::ui
    LOGS["Logs &amp; history"]:::ui
  end

  STORE["Store — the single source of truth<br/>nodes · edges · run status · logs"]:::store
  API["api.js — the only bridge to the backend"]:::client
  BE["Backend /api"]:::api

  UI <-->|read / write| STORE
  STORE <--> API
  API <-->|REST + live stream| BE

  classDef ui     fill:#e0f2fe,stroke:#0284c7,color:#0f172a;
  classDef store  fill:#fef3c7,stroke:#d97706,color:#0f172a;
  classDef client fill:#eef2ff,stroke:#4f46e5,color:#0f172a;
  classDef api    fill:#ede9fe,stroke:#7c3aed,color:#0f172a;
```

**How it works, step by step:**

1. Opening the editor loads the **workflow** and the **list of available nodes**, and puts both in the store.
2. The **palette** shows those nodes, grouped by category.
3. Dragging one onto the **canvas** creates it, with its default settings already filled in.
4. Moving, connecting or selecting nodes updates the **store** — nothing is kept anywhere else.
5. Selecting a node opens its **settings form**; every edit goes straight back to the store.
6. **Save, validate and run** go through the API client to the backend.
7. During a run, **live updates** flow back in — nodes light up, edges animate, and the log panel fills.

### 3.3 The store

The store holds everything the editor needs:

- the **nodes and edges**, and which node is selected
- the **list of available node types**
- the **live run status and logs**
- the **undo / redo** history

What gets saved to the backend *is* the store's nodes and edges — there is no separate conversion step.

### 3.4 Canvas, nodes & drag-and-drop

- **One node component** draws every node — what makes them look and behave differently is the node type it's given.
- **Drag and drop** — dragging from the palette onto the canvas creates the node with its default settings.
- **Connecting** — dragging from one node's port to another's draws the link between them.
- **Ports come from the node's own definition** — a node can have several inputs or outputs, and a branch node
  shows labelled `true` / `false` outputs, with no special code per node type.

### 3.5 Node settings

Selecting a node opens its settings form, **built from that node's definition**:

- Fields can be text, number, dropdown, checkbox, JSON, or a reference to a stored secret.
- Entries are checked as they're typed — required fields, number ranges, valid JSON.
- Fields that don't apply to the current choice are hidden automatically.

### 3.6 Talking to the backend & live updates

- **One API client** makes every backend call.
- Run progress is **streamed, not polled** — the editor opens a live connection when a run starts.
- Each update marks nodes as running, succeeded or failed, and adds to the log panel, until the run ends.
- The same updates raise the **approval banner** when a run pauses for a person.
