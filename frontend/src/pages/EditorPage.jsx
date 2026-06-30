import React, { useCallback, useEffect, useRef, useState } from "react";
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

const nodeTypes = { agentic: AgenticNode };

function EditorInner() {
  const { id } = useParams();
  const navigate = useNavigate();
  const reactFlowWrapper = useRef(null);
  const { screenToFlowPosition } = useReactFlow();

  const [workflow, setWorkflow] = useState(null);
  const [workflowName, setWorkflowName] = useState("");
  const [logsOpen, setLogsOpen] = useState(true);
  const [historyOpen, setHistoryOpen] = useState(false);
  const fileInputRef = useRef(null);

  const nodes = useFlowStore((s) => s.nodes);
  const edges = useFlowStore((s) => s.edges);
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
      await api.updateWorkflow(id, {
        name: workflowName,
        nodes,
        edges,
      });
      toast.success("Workflow saved");
    } catch (e) {
      toast.error("Save failed: " + (e?.response?.data?.detail || e.message));
    }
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
    const payload = { name: workflowName, nodes, edges, viewport: workflow?.viewport };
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
      const data = JSON.parse(text);
      if (!Array.isArray(data.nodes) || !Array.isArray(data.edges)) {
        toast.error("Invalid workflow JSON");
        return;
      }
      setWorkflowName(data.name || workflowName);
      setGraph({ nodes: data.nodes, edges: data.edges });
      toast.success("Imported. Click Save to persist.");
    } catch (err) {
      toast.error("Failed to parse JSON: " + err.message);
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
            fitView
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
              nodeColor={(n) => {
                const t = n.data?.nodeType;
                if (t === "trigger") return "#EAB308";
                if (["email_agent","crm_agent","knowledge_agent","slack_agent","ai_agent"].includes(t)) return "#3B82F6";
                if (["condition","loop","merge"].includes(t)) return "#F97316";
                return "#71717A";
              }}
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
