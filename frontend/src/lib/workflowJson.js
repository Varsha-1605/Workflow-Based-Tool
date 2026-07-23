// Portable workflow JSON — the format used by Export / Import.
//
// It is deliberately NOT the canvas format. The canvas (and MongoDB) keep React
// Flow's shape: measured sizes, absolute positions, selection state. None of
// that describes the workflow, so none of it is written to the file.
//
// What the file keeps is what a person needs to read the flow: the nodes in
// execution order, each with its label/type/settings, and an edge list numbered
// along the same walk. Ids are derived from the node type so `source` and
// `target` are self-describing.
//
// The round-trip is intentionally lossy: layout is not stored, so importing
// re-derives positions from the graph. Never use this shape as the save format.

export const WORKFLOW_JSON_VERSION = 1;

// Layout used when rebuilding a canvas from a file that carries no positions.
const COL_WIDTH = 280;
const ROW_HEIGHT = 180;
const ORIGIN = { x: 48, y: 200 };

/** Node types renamed over time. Old files heal on import. */
const NODE_TYPE_ALIASES = { trigger: "start" };

// Order branches are written in. `true` before `false` reads the way people
// describe a branch; alphabetical would invert it. Unlisted handles keep the
// order they were drawn in (Array.prototype.sort is stable).
const HANDLE_ORDER = ["out", "true", "false"];
const handleRank = (h) => {
  const i = HANDLE_ORDER.indexOf(String(h ?? "out"));
  return i === -1 ? HANDLE_ORDER.length : i;
};

const canonicalNodeType = (t) => NODE_TYPE_ALIASES[t] || t;

/**
 * Order nodes the way the workflow runs: start at the nodes with no incoming
 * edge, follow each node's outgoing edges in port order, and emit a node only
 * once every branch feeding it has been emitted (so a Merge lands after its
 * feeders, not in the middle of the first branch).
 *
 * Cycles can't occur in a valid workflow, but a malformed file could contain
 * one — the `remaining` drain at the end guarantees termination and keeps
 * orphans rather than silently dropping them.
 */
function orderNodesByFlow(nodes, edges) {
  const byId = new Map(nodes.map((n) => [n.id, n]));
  const outgoing = new Map(nodes.map((n) => [n.id, []]));
  const pendingInputs = new Map(nodes.map((n) => [n.id, 0]));

  for (const e of edges) {
    if (!byId.has(e.source) || !byId.has(e.target)) continue; // dangling edge
    outgoing.get(e.source).push(e);
    pendingInputs.set(e.target, pendingInputs.get(e.target) + 1);
  }

  // Roots first, in their existing order, so a graph with several entry points
  // stays deterministic.
  const queue = nodes.filter((n) => pendingInputs.get(n.id) === 0).map((n) => n.id);
  const ordered = [];
  const seen = new Set();

  while (queue.length) {
    const id = queue.shift();
    if (seen.has(id)) continue;
    seen.add(id);
    ordered.push(byId.get(id));

    // Named ports (a Condition's true/false) are followed in handle order, so
    // the true branch is written before the false branch.
    const outs = [...outgoing.get(id)].sort(
      (a, b) => handleRank(a.sourceHandle) - handleRank(b.sourceHandle)
    );
    for (const e of outs) {
      pendingInputs.set(e.target, pendingInputs.get(e.target) - 1);
      if (pendingInputs.get(e.target) <= 0) queue.push(e.target);
    }
  }

  // Anything left is in a cycle or unreachable — keep it, at the end.
  for (const n of nodes) if (!seen.has(n.id)) ordered.push(n);
  return ordered;
}

/** Stable, readable id per node: its type, suffixed only when the type repeats. */
function buildIdMap(orderedNodes) {
  const used = new Map();
  const map = new Map();
  for (const n of orderedNodes) {
    const base = canonicalNodeType(n.data?.nodeType) || "node";
    const seen = (used.get(base) || 0) + 1;
    used.set(base, seen);
    map.set(n.id, seen === 1 ? base : `${base}_${seen}`);
  }
  return map;
}

// Longest chain written out in full before it gets abbreviated.
const SUMMARY_MAX_STEPS = 8;

/**
 * One-line summary of the flow, from the node labels in execution order.
 * Used only when the workflow has no description of its own — it says what the
 * workflow does step by step, never why it exists.
 */
function summarise(orderedNodes) {
  const labels = orderedNodes.map((n) => n.data?.label || n.data?.nodeType || "?");
  if (labels.length <= SUMMARY_MAX_STEPS) return labels.join(" → ");
  // Long flows: keep both ends, which are the parts that identify it.
  const head = labels.slice(0, SUMMARY_MAX_STEPS - 2).join(" → ");
  return `${head} → … → ${labels[labels.length - 1]} (${labels.length} steps)`;
}

/**
 * Canvas state -> portable JSON.
 * @returns the object to serialise; caller does the JSON.stringify.
 */
export function toWorkflowJson({ name, description = "", nodes = [], edges = [] }) {
  const ordered = orderNodesByFlow(nodes, edges);
  const ids = buildIdMap(ordered);

  // Edges follow the same walk, so e1 is the first hop of the flow.
  const position = new Map(ordered.map((n, i) => [n.id, i]));
  const orderedEdges = edges
    .filter((e) => ids.has(e.source) && ids.has(e.target))
    .sort(
      (a, b) =>
        position.get(a.source) - position.get(b.source) ||
        position.get(a.target) - position.get(b.target)
    );

  return {
    version: WORKFLOW_JSON_VERSION,
    name,
    // A workflow saved without a description still gets a readable one-liner,
    // so no exported file is anonymous.
    description: description?.trim() || summarise(ordered),
    nodes: ordered.map((n) => ({
      id: ids.get(n.id),
      data: {
        label: n.data?.label ?? "",
        nodeType: canonicalNodeType(n.data?.nodeType),
        config: n.data?.config ?? {},
      },
    })),
    edges: orderedEdges.map((e, i) => ({
      id: `e${i + 1}`,
      source: ids.get(e.source),
      // Branch routing lives here — the engine reads `true`/`false` off it, so
      // it is never defaulted away.
      sourceHandle: e.sourceHandle ?? "out",
      target: ids.get(e.target),
      targetHandle: e.targetHandle ?? "in",
    })),
  };
}

/** Place nodes left-to-right by depth from the entry node(s). */
function derivePositions(nodes, edges) {
  const incoming = new Map(nodes.map((n) => [n.id, []]));
  for (const e of edges) if (incoming.has(e.target)) incoming.get(e.target).push(e.source);

  const depth = new Map();
  const depthOf = (id, guard = new Set()) => {
    if (depth.has(id)) return depth.get(id);
    if (guard.has(id)) return 0; // cycle guard
    guard.add(id);
    const parents = incoming.get(id) || [];
    const d = parents.length ? Math.max(...parents.map((p) => depthOf(p, guard))) + 1 : 0;
    depth.set(id, d);
    return d;
  };

  const perColumn = new Map();
  const positions = new Map();
  for (const n of nodes) {
    const col = depthOf(n.id);
    const row = perColumn.get(col) || 0;
    perColumn.set(col, row + 1);
    positions.set(n.id, {
      x: ORIGIN.x + col * COL_WIDTH,
      y: ORIGIN.y + row * ROW_HEIGHT,
    });
  }
  return positions;
}

/**
 * Portable JSON -> canvas state.
 * Throws on a file that would import into a broken graph, so the failure is
 * visible at import time rather than at run time.
 *
 * @param data parsed file contents
 * @param knownTypes optional list of node types from the catalog; when given,
 *                   unknown types are rejected instead of importing as blanks.
 */
export function fromWorkflowJson(data, knownTypes = null) {
  if (!data || !Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
    throw new Error("Not a workflow file — expected `nodes` and `edges` arrays.");
  }
  if (data.version != null && data.version > WORKFLOW_JSON_VERSION) {
    throw new Error(
      `File is version ${data.version}; this app reads up to ${WORKFLOW_JSON_VERSION}.`
    );
  }

  const seenIds = new Set();
  const nodes = data.nodes.map((n, i) => {
    if (!n?.id) throw new Error(`Node #${i + 1} has no id.`);
    if (seenIds.has(n.id)) throw new Error(`Duplicate node id "${n.id}".`);
    seenIds.add(n.id);

    // `nodeType` is authoritative; fall back to the id (minus any `_2` suffix)
    // so files written without it still load.
    const raw = n.data?.nodeType || String(n.id).replace(/_\d+$/, "");
    const nodeType = canonicalNodeType(raw);
    if (knownTypes && !knownTypes.includes(nodeType)) {
      throw new Error(`Node "${n.id}" has unknown type "${nodeType}".`);
    }
    return {
      id: n.id,
      type: "agentic",
      position: { x: 0, y: 0 }, // replaced below
      data: {
        label: n.data?.label || nodeType,
        nodeType,
        config: n.data?.config || {},
      },
    };
  });

  const seenEdgeIds = new Set();
  const edges = data.edges.map((e, i) => {
    if (!seenIds.has(e?.source) || !seenIds.has(e?.target)) {
      throw new Error(
        `Edge "${e?.id || i + 1}" references a missing node (${e?.source} -> ${e?.target}).`
      );
    }
    const id = e.id && !seenEdgeIds.has(e.id) ? e.id : `e${i + 1}`;
    seenEdgeIds.add(id);
    return {
      id,
      source: e.source,
      sourceHandle: e.sourceHandle ?? "out",
      target: e.target,
      targetHandle: e.targetHandle ?? "in",
      type: "smoothstep",
    };
  });

  const positions = derivePositions(nodes, edges);
  for (const n of nodes) n.position = positions.get(n.id);

  return { name: data.name, description: data.description || "", nodes, edges };
}
