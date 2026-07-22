# 02 — Phase-wise Implementation Plan (task-level)

The **executable** companion to [`01-plan.md`](./01-plan.md). Rules for this plan:
- **One theme per phase** — every phase groups only *similar* tasks (never two different kinds of work in one phase).
- **Platform-first ordering** — infra → config → LLM → engine → canvas → a minimum node set that proves the whole
  pipeline, *then* one node category per phase, *then* cross-cutting features.

**Scope reminders:** single-tenant / local-first · **Bedrock is the only AWS service** during development ·
in-process orchestrator kept · build toward [`../architecture/node-catalog.md`](../architecture/node-catalog.md).

**Status:** ✅ done · 🔄 in progress · ⬜ todo. Each task lists the **file(s)** and a **"Done when"** check.
(Note: **Human Approval** already works — pause/resume — so it has no phase of its own.)

**🎯 First Functional MVP = end of Phase 8 (AI nodes):** you can drag → connect → configure → **save → reload →
execute** `Start → Set Variable → Prompt Template → Chat Model → Output Parser → End`. Everything after only adds capability.

**Dependency spine:**
`0 Cleanup → 1 Containerization → 2 Configuration → 3 Bedrock → 4 Engine → 5 Canvas →
6 Workflow nodes → 7 Variables → 8 AI nodes 🎯 → 9 Data → 10 Logic → 11 Tools → 12 Database →
13 RAG → 14 Validation → 15 Secrets → 16 Triggers → 17 Scheduling → 18 Auth → 19 Monitoring →
20 Plugins → 21 Deployment`

---

## Phase 0 — Cleanup: remove Emergent
*Theme: strip every trace of Emergent.*

- ✅ Make `emergentintegrations` import optional — `backend/services/agents_runtime.py`.
- ✅ Remove version pins + `emergentintegrations` line — `backend/requirements.txt`.
- ✅ Remove Emergent scaffold from `frontend/public/index.html`: `<title>Emergent…`, the "Made with Emergent" badge,
  the `emergent-main.js` script, and the committed **PostHog** snippet + key.
- ✅ Remove `@emergentbase/visual-edits` from `frontend/package.json` + its guard in `frontend/craco.config.js`.
- ✅ Remove the dead `EMERGENT_LLM_KEY` from `backend/.env`.
- ✅ Also cleaned the dead `emergentLink` test-id constant in `frontend/src/constants/testIds/home.js`.
- ✅ **Done:** production build compiles; built `frontend/build/` has **zero** `emergent.sh` / PostHog references.

---

## Phase 1 — Containerization
*Theme: package & run the whole app locally with one command.*

- ⬜ `backend/Dockerfile`, `frontend/Dockerfile` (with `CHOKIDAR_USEPOLLING=true`), `docker-compose.yml`
  (mongo + backend + frontend; Mongo volume; Bedrock creds via env), `.dockerignore` files.
- ⬜ Pin `ajv@8` in `frontend/package.json` so a fresh `npm install` needs no manual fix.
- **Done when:** `docker compose up` brings up all and the app is usable; a clean `npm install` works.

---

## Phase 2 — Configuration consolidation
*Theme: one source of config + one DB client.*

- ✅ **Centralized settings** — **created** at `backend/core/settings.py`: one `pydantic-settings` `Settings`
  object with a **switchable LLM-provider** layer (`LLMProvider` enum — `bedrock` default, plus
  `openai`/`gemini`/`groq`/`ollama` dormant; direct-Anthropic removed since Claude is via Bedrock),
  `PROVIDER_MODELS`, `active_models`, `validate_llm`, plus MongoDB + collections, AWS/Bedrock, CORS, timeouts,
  logging, JWT placeholders. `pydantic-settings` added to `requirements.txt`.
  - ✅ **Wired in:** `server.py` (title/version/CORS from `settings`), `database.py` (Mongo URL/name from `settings`),
    `agents_runtime.py` (dropped the dead `os.environ`/Emergent read; AI-agent defaults from `settings`).
    No app module reads `os.environ`/`load_dotenv` anymore — only `settings.py` does.
- ✅ Deduped the Mongo client — **one** `AsyncIOMotorClient` in `backend/database.py` (`get_db()` / `get_client()`);
  `server.py` imports `db`/`get_client` from it (no second client).
- ✅ **Done:** verified — `server.db is database.db`, `get_client() is _client`, live boot seeds + serves
  `/api/` and `/api/health` (200); every module reads config from `settings`.

---

## Phase 3 — Bedrock / LLM integration
*Theme: make the LLM path call a real model.*

- ✅ Implemented the `boto3` Bedrock **Converse** call in `run_ai_agent` — `backend/services/agents_runtime.py`
  (creds/region/model from `settings`; blocking call wrapped in `asyncio.to_thread`; return shape `{provider,model,output}`
  / `{...,error}`). Converse is model-agnostic — same call for Claude and Nova, only `modelId` differs.
- ✅ `llm_template` executor already delegates to `run_ai_agent` (`builtin_executors.py`) — it inherits Bedrock automatically.
- ✅ Real **Claude + Nova** model IDs on the `ai_agent` definition — `definitions_seed.py` (provider→`bedrock`; Claude
  **4.5 family** via `us.` inference profiles — Sonnet 4.5 (default) / Haiku 4.5 / Opus 4.1 — plus Nova Pro/Lite/Micro).
  `seed_definitions` now **refreshes** system-managed fields on start so catalog changes land.
  `settings.BEDROCK_CLAUDE_MODEL_ID` default = Sonnet 4.5.
- ✅ `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_REGION` already in `backend/.env`, read via `settings`.
- ✅ **Done (verified live):** **both** families return real Bedrock text — Claude Sonnet 4.5 / Haiku 4.5 / Opus 4.1 and
  Nova Pro/Lite/Micro all run. (Note: this account needs the Claude **4.5-family** `us.` profile IDs; older Claude IDs
  like `claude-sonnet-4-20250514` / `claude-3-5-*` are AccessDenied or end-of-life — see the `bedrock-model-access` memory.)

---

## Phase 4 — Workflow Engine foundation ⭐
*Theme: complete & harden the execution engine every node plugs into.*

Mostly **already exists** (Orchestrator → Planner → ContextEngine → Providers → Executor Registry). This is an
**audit + gap-fill** so the backbone is solid before nodes.

- ✅ **Confirmed the registries** — Definition Registry (`definitions_seed.py` + `definitions_service.py`, Mongo
  `definitions`) and Executor Registry (`base.py` `@register_executor`/`get_executor`/`EXECUTORS`). Both present & working.
- ✅ **Execution states formalized** — new `services/execution/status.py` (`NodeStatus`/`ExecutionStatus` constants:
  `pending → running → paused → success/failed/skipped`, + `TERMINAL` sets); `executor.py` now uses the constants
  instead of scattered literals.
- ✅ **Error propagation hardened** — failed node records a **structured error** `{node_id, node_label, type, message,
  timestamp}` pushed to the execution's `errors[]`; the execution `error` field surfaces the real message;
  `mark_downstream_skips()` propagates `skipped` to everything below the failure (fixpoint) and now **persists** skips to
  Mongo (previously in-memory only → invisible to SSE/history).
- ✅ **Node lifecycle hooks verified** — `begin_node`/`end_node` set/clear the frame; `begin_node` invalidates the
  ContextEngine per-frame cache (`context.py` + `context_engine.py`). No change needed.
- ✅ **Variable write path** — `ExecutionContext.set_variable`/`get_variable` + `VarProvider`/`SharedProvider` already
  read `ctx.variables`; made it **durable**: variables persist to the execution doc after each node and are **restored on
  pause/resume** (were being dropped). Ready for the Variables nodes (Phase 7).
- ✅ **Node contract documented** — `services/execution/NODE_CONTRACT.md` (Definition + Executor + config schema, the
  per-node flow, namespaces, status lifecycle, add-a-node checklist).
- ✅ **Done (verified live):** integration test — `Start → Boom(fail) → After → End` ends `failed`, `Boom=failed`,
  `After`/`End`=`skipped`, structured error persisted; and `var.*`/`shared.*` write→read returns the value (type-preserved)
  and interpolates. Success path (`Start → End`) still ends `success`.

---

## Phase 5 — Canvas & workflow builder
*Theme: the visual editing surface.*

- ✅ **Already working** (`EditorPage.jsx` / `flowStore.js` / `services/api.js`): drag & drop, node rendering,
  connecting handles, save/load, JSON import/export, undo/redo. Verified (unchanged).
- ✅ **Dynamic ports** — `AgenticNode.jsx` now renders N input / M output handles from the catalog entry's
  `inputs`/`outputs` (`lib/nodeStyles.js::resolvePorts`); dropped the hardcoded 1-in/1-out **and** the condition
  special-case. Ports can be a count **or** named descriptors `{id,label,color}` — `condition` declares named
  `true`/`false` outputs in `definitions_seed.py` (`_NAMED_OUTPUTS`), rendered generically with labels. First port keeps
  the legacy id (`in`/`out`) so existing edges still attach.
- ✅ **Config panel richer fields** — `ConfigPanel.jsx`: added `boolean` (checkbox), `json` (validated editor),
  `credential` (secret-reference input, wired for Phase 15), `dynamic-options-from-API` (`select` + `options_url` fetch);
  + client-side validation: required markers (`*`), numeric `min`/`max` bounds, JSON parse errors, and a **NaN guard**
  on number inputs (never writes `NaN`).
- ✅ **Icons & styling centralized** — one source in `lib/nodeStyles.js` (`getNodeVisual` + `resolvePorts`); removed the
  duplicated `ICON_MAP` from `AgenticNode.jsx` + `NodePalette.jsx` and the inline color map in `EditorPage.jsx` MiniMap.
  Icon + hex color now sourced from the Definition (`/agents` now serves `color`).
- ✅ **Done (verified):** production build **compiles**; backend catalog serves correct `color` + named/counted ports
  (trigger 0-in, end 0-out, merge 2-in, condition true/false). Save/reload round-trips (node/edge shape unchanged; ports
  derived at render). *Live drag-connect walkthrough not machine-run (browser automation) — behavior is deterministic
  from the verified catalog.*

---

## Phase 6 — Workflow nodes (Start · End)
*Theme: workflow entry/exit.*

- ✅ **Start** — reframed the existing Trigger node (`definitions_seed.py`): name **Start**, icon **Play**, category
  **Workflow**; `trigger_type` select (manual/webhook/schedule/email). Internal key stays `trigger`
  (validator/handlers/executor unchanged → zero migration risk). Validator message now says "Missing Start node".
  **Manual mode has no configuration** — the `Initial Input (JSON)` field is gated via a reusable `show_if`
  (`ConfigPanel.jsx` `fieldVisible`) to only appear for non-manual modes, and its pre-filled default was removed so a
  fresh manual Start carries an empty config. Non-manual modes are left as-is (designed in Phase 16).
- ✅ **End** — moved to category **Workflow**; `run_end` now **holds the final result** (`{status, result: <input>}`),
  and the orchestrator surfaces the End node's result on the execution doc (`result`).
- ✅ **Palette** — added a **Workflow** category (Start/End) as the first group (`NodePalette.jsx`).
- ✅ **Done (verified):** reseed shows Start(Play/Workflow) + End(Flag/Workflow); a `Start → End` run ends `success`
  with End output `{status:completed, result:{…start output…}}` and `execution.result` == End output. Frontend compiles.

---

## Phase 7 — Variables nodes
*Theme: carry values across the workflow.*

- ✅ **Set Variable** / **Get Variable** — new executor **kinds** (`set_variable`/`get_variable` in
  `builtin_executors.py`) that use the Phase-4 `ctx.set_variable`/`get_variable` write path (handlers can't reach `ctx`,
  executors can). Set Variable stores `name`→`value` (blank value falls back to the node's input); Get Variable reads it
  back as its output. `_agent()` generalized to accept a custom `kind` (no python_builtin handler needed).
- ✅ **Template** — `template` executor kind; `{{var.x}}` tokens are resolved by the planner before it runs, so it
  returns the rendered string. Definitions added under a new **Variables** category (palette updated).
- ✅ **Done (verified):** `Start → Set Variable(greeting=hello) → Template("say {{var.greeting}} …") → Get Variable →
  End` runs `success`; `variables={greeting:hello}`, template renders `"say hello to the world"`, Get Variable returns
  `hello`. Blank-value fallback to input verified. Frontend compiles.

---

## Phase 8 — AI nodes  🎯 *(First Functional MVP)*
*Theme: the AI layer (on the Bedrock path from Phase 3, using variables/templates from Phase 7).*

- ✅ **Prompt Template**, **Chat Model**, **Output Parser** added as composable nodes (python_builtin handlers in
  `agents_runtime.py`); **AI Agent** already existed. Prompt Template composes a `{system,user}` prompt (variables
  filled by the planner); Chat Model calls AWS Bedrock with the incoming prompt (reuses `_bedrock_converse`); Output
  Parser returns raw `text` or parsed `json`. All grouped under a new **AI** category (palette updated); shared
  `_BEDROCK_MODELS` model list.
- ✅ **Done (verified — 🎯 First Functional MVP):** `Start → Set Variable → Prompt Template → Chat Model → Output
  Parser → End` runs `success` with a **real Bedrock call** — `{{var.text}}` filled into the prompt, Nova returned
  `"Blue."`, the parser passed it through, and End held the result. Frontend compiles. **The platform is usable
  end-to-end.**

---

## Phase 9 — Data nodes
*Theme: shape & move data.*

- ⬜ **JSON** (parse/build), **Read File**, **Write File** nodes/executors.
- **Done when:** JSON round-trips; a File node reads and writes a file.

---

## Phase 10 — Logic nodes
*Theme: control flow + execution resilience.*

- ⬜ **If** — rename Condition → If; replace the substring hack in `run_condition` with a safe evaluator
  (`simpleeval`, no raw `eval`); true/false handles.
- ⬜ **Loop** — `agents_runtime.py::run_loop` + orchestrator support in `services/executor.py` (re-run subgraph per item).
- ⬜ **Switch**, **Parallel**, **Merge** (verify fan-in vs Parallel), **Filter** — `definitions_seed.py`.
- ⬜ **Retry**, **Error Handler**, **Wait / Delay** (execution-flow helpers).
- **Done when:** If/Switch route on handles; Loop repeats per item; Parallel fans out then Merge joins; Retry/Error
  Handler catch failures.

---

## Phase 11 — Tools nodes
*Theme: reach out and act.*

- ⬜ **HTTP Request** — real `rest_call` executor in `builtin_executors.py::RestExecutor`.
- ⬜ **MCP Tool** — `McpExecutor` (connect to an MCP server, call a tool).
- ⬜ **Tool Calling** — a reusable tool def an AI Agent can invoke (kept separate from the Agent).
- ⬜ **Code** — a sandboxed Python executor kind.
- **Done when:** HTTP / MCP / Code nodes run and pass output downstream; a Tool Calling node is reused by an AI Agent.

---

## Phase 12 — Database nodes
*Theme: database operations.*

- ⬜ **Query / Insert / Update / Delete** definitions + a database executor.
- **Done when:** a Query node reads rows and an Insert node writes them.

---

## Phase 13 — Knowledge / RAG nodes
*Theme: retrieval (can consume files + variables + DB).*

- ⬜ **Text Splitter**, **Embeddings**, **Vector Store**, **Retriever**, **Knowledge Base** nodes/executors.
- **Done when:** File → Text Splitter → Embeddings → Vector Store, then a Retriever answers a query.

---

## Phase 14 — Config validation
*Theme: correctness before running.*

- ⬜ Validate resolved config against each Definition's JSON `schema` — `services/execution/planner.py`
  (not just `validation.required`).
- **Done when:** a missing/mistyped required field fails the node with a clear message before execution.

---

## Phase 15 — Secrets & credentials
*Theme: keep secrets out of node config.*

- ⬜ Add `"credential"` to `DEFINITION_TYPES` (`services/definitions_service.py:24`) **and** `OBJECT_KINDS`
  (`services/platform_object.py:77`).
- ⬜ New `{{secret.x}}` provider in `services/execution/providers/`, registered in
  `ExecutionPlanner.build_context_engine`; resolves from `.env`. Wires up the Phase-5 credential picker.
- **Done when:** `{{secret.MY_KEY}}` resolves at run time and no secret is stored in the workflow document.

---

## Phase 16 — Triggers: webhook
*Theme: start a workflow from outside.*

- ⬜ `backend/routers/triggers.py` — POST endpoint that starts the workflow whose Start node is `trigger_type: webhook`.
- ⬜ **Webhook Response** node returns the caller's HTTP reply.
- **Done when:** a POST triggers a run and receives a response body.

---

## Phase 17 — Scheduling: APScheduler
*Theme: time-based runs.*

- ⬜ `AsyncIOScheduler` in the FastAPI process; schedules stored in Mongo, reloaded on startup, invoking
  `execute_workflow`. No EventBridge.
- **Done when:** a workflow set to "every minute" runs on its own.

---

## Phase 18 — Authentication (local JWT) — optional
*Theme: gate the app.*

- ⬜ Login endpoint + JWT verify dependency (`pyjwt`/`passlib`) — backend.
- ⬜ Enforce `check_permission()` in `routers/workflows.py` + `definitions.py`.
- ⬜ `authStore` + Bearer interceptor — `frontend/src/services/api.js`; route login gate.
- ⬜ Lock down CORS in `backend/server.py` to the real origin (via `settings.cors_origins`).
- **Done when:** unauthenticated calls are rejected; the UI logs in and passes a token. *(Skippable for solo local dev.)*

---

## Phase 19 — Monitoring & history
*Theme: observability.*

- ⬜ Structured Python `logging` → terminal + rotating file (no CloudWatch).
- ⬜ Execution history page — extend `frontend/src/components/HistoryDrawer.jsx` (list/filter/reopen past runs).
- ⬜ Local `pytest` + `black`/`isort`/`flake8` gate.
- **Done when:** runs are logged to file; the history page lists past executions.

---

## Phase 20 — Plugin architecture (optional)
*Theme: third-party extensibility.*

- ⬜ Node SDK on the existing `execution.kind` registry + `visibility` field; community sharing UI.

---

## Phase 21 — Deployment to AWS (SEPARATE, later)
*Theme: leave the laptop. No application-code changes — swap each local piece for its cloud equivalent.*

- ⬜ CloudFront+S3 (frontend) · ECS Fargate+ECR+CI/CD (backend) · DocumentDB/Atlas (db) · Secrets Manager (secrets) ·
  EventBridge (schedules) · API Gateway/ALB (entry) · Cognito (auth, optional) · CloudWatch (logs).

---

## Recommended sequence

Do **0 → 8 in order** to reach the **First Functional MVP** (build, save, reload, execute a real AI workflow). Then
the per-category node phases **9 → 13** (Data, Logic, Tools, Database, RAG) each add one capability and can be
reprioritized freely. Cross-cutting phases **14 → 19** (validation, secrets, triggers, scheduling, auth, monitoring)
are independent. **20 Plugins** and **21 Deployment** are last. **Start now with Phase 1 (Containerization)** — or
jump to **Phase 3 (Bedrock)** if you want the AI Agent working before Docker.
