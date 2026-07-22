# Workflow Builder — Current-State Analysis, Emergent/AWS Decision, and Production Roadmap

*This is an analysis + planning document only. No code was written or modified. Findings are based on direct reading of the codebase (not assumptions) plus two independent exploration passes that corroborated each other.*

## Context

The project ("Agentic Flow") was scaffolded from the Emergent.sh dev platform as a prototype visual AI workflow builder (React Flow canvas + FastAPI/MongoDB backend), in the spirit of n8n/Flowise/Langflow/Dify. The user wants to understand exactly how far along it is, get a concrete phased roadmap to production-readiness, and resolve a specific fork in the road: the app currently has one optional LLM integration point wired to "Emergent Universal Key," but the user has no Emergent API keys — only paid AWS access. This plan explains what's actually there, what's missing, and recommends replacing the Emergent LLM path with AWS Bedrock while leaving everything else that depends on Emergent (which turns out to be almost nothing) alone or removed as cleanup.

Scoping decisions the user confirmed:
- **Single-tenant / internal** use — no multi-tenant SaaS isolation needed; auth can stay simple.
- **AI Agent node** should support **both Claude and Amazon Nova via Bedrock**, selectable per node (mirrors today's provider/model dropdown).
- **Execution durability**: keep the current in-process `asyncio.BackgroundTasks` orchestrator as-is for now; no SQS/worker or Step Functions migration yet — revisit later.
- **Local-development-first architecture**: the *core application* is built and run entirely with local/dev-native tooling. **The only AWS service used at this stage is Bedrock** (via the user's paid AWS account) for LLM calls. All other production AWS infrastructure — CloudFront, S3, ECS/Fargate, ECR, CloudWatch, API Gateway/ALB, EventBridge, Cognito, DocumentDB — is explicitly **out of scope for the application architecture** and belongs to a separate, later *deployment* concern. Local equivalents are used instead (see §7).
- **Docker Desktop is the primary local run path**: the whole stack (MongoDB + FastAPI backend + React frontend) runs as containers orchestrated by a single `docker compose up`, so **the only thing installed on the host machine is Docker Desktop** — no native MongoDB install, no host `pip install`, no host `npm install`. All Python and Node dependencies live *inside* the images. AWS Bedrock credentials are passed to the backend container via env (never baked into an image). Running natively (uvicorn + npm) remains a supported alternative for anyone who prefers it.

---

## 1. What Exists Today (verified by direct code reading)

**Stack**: FastAPI + Motor(MongoDB) backend; React 19 + React Flow v11 + Zustand + Tailwind/shadcn frontend; CRA/craco build; no Docker, no CI, no IaC.

**Backend is more architecturally mature than a typical prototype:**
- `backend/server.py` — FastAPI app, wide-open CORS, seeds Definitions + example workflows at startup.
- `routers/workflows.py`, `executions.py`, `agents.py`, `definitions.py`, `shared.py` — CRUD, validate, duplicate, share-link, SSE-based live execution streaming (`/executions/{id}/stream` — **already implemented**, not polling as the stale `memory/PRD.md` backlog claims), human-approval pause/resume.
- **Execution engine** (`services/executor.py` + `services/execution/*`) is a genuine layered design:
  `WorkflowOrchestrator` → `ExecutionPlanner` → `ContextEngine`/`Providers` → `Executor` → `ExecutionContext`.
  - Scheduling is an iterative "ready-set" wavefront (not naive BFS): all currently-runnable nodes execute **truly in parallel** each tick via `asyncio.gather`, condition-node branch routing (`true`/`false` handles) is respected, failed/unrouted nodes are marked `skipped`.
  - Variable/data flow uses a `{{namespace.path}}` expression syntax resolved through a pluggable **Provider** registry (`workflow.*`, `node.*`, `execution.*`, `runtime.*`, `shared.*`, `var.*`, `input.*`).
  - **Executor kinds are already a plugin registry**: `python_builtin` (working), plus **already-scaffolded stubs** `rest_call`, `mcp_tool`, `llm_template` (explicitly marked "implement in PR 2") — the extensibility seam for generic HTTP/tool-calling nodes exists, just unimplemented.
- **Definition Registry / "Platform Object" system** (`platform_object.py`, `definitions_service.py`, `definitions_seed.py`) — a generic Mongo-backed metadata model meant to eventually cover Agents, Apps, Tools, Triggers, Workflows, Plugins, etc. as one typed document shape, each carrying `ownership`/`permissions`/`metadata` sections with a `check_permission()` stub. **This authorization scaffolding is fully defined but never enforced anywhere** — no auth middleware calls it, permissions default to `public`.
- 11 built-in node types (`trigger`, `email_agent`, `crm_agent`, `knowledge_agent`, `slack_agent`, `ai_agent`, `condition`, `loop`, `merge`, `human_approval`, `end`). **10 of 11 are hardcoded mocks** (fake CRM lookups, fake Slack "delivered: true", etc.); only `ai_agent` makes a real external call. `run_condition` is a naive substring check, not a real expression evaluator, despite the UI implying JS-like expressions. `run_loop` doesn't actually loop — it returns a count and does nothing else.
- `validator.py` — structural validation only (missing trigger/end, orphan nodes, dangling edges, cycle detection via DFS). No per-field config validation against the stored JSON `schema` (only a shallow `required`-keys check at execution time).
- **No auth, no rate limiting, no job queue.** Executions run as FastAPI `BackgroundTasks` in-process; a server restart orphans any `running`/`paused` execution.
- `requirements.txt` already includes `boto3`, `pyjwt`, `bcrypt`, `passlib`, `python-jose` — none currently imported/used anywhere.

**Frontend is a solid, data-driven canvas, with a few maintenance gaps:**
- `EditorPage.jsx` — React Flow canvas, drag-and-drop from palette, SSE-driven live status (not polling), undo/redo (structural changes only — node drags aren't undoable), keyboard shortcuts, JSON import/export, share-link, approval banner.
- `flowStore.js` (Zustand) — nodes/edges/selection/execution state; workflow JSON persisted is literally React Flow's internal node/edge shape (no separate canvas-vs-business-logic schema separation).
- `AgenticNode.jsx` / `NodePalette.jsx` / `ConfigPanel.jsx` — genuinely **data-driven**: node palette and config forms are generated from whatever the backend's `/agents` (Definition Registry) endpoint returns, so schema-only new node types don't require a frontend redeploy. However:
  - **Ports are hardcoded, not schema-driven** — every node gets exactly one input/output handle (two for `condition`), even though the Definition already carries `inputs`/`outputs` counts that go unused by the renderer.
  - **Icon/color mapping is duplicated in 3 separate files** (`AgenticNode.jsx`, `NodePalette.jsx`, `nodeStyles.js`, plus a 4th inline copy in the MiniMap) — any new node type silently falls back to a gray "Box" icon unless all are updated by hand.
  - Config field types are limited to `text`/`textarea`/`number`/`select` — no boolean, JSON/code editor, credential picker, or dynamic-options-from-API.
  - No client-side field validation; `parseFloat` on number fields can silently write `NaN`.
- `public/index.html` carries **leftover Emergent scaffold artifacts with real production impact**: the page `<title>Emergent | Fullstack App</title>`, a fixed "Made with Emergent" badge linking off-site, an externally-loaded `emergent-main.js` script, and a **live, committed PostHog analytics key** sending telemetry to a third party. None of this is intentional product branding and all of it should be removed before any real deployment.

## 2. How Close Is This to Langflow/Dify/n8n?

Closer than the file count suggests. The **execution core, variable-resolution system, and metadata model are architected correctly** — the same shape a mature platform would use (pluggable executors, namespace-based context resolution, generic object registry) — which is the part most prototypes never get right. What's missing is almost entirely **breadth and hardening**, not a rewrite:
- A real node library (11 mostly-mocked types vs. hundreds of real integrations)
- Dynamic/typed ports, working loop/sub-flow semantics
- Per-node-config JSON Schema validation
- Credentials/secrets handling (today, any API key entered in a node config field sits in plaintext in Mongo)
- Auth/permissions actually enforced (the data model already supports it)
- Scheduling/webhook triggers (the `trigger_type` config field is inert — no scheduler or webhook receiver behind it)
- Production deployment story (no Dockerfile, no CI/CD, no IaC)

## 3. Emergent Dependency Analysis

Two independent, both currently non-critical, both already gracefully-degrading touch points:

1. **Frontend (dev-only)**: `@emergentbase/visual-edits` devDependency wired into `craco.config.js`, already wrapped in try/catch with a console warning if absent. **Zero runtime effect.**
2. **Backend (one optional feature)**: `emergentintegrations==0.2.0`, used in exactly one place — `backend/services/agents_runtime.py`'s `run_ai_agent()` — gated by `EMERGENT_LLM_KEY`. The key is currently **blank**, so the AI Agent node is already non-functional as deployed (returns a placeholder string). Not used anywhere else in validation, routing, or the execution engine.
3. **Separately** (not code-dependency, but real): the frontend's `public/index.html` still loads Emergent's branding script/badge and a committed PostHog key — cosmetic/telemetry cleanup, unrelated to the LLM question, but worth doing at the same time.

**Conclusion: Emergent can be fully and trivially removed.** It is not an architectural dependency — `run_ai_agent()` is a ~30-line function behind a stable interface (`config: {provider, model, system_prompt, prompt, ...} → {provider, model, output}`); swapping its internals for a Bedrock call touches one file and does not ripple into the planner, executor registry, context engine, or frontend.

## 4. AWS Decision: Replace Emergent LLM Path with Bedrock (Claude + Nova, selectable)

**Recommendation**: Implement `run_ai_agent()` (and later the `llm_template` executor stub) against **AWS Bedrock's `converse()` API via `boto3`** (already a declared dependency, unused). Keep a provider/model dropdown in the node config as today, but populate it with Bedrock model IDs spanning both families:
- **Claude on Bedrock** (e.g. Sonnet/Haiku model IDs) as the default/primary — best fit for complex instructions, and this app's own roadmap is already heading toward tool-use/agentic patterns (`mcp_tool`/`llm_template` stubs), which Claude handles best.
- **Amazon Nova** (Pro/Lite) as a cheap/fast alternative for simple steps — user explicitly wants both available per-node.

**Why this over alternatives**: No Emergent keys exist, so Emergent is not actually a choice. Nova-only would be cheaper but weaker for complex agent reasoning down the line. SageMaker-hosted OSS models add operational overhead with no benefit here since Bedrock is already a managed, pay-per-call service that fits the existing per-call, stateless `run_ai_agent()` shape. IAM-role-based auth also removes the need to manage a separate vendor API key at all (today's `EMERGENT_LLM_KEY` env var problem disappears entirely).

**Migration effort**: Small, single-file, same signature.
- Swap `from emergentintegrations.llm.chat import LlmChat, UserMessage` + `LlmChat(...).with_model(...).send_message(...)` for `boto3.client("bedrock-runtime").converse(modelId=..., messages=[...])`.
- Update `definitions_seed.py`'s `ai_agent` node's `model` select options from today's placeholder names (`gpt-5.4`, `claude-sonnet-4-6`, `gemini-3-flash-preview` — these are confirmed placeholders, not real model IDs) to real Bedrock model IDs, grouped/labeled by family (Claude vs Nova). **Pull the actual current Bedrock model IDs from the `claude-api` skill reference at implementation time rather than hardcoding guesses now** — model IDs drift, and the reference is authoritative.
- Remove `EMERGENT_LLM_KEY` from `.env`/`agents_runtime.py`; add standard AWS credential resolution (env vars locally, IAM role in deployment).
- Remove `emergentintegrations` from `requirements.txt`.
- No changes needed to `planner.py`, `builtin_executors.py`, `context_engine.py`, or any frontend file — the interface boundary already isolates this cleanly.

## 5. Major Components — Status Summary

| Component | Status | Priority to address |
|---|---|---|
| Canvas (React Flow) | Solid | — |
| Drag & Drop | Solid | — |
| Node Registry (Definition/Platform Object) | Solid, dynamically served | — |
| Dynamic Ports | Missing — hardcoded 1-in/1-out | High |
| Workflow JSON | Working (save/load/import/export) | Low (later: separate canvas vs. business schema) |
| Execution Engine | Strong core; loop/sub-flow semantics missing | Medium |
| Variable Mapping | Solid (`{{ns.path}}` + Provider pattern) | — |
| Validation | Structural only, no per-field schema enforcement | Medium |
| Plugin Architecture | Scaffolded (`execution.kind` registry), unimplemented executors | High (rest_call unlocks the most integrations fastest) |
| Authentication | Missing entirely (libs installed, unused) | Low given single-tenant scope, but do before any external exposure |
| Persistence | CRUD solid; execution durability weak (accepted, deferred per user) | Deferred |
| Scheduling | Missing (trigger types are inert config) | Medium — local APScheduler (Phase 3) |
| Monitoring | Minimal (per-execution logs/metrics only) | Medium — local Python logging (Phase 5) |
| Deployment | Missing (no Docker/CI/IaC) | Deferred to Phase 7 — not needed for local dev |
| Secrets/Credentials | Missing (plaintext in node config) | High — local `.env`/`python-dotenv` (Phase 2.5) |

## 6. Phased Roadmap

**Phase 0 — De-Emergent-ify + deployability baseline** *(prerequisite for everything else)*
1. Swap `run_ai_agent()` to Bedrock (§4); remove `emergentintegrations` and `EMERGENT_LLM_KEY`. Source the real Bedrock model IDs (Claude + Nova families) from the `claude-api` skill reference at implementation time — do not hardcode the placeholder names currently in the seed.
2. Strip Emergent branding/telemetry from `frontend/public/index.html` (title, badge, script tag, PostHog key) and `frontend/package.json`'s `@emergentbase/visual-edits`.
3. **Make `pip install -r requirements.txt` work against plain PyPI** by guarding/removing the `emergentintegrations` import in `agents_runtime.py` (it's a private package, not on public PyPI, so it breaks both host installs *and* the backend Docker build). This is the hard prerequisite for a clean container image. Confirm the backend serves on port **8001** (the frontend `.env` already targets `http://localhost:8001`).
4. **Full-stack Docker as the primary local run path** — so the host only needs Docker Desktop. Create:
   - `backend/Dockerfile` — Python base image, `pip install` the (now Emergent-free) requirements, run `uvicorn server:app --port 8001`.
   - `frontend/Dockerfile` — Node base image, `npm install`, run the dev server with file-watch **polling enabled** (`CHOKIDAR_USEPOLLING=true`) so hot-reload works from a container on Windows.
   - `docker-compose.yml` — wires **mongo** (named volume for persistence) + **backend** + **frontend** on one network, plus an **optional Mongo Express** GUI on `:8081`. Backend receives `MONGO_URL` (pointing at the `mongo` service) and AWS Bedrock creds (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_REGION`) from env.
   - `.dockerignore` for backend and frontend (exclude `node_modules`, `myenv`, `.git`, etc.).
   - Result: `docker compose up` brings the whole app up; `docker compose down` stops it. Running natively (`uvicorn` + `npm start`) stays documented as an alternative.
5. Dedupe the two separate Mongo client instantiations (`server.py` vs `database.py`).
6. *(Optional)* Frontend build tool: the project is currently **CRA + craco**, not Vite. It runs fine as-is; migrating to **Vite** is an optional dev-experience upgrade (faster HMR, simpler config) that can be done here or deferred. Not required for any later phase — treat "React + Vite" as a preference, "React + CRA/craco" as the working current state.

**Phase 1 — Execution engine completion**
1. Implement the `rest_call` executor for real (generic authenticated HTTP node) — highest leverage: unlocks integrating with arbitrary external APIs without new Python code per integration.
2. Implement `mcp_tool` executor (MCP client) — the plugin seam already exists for this.
3. Wire the Bedrock call into the `llm_template` executor stub as well (currently just re-delegates to `run_ai_agent`, fine as an interim state).
4. Make `run_loop` actually iterate a subgraph/list instead of returning a no-op count.
5. Add a basic real expression evaluator for `condition` nodes (replace the "high"/"low" substring heuristic) — a safe, sandboxed expression language (e.g. a restricted JMESPath/simpleeval-style evaluator), not raw `eval`.
6. Enforce per-node config against the stored JSON `schema` (not just shallow `required` keys) in `ExecutionPlanner.validate`.

**Phase 2 — Node/canvas capability expansion**
1. Dynamic, schema-driven ports: make `AgenticNode.jsx` render `inputs`/`outputs` counts from the Definition instead of hardcoding 1-in/1-out, enabling real multi-input `merge` nodes.
2. Centralize icon/color resolution into one shared lookup (fix the 3–4x duplicated `ICON_MAP`); ideally source icon/color straight from the Definition's `icon`/`color` fields already returned by `/agents`, since they're already stored there.
3. Expand `ui_schema` field types in `ConfigPanel.jsx`: boolean/checkbox, JSON/code editor, credential picker.
4. Client-side validation for config fields (required-field indicators, numeric bounds) to catch errors before the server round-trip.
5. Secrets/credentials: introduce a `credential` Platform Object type + a `{{secret.x}}` ContextEngine provider, so API keys entered for `rest_call`/third-party nodes are never stored in plaintext node config. **Locally, the secret store is the `.env` file via `python-dotenv`** (the credential definition holds a *reference/key name*; the provider resolves it from env at run time) — no AWS Secrets Manager needed for development. The provider is written behind a small interface so a Secrets Manager backend can be swapped in later at deployment time without touching nodes or the engine. **Exact spots**: add `"credential"` to *both* `DEFINITION_TYPES` in `definitions_service.py:24` and `OBJECT_KINDS` in `platform_object.py:77` (neither lists it today — they have `connector`/`memory`/`knowledge` but not `credential`); the `{{secret.x}}` namespace is genuinely new (not among the existing `workflow`/`node`/`node_outputs`/`execution`/`runtime`/`shared`/`var`/`input` providers), so it needs a new provider class registered alongside them in `ExecutionPlanner.build_context_engine`.

**Phase 3 — Scheduling & triggers**
1. Webhook trigger endpoint (a POST endpoint on the FastAPI backend that starts a workflow tied to a `trigger_type: webhook` node) — the config field already exists, nothing behind it yet. This is plain FastAPI, no API Gateway.
2. Cron/schedule trigger — run **APScheduler** (`AsyncIOScheduler`) *inside the FastAPI process* to invoke the existing `execute_workflow` path on a cron/interval. No AWS EventBridge; schedules live in Mongo and are (re)loaded on startup. EventBridge Scheduler is the drop-in swap if/when this moves to managed cloud infra, but is not part of the local architecture.

**Phase 4 — Auth (local, right-sized for single-tenant) — optional**
1. **Local JWT auth** with FastAPI + the already-installed `pyjwt`/`passlib` — a simple login endpoint issuing a signed token, verified by a FastAPI dependency. No AWS Cognito. Enough to gate the UI/API for internal use, without multi-tenant workspace/org modeling (the `ownership.workspace_id`/`org_id` fields can stay unused). **Skippable initially** — the platform runs fine with no auth for local single-user development; add this only when you actually want a login.
2. Turn on the existing `check_permission()` enforcement in the `/definitions` and `/workflows` routers once there's an authenticated principal to check against.
3. Lock down CORS (`allow_origins="*"` + `allow_credentials=True` is currently a risky combination) to the real frontend origin.

**Phase 5 — Monitoring & robustness (local)**
1. Structured **Python logging** to terminal + local log files (rotating file handler) — no CloudWatch. Keep the logging layer behind the stdlib `logging` module so a cloud sink can be attached later without code changes.
2. Execution history page (list/filter past runs; `HistoryDrawer.jsx` exists — verify/extend its scope) and surfacing failed executions in the UI.
3. A local test/lint gate (`pytest`, `black`/`isort`/`flake8` are already in `requirements.txt`) run before commits — a lightweight stand-in for CI until deployment is on the table.
4. Revisit execution durability (queue/worker or Step Functions) only if/when this stops being single-tenant/internal or reliability requirements increase — explicitly deferred per current scope.

**Phase 7 — Deployment (SEPARATE, LATER — not part of the core application architecture)**
*Only when the app needs to leave the laptop.* This is where the production AWS infrastructure lives, mapping the local components 1:1 (see §7): CloudFront+S3 for the static frontend, ECS Fargate (or a plain VM) for the FastAPI process, DocumentDB/Atlas for Mongo, Secrets Manager for `.env` secrets, EventBridge for APScheduler, Cognito (optional) for JWT, API Gateway/ALB for the entry point, CloudWatch for logs, ECR + CI/CD for images. **Nothing here changes the application code** — every local component was written behind an interface so its cloud equivalent is a config/adapter swap, not a rewrite.

**Phase 6 — Plugin architecture & marketplace** *(only if/when third-party or community nodes become a goal)*
1. Formalize a node SDK on top of the existing `execution.kind` dispatch + Platform Object `visibility` field.
2. Public/community definition sharing UI.

## 7. Architecture: Local/Development (now) — AWS only for Bedrock

The core application is built and run with **local/dev-native tooling**, orchestrated by **Docker Compose** so the host only needs Docker Desktop (all Python/Node/Mongo dependencies live inside the images). **Bedrock is the single AWS service used at this stage**; everything else uses a local equivalent, each written behind an interface so the AWS service can be swapped in later (Phase 7) without touching application code.

### Local component ↔ eventual AWS mapping

| Concern | Local / development (now) | Eventual AWS (Phase 7, later) |
|---|---|---|
| Frontend hosting | **React dev server** (CRA/craco today; Vite optional). Nginx for a local prod build if needed | CloudFront + S3 |
| API entry point | **FastAPI** served directly (direct REST API) | API Gateway / ALB |
| Backend runtime | **FastAPI in a container** (`uvicorn`, port 8001) via Docker Compose — or native `uvicorn` | ECS Fargate |
| Container images | **Local Docker images** built by Compose (`backend/Dockerfile`, `frontend/Dockerfile`) | ECR |
| Orchestration | **Docker Compose** (`docker compose up`) — host needs only Docker Desktop | ECS task/service definitions |
| LLM inference | **AWS Bedrock — Claude (primary) + Nova (fast), selectable per node** ✅ *stays* | AWS Bedrock (same) |
| Database | **MongoDB Community Edition (local)** via Motor | DocumentDB / MongoDB Atlas |
| Secrets | **`.env` file via `python-dotenv`** (credential PO holds a key name; provider resolves from env) | Secrets Manager |
| Scheduling | **APScheduler** (`AsyncIOScheduler`) inside the FastAPI process | EventBridge Scheduler |
| Auth | **Local JWT** (FastAPI + PyJWT) — or skip auth initially | Cognito (optional) |
| Logging / monitoring | **Python `logging`** → terminal + rotating local log files | CloudWatch |
| External integrations | **External REST APIs · MCP servers (optional) · Webhooks** — unchanged | same |

**Explicitly out of the core architecture for now:** ❌ CloudFront · ❌ S3 · ❌ ECS Fargate · ❌ ECR · ❌ CloudWatch · ❌ API Gateway · ❌ ALB · ❌ EventBridge (use APScheduler) · ❌ Cognito (use local JWT, or skip).

**Kept:** ✅ React (+ Vite optional) · ✅ FastAPI · ✅ MongoDB (local) · ✅ AWS Bedrock (Claude + Nova) · ✅ REST · ✅ Server-Sent Events (SSE) · ✅ JWT auth (optional) · ✅ `.env` secrets · ✅ Python logging · ✅ APScheduler · ✅ External APIs / MCP / Webhooks.

### End-to-end (local) flow

```
Browser
    │
React Frontend (dev server — CRA/craco today, Vite optional)
    │
REST / SSE
    │
FastAPI Backend (Uvicorn, :8001)
    │
Workflow Engine  (services/ + services/execution/)
    │
├── Node Registry         (Definition / Platform Object)
├── Execution Engine      (Orchestrator → Planner → ContextEngine → Executors)
├── Validation Engine     (structural + per-node JSON schema)
├── Variable Mapping      (ContextEngine providers, {{ns.path}})
├── Scheduler             (APScheduler — cron/interval, in-process)
├── JWT Authentication    (FastAPI + PyJWT — optional)
├── Plugin System         (execution.kind registry + node SDK)
└── Secrets               (.env via python-dotenv → {{secret.x}} provider)
    │
    ├── MongoDB            (local, Motor)
    ├── AWS Bedrock        (Claude + Nova — the one cloud dependency)
    ├── External APIs      (rest_call node)
    └── MCP Servers        (mcp_tool node — optional)
```

---

## Verification

This was a research/planning task with no code changes — there is nothing to run or test. Once Phase 0 implementation begins, verification would be:
- **`docker compose up` (with Docker Desktop running, and nothing else installed on the host) brings up mongo + backend + frontend**, and the app is usable at the frontend URL with the backend reachable at `http://localhost:8001`. `docker compose down` stops it cleanly and the DB persists via its volume.
- The backend image builds from a plain `pip install -r requirements.txt` (no Emergent private index required); the native path (`uvicorn server:app --app-dir backend --port 8001` + `npm start`) also still works for anyone who prefers it.
- `run_ai_agent()` returns real Bedrock output instead of `[no EMERGENT_LLM_KEY configured]` when a workflow with an `ai_agent` node is executed (via `POST /api/execute/{workflow_id}` and watching the SSE stream / `LogsPanel`), using AWS credentials passed to the backend container via env.
- `frontend/public/index.html` no longer references `emergent.sh` or the committed PostHog key.
- No AWS service other than Bedrock is contacted during local development (no S3/ECS/CloudWatch/etc. calls).
