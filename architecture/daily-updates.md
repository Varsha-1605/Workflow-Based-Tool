# Daily Updates — Agentic Workflow Builder

*A day-by-day work log for building the whole system from scratch, in order.
Each row is one realistic day of work. Weekends are skipped. Dates/scope are estimates and may shift.*

**Companion docs:** [`02-implementation-plan.md`](./02-implementation-plan.md) (full build order) ·
[`architecture.md`](./architecture.md) (system design).

**Tags:** `[BE]` backend · `[FE]` frontend · `[Both]` both.

**Milestone:** ★ **First Functional MVP — 24/08/2026** (a real AI workflow built and run entirely in the UI).

---

## Week 1 — Backend foundation

| Date | Day | Deliverable |
|------|-----|-------------|
| 21/07/2026 | Tue | `[BE]` Project setup — create the FastAPI app, `requirements.txt`, and a `server.py` that starts with `uvicorn`. |
| 22/07/2026 | Wed | `[BE]` Connect to MongoDB (one shared client) + central configuration read from `.env`. |
| 23/07/2026 | Thu | `[BE]` Define the data models (Workflow, Node, Edge, Execution, Definition). |
| 24/07/2026 | Fri | `[BE]` Node registry — a "catalog" of node types (name, icon, colour, settings form); seed built-in nodes on startup. |

## Week 2 — APIs + frontend skeleton

| Date | Day | Deliverable |
|------|-----|-------------|
| 27/07/2026 | Mon | `[BE]` Workflow APIs — create / read / update / delete / duplicate; import & export as JSON. |
| 28/07/2026 | Tue | `[FE]` Project setup — React app, routing, base layout (top bar + main area) + API service layer. |
| 29/07/2026 | Wed | `[FE]` Central state store (nodes, edges, selection, undo/redo) + the canvas (pan/zoom, grid, minimap). |
| 30/07/2026 | Thu | `[FE]` Node component (how a node looks) + node palette (draggable list, grouped by category). |
| 31/07/2026 | Fri | `[FE]` Drag a node onto the canvas to create it + connect nodes with edges. |

## Week 3 — Editor + execution engine

| Date | Day | Deliverable |
|------|-----|-------------|
| 03/08/2026 | Mon | `[FE]` Settings panel for the selected node + save / load / import / export + undo/redo. |
| 04/08/2026 | Tue | `[BE]` Validation (has Start, has End, valid edges, no loops) + execution engine skeleton (run in order). |
| 05/08/2026 | Wed | `[BE]` Execution engine — run independent branches in parallel + branch (true/false) routing. |
| 06/08/2026 | Thu | `[BE]` Node runtime — pluggable handlers so new node types slot in; built-in handlers. |
| 07/08/2026 | Fri | `[BE]` Run states (`pending → running → success / failed / skipped`) + error handling (skip downstream, clear errors). |

## Week 4 — Live runs + AI

| Date | Day | Deliverable |
|------|-----|-------------|
| 10/08/2026 | Mon | `[Both]` Live execution stream (SSE) + show node status and logs live in the UI. |
| 11/08/2026 | Tue | `[Both]` Pause / resume for a human decision (approval) + Approve / Reject banner. |
| 12/08/2026 | Wed | `[BE]` Variables — store values mid-run, read them later, keep across pause/resume. |
| 13/08/2026 | Thu | `[BE]` AI integration — the AI node calls a real model via AWS Bedrock (Claude + Amazon Nova). |
| 14/08/2026 | Fri | `[BE]` Start / End nodes (End holds the final result) + node contract docs. |

## Week 5 — Canvas polish + first real nodes

| Date | Day | Deliverable |
|------|-----|-------------|
| 17/08/2026 | Mon | `[FE]` Dynamic ports — draw inputs/outputs from each node's definition (many ports, labelled true/false). |
| 18/08/2026 | Tue | `[FE]` Settings field types (text, number, dropdown, checkbox, JSON, secret) + validation + show/hide fields. |
| 19/08/2026 | Wed | `[FE]` Centralised node styling (icon/colour from the definition) + palette groups. |
| 20/08/2026 | Thu | `[BE]` Variable nodes — Set / Get Variable + Template (fill variables into text/JSON). |
| 21/08/2026 | Fri | `[BE]` AI nodes — Prompt Template + Chat Model (Bedrock). |

## Week 6 — MVP + Data/Logic

| Date | Day | Deliverable |
|------|-----|-------------|
| 24/08/2026 | Mon | **★ First Functional MVP** — wire *Start → Set Variable → Prompt → Chat Model → Output Parser → End*; build, save, reload, run end-to-end. |
| 25/08/2026 | Tue | `[BE]` Data — JSON node (parse / build). |
| 26/08/2026 | Wed | `[BE]` Data — Read File + Write File nodes. |
| 27/08/2026 | Thu | `[BE]` Logic — If node with a safe expression evaluator; true/false routing. |
| 28/08/2026 | Fri | `[BE]` Logic — Loop node (repeat a set of nodes per item). |

## Week 7 — Logic + Tools

| Date | Day | Deliverable |
|------|-----|-------------|
| 31/08/2026 | Mon | `[BE]` Logic — Switch, Merge, Parallel, Filter nodes. |
| 01/09/2026 | Tue | `[BE]` Logic — Retry, Error Handler, Wait / Delay helpers. |
| 02/09/2026 | Wed | `[BE]` Tools — HTTP Request node (real authenticated API calls). |
| 03/09/2026 | Thu | `[BE]` Tools — MCP Tool node (connect to an MCP server, call a tool). |
| 04/09/2026 | Fri | `[BE]` Tools — Code node (sandboxed Python) + a reusable Tool the AI Agent can call. |

## Week 8 — Database + Knowledge/RAG

| Date | Day | Deliverable |
|------|-----|-------------|
| 07/09/2026 | Mon | `[BE]` Database — Query + Insert nodes. |
| 08/09/2026 | Tue | `[BE]` Database — Update + Delete nodes; test a full read/write round-trip. |
| 09/09/2026 | Wed | `[BE]` RAG — Text Splitter + Embeddings nodes (Bedrock Titan). |
| 10/09/2026 | Thu | `[BE]` RAG — Vector Store node (store + search embeddings). |
| 11/09/2026 | Fri | `[BE]` RAG — Retriever + Knowledge Base; test File → split → embed → store → retrieve. |

## Week 9 — Validation, Secrets, Triggers

| Date | Day | Deliverable |
|------|-----|-------------|
| 14/09/2026 | Mon | `[BE]` Config validation — check each node's settings against its schema before a run; clear messages. |
| 15/09/2026 | Tue | `[BE]` Secrets — credential type + `{{secret.x}}` resolver (read from environment at run time). |
| 16/09/2026 | Wed | `[FE]` Secrets — credential picker in the settings panel; keep API keys out of saved workflows. |
| 17/09/2026 | Thu | `[BE]` Triggers — webhook endpoint that starts a workflow + a Webhook Response node. |
| 18/09/2026 | Fri | `[Both]` Triggers — test: an external POST starts a run and receives a response. |

## Week 10 — Scheduling + Auth

| Date | Day | Deliverable |
|------|-----|-------------|
| 21/09/2026 | Mon | `[BE]` Scheduling — in-process scheduler; schedules stored in the database and reloaded on startup. |
| 22/09/2026 | Tue | `[BE]` Scheduling — a workflow set to "every hour" runs on its own; test. |
| 23/09/2026 | Wed | `[BE]` Authentication — login endpoint + token verification; protect the API. |
| 24/09/2026 | Thu | `[FE]` Authentication — login screen + token on requests; lock down CORS. |
| 25/09/2026 | Fri | `[Both]` Monitoring — structured logs to a rotating file; start the run-history page. |

## Week 11 — Monitoring + Deployment

| Date | Day | Deliverable |
|------|-----|-------------|
| 28/09/2026 | Mon | `[Both]` Monitoring — finish history page (filter / reopen / highlight failures) + a local test + lint check. |
| 29/09/2026 | Tue | `[Both]` Packaging — Dockerfiles + docker-compose (database + backend + frontend); one-command local run. |
| 30/09/2026 | Wed | `[Both]` Packaging — environment configs, build the images, smoke-test the full container stack. |
| 01/10/2026 | Thu | `[Both]` AWS deployment — frontend hosting (S3 + CloudFront) and backend container setup. |
| 02/10/2026 | Fri | `[Both]` AWS deployment — managed database + secrets, connect everything, live end-to-end test. |

---

## How to use this log

- Each row is a realistic one-day target — copy it into your daily standup / status update.
- If a task runs long, split it across two days; if it lands early, pull the next one forward.
- Headline for stakeholders: **First Functional MVP on 24/08/2026** — a real AI workflow built and run entirely in the UI.
