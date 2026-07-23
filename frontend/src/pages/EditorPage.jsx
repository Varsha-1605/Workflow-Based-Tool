import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  ReactFlowProvider,
  useReactFlow,
} from "reactflow";
import "reactflow/dist/style.css";
import { useFlowStore } from "@/store/flowStore";
import { api } from "@/services/api";
import { toast } from "sonner";
import TopNav from "@/components/TopNav";
import NodePalette from "@/components/NodePalette";
import ConfigPanel from "@/components/ConfigPanel";
import LogsPanel from "@/components/LogsPanel";
import AgenticNode from "@/components/AgenticNode";
import HistoryDrawer from "@/components/HistoryDrawer";
import { toWorkflowJson, fromWorkflowJson } from "@/lib/workflowJson";

const nodeTypes = { agentic: AgenticNode };

function EditorInner() {
  const { id } = useParams();
  const navigate = useNavigate();
  const reactFlowWrapper = useRef(null);
  const { screenToFlowPosition, getViewport, setViewport } = useReactFlow();

  const [workflow, setWorkflow] = useState(null);
  const [workflowName, setWorkflowName] = useState("");
  const [logsOpen, setLogsOpen] = useState(true);
  const [historyOpen, setHistoryOpen] = useState(false);
  const fileInputRef = useRef(null);
  const [pendingApproval, setPendingApproval] = useState(null); // { nodeId, label }
  const [shareLink, setShareLink] = useState(null);

  const nodes = useFlowStore((s) => s.nodes);
  const edges = useFlowStore((s) => s.edges);
  const catalog = useFlowStore((s) => s.agentsCatalog);
  const onNodesChange = useFlowStore((s) => s.onNodesChange);
  const onEdgesChange = useFlowStore((s) => s.onEdgesChange);
  const onConnect = useFlowStore((s) => s.onConnect);
  const setGraph = useFlowStore((s) => s.setGraph);
  const selectNode = useFlowStore((s) => s.selectNode);
  const addNode = useFlowStore((s) => s.addNode);
  const setAgentsCatalog = useFlowStore((s) => s.setAgentsCatalog);
  const setLogs = useFlowStore((s) => s.setLogs);
  const setExecutionStatus = useFlowStore((s) => s.setExecutionStatus);
  const setNodeStatus = useFlowStore((s) => s.setNodeStatus);
  const setExecutionId = useFlowStore((s) => s.setExecutionId);
  const resetExecution = useFlowStore((s) => s.resetExecution);
  const undo = useFlowStore((s) => s.undo);
  const redo = useFlowStore((s) => s.redo);
  const executionStatus = useFlowStore((s) => s.executionStatus);
  const nodeStatus = useFlowStore((s) => s.nodeStatus);
  const executionId = useFlowStore((s) => s.executionId);

  // nodeType -> accent color, sourced from the Definition catalog (MiniMap).
  const typeColor = useMemo(
    () => Object.fromEntries((catalog || []).map((c) => [c.type, c.color || "#71717A"])),
    [catalog]
  );

  // Highlight running edges based on node status
  const styledEdges = edges.map((e) => {
    const sourceDone = nodeStatus[e.source] === "success";
    const targetRunning = nodeStatus[e.target] === "running" || nodeStatus[e.target] === "success";
    const animated = sourceDone && targetRunning;
    return { ...e, animated };
  });

  // Load workflow + catalog on mount
  useEffect(() => {
    Promise.all([api.getWorkflow(id), api.listAgents()])
      .then(([wf, catalog]) => {
        setWorkflow(wf);
        setWorkflowName(wf.name);
        setAgentsCatalog(catalog);
        setGraph({ nodes: wf.nodes, edges: wf.edges });
        if (wf.viewport) {
          setTimeout(() => setViewport(wf.viewport), 50);
        }
        resetExecution();
      })
      .catch((e) => {
        toast.error("Failed to load workflow");
        navigate("/workflows");
      });
  }, [id]); // eslint-disable-line

  // Drag-and-drop from palette
  const onDragOver = useCallback((event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
  }, []);

  const onDrop = useCallback(
    (event) => {
      event.preventDefault();
      const raw = event.dataTransfer.getData("application/agentic-node");
      if (!raw) return;
      const entry = JSON.parse(raw);
      const position = screenToFlowPosition({ x: event.clientX, y: event.clientY });
      addNode(entry, position);
    },
    [screenToFlowPosition, addNode]
  );

  const handleSave = async () => {
    try {
      const viewport = getViewport();
      await api.updateWorkflow(id, { name: workflowName, nodes, edges, viewport });
      toast.success("Workflow saved");
    } catch (e) {
      toast.error("Save failed: " + (e?.response?.data?.detail || e.message));
    }
  };

  const handleShare = async () => {
    try {
      const { share_token } = await api.share(id);
      const url = `${window.location.origin}/shared/${share_token}`;
      setShareLink(url);
      await navigator.clipboard.writeText(url).catch(() => {});
      toast.success("Share link copied to clipboard");
    } catch (e) {
      toast.error("Failed to create share link");
    }
  };

  const handleApprove = async () => {
    try {
      await api.approveExecution(executionId);
      setPendingApproval(null);
      toast.success("Approved — resuming");
    } catch (e) { toast.error("Approve failed"); }
  };
  const handleReject = async () => {
    try {
      await api.rejectExecution(executionId);
      setPendingApproval(null);
      toast.info("Rejected — resuming");
    } catch (e) { toast.error("Reject failed"); }
  };

  const handleRun = async () => {
    await handleSave();
    const v = await api.validate(id);
    if (!v.valid) {
      v.issues.forEach((iss) => toast.error(iss.message));
      return;
    }
    setLogsOpen(true);
    setLogs([]);
    setNodeStatus({});
    setExecutionStatus("running");
    try {
      const r = await api.startExecution(id);
      setExecutionId(r.execution_id);
      toast.info("Execution started");
    } catch (e) {
      setExecutionStatus("failed");
      toast.error("Execution failed to start");
    }
  };

  // Poll execution
  // Stream execution via SSE (replaces polling)
  useEffect(() => {
    if (!executionId || executionStatus !== "running") return;
    const es = new EventSource(api.streamExecutionUrl(executionId));
    es.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data);
        setLogs(data.logs || []);
        setNodeStatus(data.node_status || {});
        if (data.status === "paused" && data.pending_node_id) {
          setPendingApproval({ nodeId: data.pending_node_id, label: data.pending_node_label });
        } else if (data.status !== "paused") {
          setPendingApproval(null);
        }
        if (data.status === "success" || data.status === "failed") {
          setExecutionStatus(data.status);
          if (data.status === "success") toast.success("Workflow completed");
          else toast.error("Workflow failed: " + (data.error || "unknown error"));
          es.close();
        }
      } catch (e) { /* ignore parse errors */ }
    };
    es.onerror = () => { es.close(); };
    return () => es.close();
  }, [executionId, executionStatus, setLogs, setNodeStatus, setExecutionStatus]);

  // Export JSON
  const handleExport = () => {
    // Portable shape, not the canvas shape — see lib/workflowJson.js.
    const payload = toWorkflowJson({
      name: workflowName,
      description: workflow?.description || "",
      nodes,
      edges,
    });
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${workflowName.replace(/\s+/g, "_")}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Workflow exported");
  };

  const handleImport = () => fileInputRef.current?.click();

  const handleImportFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      const text = await file.text();
      // Rejects duplicate ids, dangling edges and unknown node types up front,
      // so a bad file fails here instead of at run time.
      const knownTypes = (catalog || []).map((c) => c.type);
      const imported = fromWorkflowJson(JSON.parse(text), knownTypes.length ? knownTypes : null);
      setWorkflowName(imported.name || workflowName);
      setGraph({ nodes: imported.nodes, edges: imported.edges });
      toast.success("Imported. Click Save to persist.");
    } catch (err) {
      toast.error("Import failed: " + err.message);
    } finally {
      e.target.value = "";
    }
  };

  // Keyboard shortcuts
  useEffect(() => {
    const handler = (e) => {
      const meta = e.metaKey || e.ctrlKey;
      if (meta && e.key === "s") { e.preventDefault(); handleSave(); }
      else if (meta && e.shiftKey && e.key.toLowerCase() === "z") { e.preventDefault(); redo(); }
      else if (meta && e.key.toLowerCase() === "z") { e.preventDefault(); undo(); }
      else if (meta && e.key === "Enter") { e.preventDefault(); handleRun(); }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }); // eslint-disable-line

  if (!workflow) {
    return <div className="h-full flex items-center justify-center text-muted-foreground">Loading…</div>;
  }

  return (
    <div className="h-full w-full grid grid-rows-[auto_1fr]">
      <TopNav
        workflowName={workflowName}
        onNameChange={setWorkflowName}
        onSave={handleSave}
        onRun={handleRun}
        onUndo={undo}
        onRedo={redo}
        onToggleLogs={() => setLogsOpen((v) => !v)}
        onExport={handleExport}
        onImport={handleImport}
        onOpenHistory={() => setHistoryOpen(true)}
        onShare={handleShare}
        running={executionStatus === "running"}
      />
      <input
        ref={fileInputRef}
        type="file"
        accept="application/json"
        className="hidden"
        onChange={handleImportFile}
        data-testid="import-file-input"
      />
      <div className="flex h-full overflow-hidden relative">
        <NodePalette />
        <div ref={reactFlowWrapper} className="flex-1 relative">
          {pendingApproval && (
            <div
              data-testid="approval-banner"
              className="absolute top-4 left-1/2 -translate-x-1/2 z-30 bg-yellow-500/15 border border-yellow-500/50 backdrop-blur-md rounded-lg px-4 py-3 flex items-center gap-3 shadow-lg"
            >
              <div className="text-sm">
                <span className="font-medium">Awaiting approval:</span>{" "}
                <span className="text-muted-foreground">{pendingApproval.label}</span>
              </div>
              <button
                onClick={handleApprove}
                data-testid="btn-approve"
                className="h-8 px-3 rounded-md text-xs font-medium bg-emerald-600 hover:bg-emerald-500 text-white"
              >Approve</button>
              <button
                onClick={handleReject}
                data-testid="btn-reject"
                className="h-8 px-3 rounded-md text-xs font-medium bg-red-600 hover:bg-red-500 text-white"
              >Reject</button>
            </div>
          )}
          {shareLink && (
            <div
              data-testid="share-banner"
              className="absolute top-4 right-4 z-30 bg-card border border-border rounded-lg px-4 py-3 shadow-lg max-w-md"
            >
              <div className="text-xs font-medium mb-1">Public share link (read-only)</div>
              <div className="flex items-center gap-2">
                <input
                  data-testid="share-link-input"
                  readOnly
                  value={shareLink}
                  className="flex-1 bg-secondary border border-border rounded-md px-2 py-1 text-xs font-mono"
                />
                <button
                  onClick={() => setShareLink(null)}
                  className="text-xs text-muted-foreground hover:text-foreground"
                >Close</button>
              </div>
            </div>
          )}
          <ReactFlow
            nodes={nodes}
            edges={styledEdges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            onNodeClick={(_, node) => selectNode(node.id)}
            onPaneClick={() => selectNode(null)}
            onDrop={onDrop}
            onDragOver={onDragOver}
            nodeTypes={nodeTypes}
            fitView={!workflow?.viewport}
            defaultViewport={workflow?.viewport}
            snapToGrid
            snapGrid={[16, 16]}
            defaultEdgeOptions={{ type: "smoothstep" }}
            proOptions={{ hideAttribution: true }}
          >
            <Background gap={16} size={1.2} color="var(--canvas-dots)" />
            <Controls position="bottom-right" />
            <MiniMap
              position="bottom-left"
              maskColor="rgba(0,0,0,0.08)"
              nodeColor={(n) => typeColor[n.data?.nodeType] || "#71717A"}
              pannable zoomable
            />
          </ReactFlow>
          <LogsPanel open={logsOpen} onClose={() => setLogsOpen(false)} />
        </div>
        <ConfigPanel />
        <HistoryDrawer
          open={historyOpen}
          onClose={() => setHistoryOpen(false)}
          workflowId={id}
        />
      </div>
    </div>
  );
}

export default function EditorPage() {
  return (
    <ReactFlowProvider>
      <EditorInner />
    </ReactFlowProvider>
  );
}
