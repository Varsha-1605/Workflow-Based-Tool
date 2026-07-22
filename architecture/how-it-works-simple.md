# How It Works — In Simple Words

This guide explains the whole app in plain language. No technical background needed.
Think of the app like a **factory assembly line that you design yourself** by dragging boxes and
connecting them with arrows.

---

## The big picture (what the app is)

- It's a tool where you **build workflows by dragging boxes (called "nodes") onto a canvas and connecting them with lines.**
- Each box does one job — for example: "read an email", "look up a customer", "ask an AI a question", "send a Slack message".
- You connect the boxes in order. Then you press **Run**, and the app does each job one after another (or several at once), passing the result of one box into the next.
- You watch it happen live: boxes light up as they finish, and a log shows what happened.

Simple analogy: it's like **building with LEGO** — each brick (node) does something, you snap them together, and the finished model (workflow) does a useful task.

---

## The three main parts

Every app like this has three parts. Here they are in simple terms:

1. **Frontend** — the screen you see and click (the drawing board / canvas). Runs in your web browser.
2. **Backend** — the "brain" behind the scenes that actually does the work. Runs on a server (or your computer).
3. **Database** — the "memory" that saves your workflows and results so nothing is lost.

Plus one outside helper:

4. **AI service** — when a box needs to "think" (write text, answer a question), it asks an AI. Today that's a placeholder; soon it will be **Amazon's AI (Bedrock)**.

---

## 1. End-to-End — how the whole thing works, step by step

This is the full journey from you clicking, to seeing a result.

1. **You open the app** in your web browser. You see a list of your workflows.
2. **You open or create a workflow.** A canvas (drawing board) appears with a menu of boxes on the left.
3. **You drag boxes onto the canvas** and **draw lines** between them to set the order.
4. **You click a box to set it up** — for example, type which Slack channel to post to. A settings panel opens on the right.
5. **You press "Run".**
6. The screen first **saves your workflow** (so it's not lost) and **checks it for mistakes** (e.g., "you forgot a starting box").
7. If it's fine, the screen **tells the backend (the brain): "please run this."**
8. The **backend starts doing the boxes in order.** Where boxes don't depend on each other, it does them **at the same time** to be faster.
9. **Each box's result is passed to the next box.** For example, the "look up customer" box's answer flows into the "write a reply" box.
10. As each box finishes, the backend **saves the result and sends a live update** back to your screen.
11. **You watch it live** — boxes turn green when done, red if they fail, and a log lists each step.
12. When every box is done, the workflow is **marked finished**, and all results are saved in the database.

**Special case — asking a human:** if a box is a "Human Approval" box, the app **pauses** and shows an
**Approve / Reject** button. Nothing continues until you click. When you approve, it **picks up right where it left off.**

---

## 2. Backend — how it works (nodes, registration, MongoDB)

The backend is a **FastAPI** app (a Python web server) with **MongoDB** as its only database. Here's the real
machinery, kept short — with the technical terms named and where MongoDB fits made explicit.

### Where MongoDB is used — three collections

Everything the backend stores lives in three MongoDB collections:

| Collection | Holds | Written when | Read when |
|---|---|---|---|
| `definitions` | **Node types** — every box the app knows | once at startup (seeding) | building the palette · every time a node runs |
| `workflows` | **Saved graphs** — your nodes + edges | you save or import a workflow | you open a workflow · when a run starts |
| `executions` | **Live run state** — status, logs, each node's output | continuously *during* a run | the live stream to your screen |

### How nodes get registered (at startup)

1. When the backend boots, `server.py` runs `seed_definitions()`.
2. It inserts each node type into the **`definitions`** collection as a **Definition** (a.k.a. **Platform Object**):
   a plain description — its name, its settings-form (`ui_schema`), and **how to run it** (`execution.kind` + a
   handler name).
3. That collection *is* the registry. Adding a new node type later = inserting one more Definition (data) — **no
   code rebuild**. The frontend reads them via `GET /api/agents` to fill its menu.

### How a single node works (at run time)

A node on the canvas is just data: `{ nodeType, config }`. To actually run it, the **ExecutionPlanner**
(`planner.py`) does five things:

1. **Look up its Definition** in the `definitions` collection — *what kind of node is this, and how is it run?*
2. **Gather its input** — the outputs of the nodes feeding into it.
3. **Fill in variables** — the **ContextEngine** replaces `{{ ... }}` in the settings using **Providers**
   (`node`, `input`, `workflow`, and later `secret`).
4. **Pick the Executor** from the **Executor Registry** by the Definition's `execution.kind`:
   `python_builtin` (a Python handler in `agents_runtime.py`) · `llm_template` (calls **AWS Bedrock**) ·
   `rest_call` (HTTP) · `mcp_tool` (MCP tool).
5. **Run it** and return the result.

> A node = **its Definition** (the description) **+ an Executor** (how it runs). New behavior is added by
> registering new Definitions and/or Executors — the engine itself never changes.

### How a full workflow runs (request → result)

1. **Trigger.** Your screen calls `POST /api/execute/{id}`; the **executions router** handles it.
2. **Create the run.** It inserts an **execution document** into `executions` (`status: pending`) and returns an
   `execution_id` immediately — the run then happens in the background (a FastAPI **BackgroundTask** on `asyncio`).
3. **Load & validate.** The **WorkflowOrchestrator** (`executor.py`) reads the graph from `workflows`, then
   `validate_workflow()` checks for a Start node, orphan nodes, and cycles.
4. **Build the ExecutionContext** — one object holding the graph, every node's output and status, and variables.
5. **Run in waves.** A **ready-set scheduler** finds every node whose inputs are ready and runs them **at once**
   (`asyncio.gather`); each node goes through the Planner steps above. `If`-branches route; unused branches are
   marked `skipped`.
6. **Save as it goes.** After each node, its output and status are written to the `executions` document
   (`$set node_outputs.<id>` / `node_status.<id>`) and log lines are appended (`$push logs`).
7. **Repeat** until no node is left. Any error → run marked `failed`, dependents `skipped`.
8. **Human approval** — set `status: paused` and stop; `POST /executions/{id}/approve|reject` resumes from the
   saved state.

### How it reaches the frontend

Your screen keeps an **SSE (Server-Sent Events)** connection open to `GET /api/executions/{id}/stream`. That
endpoint watches the `executions` document and **pushes** each change (new log, new status) down the stream until
the run ends — so the screen updates live without asking again.

---

## 3. Frontend — how the screen works, technically (in simple terms)

The frontend is a **React** single-page app (SPA = one page that swaps its content instead of reloading). Real
pieces, real flow — terms glossed as we go.

### The building blocks

- **React Router** (`App.js`) maps URLs to pages: `/workflows` (list), `/workflows/:id` (the **EditorPage** —
  the canvas), `/shared/:token` (read-only view).
- **Zustand store** (`store/flowStore.js`) — the **single source of truth** on the screen. It holds `nodes`,
  `edges`, the selected node, `nodeStatus`, `logs`, and undo/redo history. (Zustand = a small state-manager;
  "single source of truth" = one shared memory every component reads/writes, so they never talk to each other
  directly.)
- **React Flow** (`reactflow`) — the canvas library that draws nodes, edges, connection dots ("handles"),
  minimap, and zoom/pan.
- **`services/api.js`** — the one place that talks to the backend (`axios` for requests, `EventSource` for the
  live stream).

### Step-by-step — building and running a workflow

1. **The editor mounts.** `EditorPage` runs a `useEffect` (code that fires when the page loads) calling two
   endpoints in parallel: `GET /api/workflows/:id` (your saved graph) and `GET /api/agents` (the node catalog from
   the backend's Definition Registry). Results go into the store via `setGraph()` and `setAgentsCatalog()`.
2. **The palette renders from data.** `NodePalette` reads the catalog from the store and lists draggable node
   types (grouped, searchable) — nothing is hardcoded, so new node types appear automatically.
3. **Drag-and-drop creates a node.** On drag start, `NodePalette` puts the node's catalog entry onto the
   browser's `dataTransfer` (the drag payload). On drop, `EditorPage`'s `onDrop` converts the mouse position to
   canvas coordinates with React Flow's `screenToFlowPosition`, then calls the store's `addNode()` — which builds
   the node with default settings from its `config_schema`.
4. **Connecting nodes.** Dragging from one node's handle (dot) to another fires React Flow's `onConnect`; the
   store adds an edge (`addEdge`). Moving/deleting goes through `onNodesChange` / `onEdgesChange`.
5. **Configuring a node.** Clicking a node sets `selectedNodeId`. The **ConfigPanel** reads that node plus its
   Definition's `ui_schema` and **auto-generates a settings form** (text / number / select / textarea fields).
   Editing a field calls `updateNodeConfig()`, updating the store.
6. **One store keeps everything in sync.** Because the canvas, ConfigPanel, and live status all read the same
   store, a change in one place shows up everywhere instantly. Structural edits also push onto the undo/redo stack.
7. **Pressing Run.** `handleRun` runs three calls in order: `api.updateWorkflow` (**PUT** — save the graph), then
   `api.validate`, then `api.startExecution` (**POST**), which returns an `execution_id` saved to the store.
8. **Opening the live stream.** A `useEffect` notices the new `execution_id` and opens an **`EventSource`** (the
   browser's SSE client) to `/api/executions/:id/stream`. Each incoming message is JSON containing `node_status`
   and `logs`; the handler calls `setNodeStatus()` and `setLogs()`.
9. **The screen repaints live.** Because those live in the store, React re-renders: each **AgenticNode** shows a
   colored status ring, edges between a finished node and a running one animate (a `styledEdges` calculation marks
   them `animated`), and the **LogsPanel** fills in — all with no page refresh.
10. **Finishing.** When a message says `success` or `failed`, the handler closes the `EventSource` and shows a
    toast. If a message says `paused` with a `pending_node_id`, the approval banner appears — its Approve/Reject
    buttons call the approve/reject endpoints.

### The two ways the screen talks to the backend

- **Request / response** (`axios`) — save, load, validate, start a run: send a request, get one reply. Like
  sending a letter.
- **Server-Sent Events** (`EventSource`) — one long-lived, one-way stream the backend pushes live run updates
  into. Like keeping a phone line open while the backend says "this node just finished."

---

## Where everything runs (in simple terms)

- The **screen (frontend)** runs in your **web browser**.
- The **brain (backend)** runs as a program on a **server or your own computer**.
- The **memory (database, MongoDB)** runs alongside the backend and stores everything.
- The **AI (Bedrock)** lives on **Amazon's cloud** — the only outside service used.

**Easy way to run it all:** with **Docker Desktop**, you can start the whole thing with **one command**, and
your computer only needs Docker installed — it takes care of the database, the backend, and the screen for you.

---

## One-line summary

> You **draw** a workflow of connected boxes on a screen, press **Run**, the **backend** does each box's job in
> the right order (passing results along and calling AI when needed), the **database** saves everything, and you
> **watch it happen live**.
