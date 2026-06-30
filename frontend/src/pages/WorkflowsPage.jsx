import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "@/services/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useThemeStore } from "@/store/themeStore";
import { toast } from "sonner";
import {
  Workflow as WorkflowIcon,
  Plus,
  Copy,
  Trash2,
  Moon,
  Sun,
  Clock,
  ChevronRight,
  Search,
} from "lucide-react";

export default function WorkflowsPage() {
  const navigate = useNavigate();
  const [workflows, setWorkflows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");
  const [newName, setNewName] = useState("");
  const theme = useThemeStore((s) => s.theme);
  const toggle = useThemeStore((s) => s.toggle);

  const refresh = async () => {
    setLoading(true);
    try {
      const data = await api.listWorkflows();
      setWorkflows(data);
    } catch (e) {
      toast.error("Failed to load workflows");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { refresh(); }, []);

  const handleCreate = async () => {
    const name = (newName || "Untitled Workflow").trim();
    try {
      const wf = await api.createWorkflow({
        name,
        description: "",
        nodes: [
          { id: "n1", type: "agentic", position: { x: 120, y: 200 },
            data: { label: "Trigger", nodeType: "trigger",
              config: { trigger_type: "manual", payload: '{"hello":"world"}' } } },
          { id: "n2", type: "agentic", position: { x: 480, y: 200 },
            data: { label: "End", nodeType: "end", config: {} } },
        ],
        edges: [{ id: "e1", source: "n1", target: "n2", type: "smoothstep" }],
      });
      toast.success("Workflow created");
      navigate(`/workflows/${wf.id}`);
    } catch (e) {
      toast.error("Create failed");
    }
  };

  const handleDuplicate = async (id, e) => {
    e.stopPropagation();
    await api.duplicateWorkflow(id);
    toast.success("Duplicated");
    refresh();
  };

  const handleDelete = async (id, e) => {
    e.stopPropagation();
    if (!window.confirm("Delete this workflow?")) return;
    await api.deleteWorkflow(id);
    toast.success("Deleted");
    refresh();
  };

  const filtered = workflows.filter((w) => !q || w.name.toLowerCase().includes(q.toLowerCase()));

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="h-14 border-b border-border bg-card flex items-center justify-between px-6">
        <div className="flex items-center gap-2.5">
          <div className="w-8 h-8 rounded-md bg-foreground text-background flex items-center justify-center">
            <WorkflowIcon size={16} strokeWidth={2.5} />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-tight">Agentic Flow</div>
            <div className="text-[10px] text-muted-foreground uppercase tracking-wider">workflow studio</div>
          </div>
        </div>
        <Button
          variant="ghost"
          size="icon"
          onClick={toggle}
          data-testid="theme-toggle"
          className="h-9 w-9"
        >
          {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
        </Button>
      </header>

      <main className="max-w-6xl mx-auto px-6 py-10">
        <div className="mb-8">
          <div className="text-[11px] uppercase tracking-[0.18em] text-muted-foreground mb-2">
            Workspace
          </div>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
            Your AI Workflows
          </h1>
          <p className="text-sm text-muted-foreground mt-2 max-w-xl">
            Visually compose agentic AI pipelines. Drag nodes, connect them, and watch
            them execute in real time.
          </p>
        </div>

        <div className="flex items-center gap-3 mb-6">
          <div className="relative flex-1 max-w-sm">
            <Search size={14} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <Input
              data-testid="workflows-search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search workflows..."
              className="pl-8 h-9"
            />
          </div>
          <div className="flex-1" />
          <Input
            data-testid="new-workflow-name"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="New workflow name"
            className="h-9 w-56"
          />
          <Button
            data-testid="create-workflow-btn"
            onClick={handleCreate}
            className="h-9"
          >
            <Plus size={14} className="mr-1.5" />
            New Workflow
          </Button>
        </div>

        {loading ? (
          <div className="text-muted-foreground">Loading…</div>
        ) : filtered.length === 0 ? (
          <div className="border border-dashed border-border rounded-lg p-12 text-center">
            <WorkflowIcon size={28} className="mx-auto text-muted-foreground mb-3" />
            <div className="text-base font-medium mb-1">No workflows yet</div>
            <div className="text-sm text-muted-foreground mb-4">
              Create your first workflow to get started.
            </div>
            <Button onClick={handleCreate}>
              <Plus size={14} className="mr-1.5" /> Create workflow
            </Button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map((w) => (
              <div
                key={w.id}
                data-testid={`workflow-card-${w.id}`}
                onClick={() => navigate(`/workflows/${w.id}`)}
                className="group cursor-pointer border border-border rounded-lg bg-card hover:bg-secondary p-5 transition-colors"
              >
                <div className="flex items-start justify-between mb-3">
                  <div className="w-9 h-9 rounded-md bg-foreground text-background flex items-center justify-center">
                    <WorkflowIcon size={16} strokeWidth={2.25} />
                  </div>
                  <ChevronRight size={16} className="text-muted-foreground opacity-0 group-hover:opacity-100 transition-opacity" />
                </div>
                <div className="text-base font-semibold tracking-tight mb-1 truncate">{w.name}</div>
                <div className="text-xs text-muted-foreground line-clamp-2 min-h-[2.4em]">
                  {w.description || "No description"}
                </div>
                <div className="mt-4 flex items-center justify-between">
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground flex items-center gap-1.5">
                    <Clock size={11} />
                    {new Date(w.updated_at).toLocaleDateString()}
                    <span className="ml-2">{w.nodes?.length || 0} nodes</span>
                  </div>
                  <div className="flex items-center gap-0.5">
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7"
                      onClick={(e) => handleDuplicate(w.id, e)}
                      data-testid={`duplicate-${w.id}`}
                    >
                      <Copy size={13} />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 hover:text-destructive"
                      onClick={(e) => handleDelete(w.id, e)}
                      data-testid={`delete-${w.id}`}
                    >
                      <Trash2 size={13} />
                    </Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
