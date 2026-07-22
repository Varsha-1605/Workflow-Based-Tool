import { create } from "zustand";
import {
  addEdge,
  applyEdgeChanges,
  applyNodeChanges,
} from "reactflow";

export const useFlowStore = create((set, get) => ({
  nodes: [],
  edges: [],
  selectedNodeId: null,
  agentsCatalog: [],
  nodeStatus: {},        // { [nodeId]: 'running'|'success'|'failed' }
  runningEdges: new Set(),
  executionId: null,
  logs: [],
  executionStatus: "idle", // idle | running | success | failed
  history: [],
  future: [],

  setAgentsCatalog: (c) => set({ agentsCatalog: c }),

  setGraph: ({ nodes, edges }) => set({ nodes, edges, history: [], future: [] }),
  resetExecution: () => set({ nodeStatus: {}, runningEdges: new Set(), logs: [], executionStatus: "idle", executionId: null }),
  setNodeStatus: (status) => set({ nodeStatus: status }),
  setLogs: (logs) => set({ logs }),
  setExecutionStatus: (s) => set({ executionStatus: s }),
  setExecutionId: (id) => set({ executionId: id }),

  pushHistory: () => {
    const { nodes, edges, history } = get();
    set({ history: [...history.slice(-30), { nodes, edges }], future: [] });
  },
  undo: () => {
    const { history, nodes, edges, future } = get();
    if (!history.length) return;
    const prev = history[history.length - 1];
    set({ nodes: prev.nodes, edges: prev.edges, history: history.slice(0, -1), future: [...future, { nodes, edges }] });
  },
  redo: () => {
    const { future, nodes, edges, history } = get();
    if (!future.length) return;
    const next = future[future.length - 1];
    set({ nodes: next.nodes, edges: next.edges, future: future.slice(0, -1), history: [...history, { nodes, edges }] });
  },

  onNodesChange: (changes) => set({ nodes: applyNodeChanges(changes, get().nodes) }),
  onEdgesChange: (changes) => set({ edges: applyEdgeChanges(changes, get().edges) }),
  onConnect: (conn) => {
    get().pushHistory();
    set({
      edges: addEdge(
        { ...conn, type: "smoothstep", id: `e-${conn.source}-${conn.target}-${Date.now()}` },
        get().edges
      ),
    });
  },

  addNode: (catalogEntry, position) => {
    get().pushHistory();
    const id = `n-${Date.now()}`;
    const defaultConfig = {};
    (catalogEntry.config_schema || []).forEach((f) => {
      if (f.default !== undefined) defaultConfig[f.key] = f.default;
    });
    const newNode = {
      id,
      type: "agentic",
      position,
      data: {
        label: catalogEntry.label,
        nodeType: catalogEntry.type,
        config: defaultConfig,
      },
    };
    set({ nodes: [...get().nodes, newNode], selectedNodeId: id });
  },

  selectNode: (id) => set({ selectedNodeId: id }),

  updateNodeData: (id, patch) => {
    get().pushHistory();
    set({
      nodes: get().nodes.map((n) =>
        n.id === id ? { ...n, data: { ...n.data, ...patch } } : n
      ),
    });
  },

  updateNodeConfig: (id, configPatch) => {
    get().pushHistory();
    set({
      nodes: get().nodes.map((n) =>
        n.id === id
          ? { ...n, data: { ...n.data, config: { ...n.data.config, ...configPatch } } }
          : n
      ),
    });
  },

  // Replace a node's config wholesale (used when a change also prunes fields
  // that became hidden — e.g. switching Start mode to manual drops payload).
  setNodeConfig: (id, config) => {
    get().pushHistory();
    set({
      nodes: get().nodes.map((n) =>
        n.id === id ? { ...n, data: { ...n.data, config } } : n
      ),
    });
  },

  deleteSelected: () => {
    const { selectedNodeId, nodes, edges } = get();
    if (!selectedNodeId) return;
    get().pushHistory();
    set({
      nodes: nodes.filter((n) => n.id !== selectedNodeId),
      edges: edges.filter((e) => e.source !== selectedNodeId && e.target !== selectedNodeId),
      selectedNodeId: null,
    });
  },
}));
