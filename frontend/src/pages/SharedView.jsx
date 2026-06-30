import React, { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import ReactFlow, { Background, Controls, MiniMap, ReactFlowProvider } from "reactflow";
import "reactflow/dist/style.css";
import { api } from "@/services/api";
import AgenticNode from "@/components/AgenticNode";
import { Workflow as WorkflowIcon, Eye, Moon, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useThemeStore } from "@/store/themeStore";

const nodeTypes = { agentic: AgenticNode };

export default function SharedView() {
  const { token } = useParams();
  const [wf, setWf] = useState(null);
  const [error, setError] = useState(null);
  const theme = useThemeStore((s) => s.theme);
  const toggle = useThemeStore((s) => s.toggle);

  useEffect(() => {
    api.getShared(token)
      .then(setWf)
      .catch(() => setError("This share link is invalid or has been revoked."));
  }, [token]);

  if (error) {
    return (
      <div className="h-screen flex flex-col items-center justify-center text-center px-6">
        <WorkflowIcon size={36} className="text-muted-foreground mb-3" />
        <div className="text-lg font-semibold mb-1">Link not available</div>
        <div className="text-sm text-muted-foreground mb-4">{error}</div>
        <Link to="/workflows" className="text-sm underline">Go to workflows</Link>
      </div>
    );
  }

  if (!wf) {
    return <div className="h-screen flex items-center justify-center text-muted-foreground">Loading…</div>;
  }

  return (
    <ReactFlowProvider>
      <div className="h-screen w-screen grid grid-rows-[auto_1fr]" data-testid="shared-view">
        <header className="h-14 border-b border-border bg-card flex items-center justify-between px-4">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-md bg-foreground text-background flex items-center justify-center">
              <WorkflowIcon size={15} strokeWidth={2.5} />
            </div>
            <div>
              <div className="text-sm font-semibold tracking-tight">{wf.name}</div>
              <div className="text-[10px] text-muted-foreground uppercase tracking-wider flex items-center gap-1">
                <Eye size={10} /> Read-only · Shared via Agentic Flow
              </div>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Button variant="ghost" size="icon" onClick={toggle} className="h-9 w-9" data-testid="theme-toggle">
              {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
            </Button>
            <Link
              to="/workflows"
              className="text-xs border border-border rounded-md px-3 py-1.5 hover:bg-secondary"
            >Open Agentic Flow</Link>
          </div>
        </header>
        <div className="relative">
          <ReactFlow
            nodes={wf.nodes}
            edges={wf.edges}
            nodeTypes={nodeTypes}
            fitView
            nodesDraggable={false}
            nodesConnectable={false}
            elementsSelectable={false}
            zoomOnScroll
            panOnDrag
            proOptions={{ hideAttribution: true }}
            defaultViewport={wf.viewport}
          >
            <Background gap={16} size={1.2} color="var(--canvas-dots)" />
            <Controls position="bottom-right" showInteractive={false} />
            <MiniMap position="bottom-left" pannable zoomable />
          </ReactFlow>
        </div>
      </div>
    </ReactFlowProvider>
  );
}
