# Node Catalog — Nodes for an AI-First Workflow Builder

The full menu of **node types (boxes)** for this platform, in the spirit of **n8n, Langflow, Flowise, and Dify**.
Nothing is dropped — this is the complete list, **reorganized** into clear categories with the agreed additions
folded in (Start/End, split AI, first-class Knowledge, Variables, Tool Calling, a dedicated Database category,
Parallel, Retry, Webhook Response, Execute Workflow).

**Status key**
- ✅ **Have it** — exists today (one of the current 11 nodes), some to evolve.
- ⭐ **MVP** — foundational; part of the core catalog.
- ➕ **Later** — useful, added once the core is stable.

> The app is **data-driven**: a new node is added by *describing* it (name, settings, what it does). No full
> rebuild per node.

**Category order:** Workflow · AI · Knowledge · Logic · Variables · Tools · Database · Data · Human — then the
preserved extras (Integrations, Utility).

---

## 1. Workflow (entry, exit & orchestration)

Every workflow visibly begins with **Start** and ends with **End**. *How* Start fires (manual, webhook, schedule…)
is a trigger mode.

| Node | What it does | Status |
|---|---|---|
| **Start** | The explicit entry point of every workflow | ✅ (current **Trigger** → reframed as **Start**) |
| **End** | Marks the finish and holds the final result/output | ✅ (**End**) |
| **Webhook Response** | Return a reply (e.g. `200 OK` + JSON body) to whoever triggered a webhook workflow | ⭐ |
| **Execute Workflow** (Call Workflow) | Run another whole workflow as one box, and get its result back (reuse) | ➕ |

**Trigger modes** (how Start fires):

| Node | What it does | Status |
|---|---|---|
| **Manual** | You press "Run" yourself | ✅ (mode of **Trigger**) |
| **Webhook** | Starts when an outside system sends a request | ⭐ |
| **Schedule / Cron** | Starts automatically on a timer | ⭐ |
| **Email trigger** | Starts when a new email arrives | ➕ (config exists in **Trigger**) |
| **Chat / Message input** | Starts from a chat message (AI chatbots) | ➕ |
| **Form input** | Starts from a simple form the user fills in | ➕ |

> **Webhook + Webhook Response** are a pair: one starts the workflow, the other sends the reply back.

---

## 2. AI (model · prompt · agent · parser — kept separate)

Modern builders separate the **model** from the **prompt** from the **agent**. We do the same.

| Node | What it does | Status |
|---|---|---|
| **Chat Model** | The AI model itself (Claude/Nova on Bedrock) — the "brain", no prompt baked in | ⭐ |
| **Prompt Template** | A reusable prompt with fill-in-the-blank variables | ⭐ |
| **AI Agent** | An AI that can reason and act, optionally using Tools | ✅ (**AI Agent** → evolve, Bedrock) |
| **Output Parser** | Forces the AI's answer into a clean shape (e.g., valid JSON) for the next node | ⭐ |
| **Memory** | Remember earlier messages in a conversation | ➕ |

Common chain: **Prompt Template → Chat Model → Output Parser → (e.g., HTTP Request)**.

---

## 3. Knowledge (the real RAG building blocks)

Split into the actual components instead of one vague "RAG search" box.

| Node | What it does | Status |
|---|---|---|
| **Embeddings** | Turn text into numbers so it can be searched by meaning | ⭐ |
| **Vector Store** | Store those numbers and search them | ⭐ |
| **Retriever** | Fetch the most relevant chunks for a question | ⭐ |
| **Knowledge Base** | A managed document collection to search over (ties the above together) | ⭐ (current **Knowledge Agent** maps here) |
| **Text splitter** | Break large documents into smaller chunks before embedding | ➕ |

---

## 4. Logic (control the path)

| Node | What it does | Status |
|---|---|---|
| **If** | Two outputs — **true** and **false**. The false branch *is* the "else" (no separate Else node needed) | ✅ (**Condition**) |
| **Switch / Router** | Choose one of *many* paths (more than true/false) | ⭐ |
| **Loop / Iterate** | Repeat steps for each item in a list | ✅ (**Loop**, needs real logic) |
| **Merge** | Combine several incoming paths into one | ✅ (**Merge**) |
| **Parallel** | Run several branches at the same time (fan-out), then continue | ⭐ |
| **Filter** | Keep only the items that match a rule | ⭐ |
| **Retry** | Re-run a step on failure (execution flow) | ➕ |
| **Error Handler** | Catch failures and do something (alert, fallback) — execution flow | ➕ |
| **Wait / Delay** | Pause for a set time before continuing | ➕ |
| **Split** | Break one item into several to process separately | ➕ |

> **Why no "Else" node?** An **If** node already has both a *true* and a *false* output, so the "else" is just the
> false branch. Same for **Switch**, which has one output per case plus a default. **Parallel** is fan-out (do many
> at once); **Merge** is fan-in (bring branches back together).

```
Customer ──► Parallel ──┬─► CRM   ─┐
                        ├─► Slack ─┼─► Merge
                        └─► Email ─┘
```

---

## 5. Variables (carry values across the workflow)

Used in almost every real workflow — first-class here.

| Node | What it does | Status |
|---|---|---|
| **Set Variable** | Store a value under a name to use later | ⭐ |
| **Get Variable** | Read a value stored earlier | ⭐ |
| **Template** | Build *any* text by filling in variables — prompts, JSON, emails, SQL, API payloads (not just plain text) | ⭐ |

---

## 6. Tools (reach out and *do* things)

| Node | What it does | Status |
|---|---|---|
| **HTTP Request** | Call *any* web API — one box covers thousands of services | ⭐⭐ (highest value) |
| **MCP Tool** | Call an external tool via the MCP standard | ⭐ (stub exists) |
| **Tool Calling** | A reusable "tool" definition an **AI Agent** can invoke — **separate** from the Agent so it's shareable | ⭐ |
| **Code** | Run a small custom script for anything else (the escape hatch) | ⭐ |

> **Tool Calling is its own node**, not hidden inside AI Agent — so the same tool can be reused by many agents.

---

## 7. Database (first-class — not a "tool")

Databases are core citizens with their own operations, each becoming a distinct executor.

| Node | What it does | Status |
|---|---|---|
| **Query** | Read rows / documents | ⭐ |
| **Insert** | Add new records | ⭐ |
| **Update** | Change existing records | ⭐ |
| **Delete** | Remove records | ⭐ |
| **Execute SQL** | Run a raw SQL statement for anything the above don't cover | ➕ |

---

## 8. Data (shape & move data)

| Node | What it does | Status |
|---|---|---|
| **JSON** | Parse / build JSON — almost every API returns JSON | ⭐ |
| **Read File** | Load a file | ⭐ |
| **Write File** | Save a file | ⭐ |
| **Set / Edit Fields** | Add, rename, or change values | ➕ |
| **Upload / Download** | Move files to/from cloud storage (e.g., S3) | ➕ |
| **Aggregate / Summarize** | Combine many items into totals or a single result | ➕ |
| **Sort / Deduplicate** | Order items or remove duplicates | ➕ |

> **File types later:** Read/Write File will branch into dedicated executors — **PDF · CSV · Excel · Word · Image** —
> since each is handled differently internally.

---

## 9. Human

| Node | What it does | Status |
|---|---|---|
| **Human Approval** | Pause and wait for a person to Approve/Reject, then continue | ✅ (**Human Approval**) |
| **Manual input** | Pause and ask a person to type/choose something | ➕ |

---

## 10. Integrations (kept — optional convenience wrappers, post-MVP)

Not foundational: the core nodes (**HTTP Request · Database · Read/Write File · Code · MCP Tool**) already reach
these. Kept in the catalog and added later as friendly one-click wrappers on top of HTTP Request.

| Node | What it does | Status |
|---|---|---|
| **Send Email** | Send an email out | ➕ |
| **Slack** | Post a message to Slack | ✅ (**Slack Agent**, mock → later HTTP wrapper) |
| **CRM lookup** | Read/update customer records (Salesforce, HubSpot…) | ✅ (**CRM Agent**, mock → later wrapper) |
| **Email Agent** | Read/classify incoming email | ✅ (**Email Agent**, mock → later wrapper) |
| **Google Sheets / Airtable** | Read/write a spreadsheet | ➕ |

---

## 11. Utility (kept — canvas & housekeeping only)

Execution-flow helpers (**Retry**, **Error Handler**) now live under **Logic**. Utility keeps only cosmetic/organizing nodes.

| Node | What it does | Status |
|---|---|---|
| **Log** | Print a message during a run | ➕ |
| **Comment** | Leave a comment on the canvas | ➕ |
| **Note** | A sticky note for documentation | ➕ |
| **No-op / Passthrough** | Does nothing — handy for organizing the canvas | ➕ |

---

## What this project has today (the 11 built-in nodes)

| Node | New category | Real or sample data? |
|---|---|---|
| Trigger | Workflow → **Start** | starts the flow |
| AI Agent | AI → **AI Agent** | **real** LLM call (moving to Bedrock) |
| Email Agent | Integrations | sample data |
| CRM Agent | Integrations | sample data |
| Knowledge Agent | Knowledge → **Knowledge Base** | sample data |
| Slack Agent | Integrations | sample data |
| Condition | Logic → **If** | works (basic) |
| Loop | Logic → **Loop** | placeholder (needs real logic) |
| Merge | Logic → **Merge** | works |
| Human Approval | Human → **Human Approval** | works (pause/resume) |
| End | Workflow → **End** | works |

---

## Final MVP (the frozen core node set)

```
Workflow    Start · End
AI          Chat Model · Prompt Template · AI Agent · Output Parser
Knowledge   Embeddings · Retriever · Vector Store · Knowledge Base
Logic       If · Switch · Loop · Merge · Parallel · Filter
Variables   Set Variable · Get Variable · Template
Tools       HTTP Request · MCP Tool · Tool Calling · Code
Database    Query · Insert · Update · Delete
Data        JSON · Read File · Write File
Human       Human Approval
```

## Build order (most value first — Files & Knowledge grouped)

1. ⭐ **Workflow** — Start · End (+ trigger modes, Webhook Response).
2. ⭐ **Variables** — Set / Get Variable · Template (the data plumbing everything leans on).
3. ⭐ **AI** — Chat Model · Prompt Template · AI Agent · Output Parser (the AI core, cleanly separated).
4. ⭐ **Logic** — If · Switch · Loop · Merge · Parallel · Filter (full flow control).
5. ⭐ **Tools + Database** — HTTP Request · Database (Query/Insert/Update/Delete) · Code · MCP Tool · Tool Calling.
6. ⭐ **Files + Knowledge** — Read/Write File → Embeddings → Vector Store → Retriever → Knowledge Base (files feed RAG, so they belong together).
7. ➕ **Integrations + Utility** — Slack, Email, Sheets wrappers; Log/Comment/Note/No-op — once the core is stable.

> For the full roadmap and how these fit the architecture, see [`.claude/plans/01-plan.md`](../.claude/plans/01-plan.md).
