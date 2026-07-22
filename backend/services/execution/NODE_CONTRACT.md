# The Node Contract

How a node type is defined, resolved, and executed. Read this before adding a new node.

## The three pieces

A node type is the sum of three things:

| Piece | Where it lives | Role |
|---|---|---|
| **Definition** | Mongo `definitions` collection, seeded from `services/definitions_seed.py` | Metadata: `key`, `name`, `ui_schema` (the config form), `schema`, `validation`, `icon`/`color`, and `execution` (which executor runs it). |
| **Executor** | `services/execution/builtin_executors.py` (registered via `@register_executor("<kind>")`) | The code that runs. Receives **only** an `ExecutionContext`; returns the node's output. |
| **Config schema** | `ui_schema` + `validation` on the Definition | Drives the frontend form and the pre-run required-field check. |

The Definition names an **executor kind** (`execution.kind`); the executor registry (`services/execution/base.py`) maps that kind to an executor instance. A node on the canvas carries `data.nodeType` (matches a Definition `key`) and `data.config` (the user's field values).

## Execution flow (one node)

```
WorkflowOrchestrator (executor.py)
  └─ ExecutionPlanner.run_node(node, ctx)
       1. resolve_definition(nodeType)            → Definition (or a python_builtin fallback)
       2. derive_input(ctx, node)                 → predecessor outputs
       3. ctx.begin_node(node, defn, config, in)  → sets the current frame; invalidates the CE cache
       4. ContextEngine.resolve_value(config)     → expands {{namespace.path}} tokens
       5. validate(defn, resolved_config)         → checks validation.required
       6. select_executor(defn.execution.kind)    → Executor instance
       7. executor.execute(ctx)                    → the node's output
       8. ctx.end_node()
```

The orchestrator then records the output (`ctx.set_node_output`), the status, and persists both to the execution document.

## What an executor may touch

Executors read their working set from the **current frame** on the context and nothing else:

- `ctx.current_definition`, `ctx.current_config` (already expression-resolved), `ctx.current_input`
- `ctx.set_variable(k, v)` / `ctx.get_variable(k)` — the durable `var.*` / `shared.*` store (persisted per node and restored on resume)
- return value → becomes the node's output (readable downstream as `{{node_outputs.<id>}}`)

Executors must **not** inspect workflow structure, predecessors, edges, or storage — that's the orchestrator/planner's job.

## Expression namespaces (read side)

`{{namespace.path}}` in any config value resolves through a Provider (`services/execution/providers/`):

| Namespace | Resolves to |
|---|---|
| `workflow.*` | workflow metadata |
| `node.*` / `node_outputs.*` | a prior node's output |
| `execution.*` | execution metadata |
| `runtime.*` | runtime values |
| `input.*` | this node's input (predecessor output) |
| `var.*` / `shared.*` | the variables store (`ctx.variables`) |

New namespaces are added by subclassing `ContextProviderBase` and registering in `ExecutionPlanner.build_context_engine` — the engine is never modified.

## Status lifecycle

Canonical values live in `services/execution/status.py`.

- **Node:** `pending` (implicit — absent from `node_status`) → `running` → `success` | `failed` | `skipped` (or `awaiting_approval` for a paused approval node).
- **Execution:** `running` → `paused` (human approval) → `success` | `failed`.

On failure: the node is marked `failed` with a structured error (`{node_id, node_label, type, message, timestamp}` pushed to the execution's `errors[]`), every node reachable only through failed/skipped predecessors is marked `skipped`, and the execution ends `failed` with the last error's message.

## Adding a new node type — checklist

1. Add a Definition in `definitions_seed.py` (`key`, `ui_schema`, `execution.kind` + `handler`). Set `validation.required` for must-have fields.
2. Provide the executor: reuse `python_builtin` (add a handler in `agents_runtime.REGISTRY`) or register a new `execution.kind` in `builtin_executors.py`.
3. Restart — `seed_definitions` upserts the built-in and refreshes system-managed fields.
