import React from "react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useThemeStore } from "@/store/themeStore";
import { Save, Play, Moon, Sun, ArrowLeft, Undo2, Redo2, Workflow as WorkflowIcon, Terminal, Download, Upload, History, Share2 } from "lucide-react";

export default function TopNav({ workflowName, onNameChange, onSave, onRun, onUndo, onRedo, onToggleLogs, onExport, onImport, onOpenHistory, onShare, running }) {
  const theme = useThemeStore((s) => s.theme);
  const toggle = useThemeStore((s) => s.toggle);

  return (
    <header
      data-testid="top-nav"
      className="h-14 border-b border-border bg-card flex items-center justify-between px-3 z-40 shrink-0"
    >
      <div className="flex items-center gap-2 min-w-0">
        <Link
          to="/workflows"
          data-testid="back-to-workflows"
          className="h-9 w-9 inline-flex items-center justify-center rounded-md hover:bg-secondary"
        >
          <ArrowLeft size={16} />
        </Link>
        <div className="flex items-center gap-2 px-2">
          <div className="w-7 h-7 rounded-md bg-foreground text-background flex items-center justify-center">
            <WorkflowIcon size={15} strokeWidth={2.5} />
          </div>
          <span className="text-sm font-semibold tracking-tight hidden sm:block">Agentic Flow</span>
          <span className="text-xs text-muted-foreground hidden sm:block">/</span>
        </div>
        <Input
          data-testid="workflow-name-input"
          value={workflowName}
          onChange={(e) => onNameChange(e.target.value)}
          className="h-9 w-64 max-w-[260px] border-0 bg-transparent text-sm font-medium focus-visible:ring-1 focus-visible:ring-ring"
          placeholder="Untitled workflow"
        />
      </div>

      <div className="flex items-center gap-1.5">
        <Button
          variant="ghost"
          size="icon"
          onClick={onUndo}
          data-testid="btn-undo"
          className="h-9 w-9"
          title="Undo (Cmd+Z)"
        >
          <Undo2 size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onRedo}
          data-testid="btn-redo"
          className="h-9 w-9"
          title="Redo (Cmd+Shift+Z)"
        >
          <Redo2 size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onToggleLogs}
          data-testid="btn-toggle-logs"
          className="h-9 w-9"
          title="Logs"
        >
          <Terminal size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onOpenHistory}
          data-testid="btn-history"
          className="h-9 w-9"
          title="Execution History"
        >
          <History size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onExport}
          data-testid="btn-export"
          className="h-9 w-9"
          title="Export JSON"
        >
          <Download size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onImport}
          data-testid="btn-import"
          className="h-9 w-9"
          title="Import JSON"
        >
          <Upload size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={onShare}
          data-testid="btn-share"
          className="h-9 w-9"
          title="Share read-only link"
        >
          <Share2 size={15} />
        </Button>
        <Button
          variant="ghost"
          size="icon"
          onClick={toggle}
          data-testid="theme-toggle"
          className="h-9 w-9"
          title="Theme"
        >
          {theme === "dark" ? <Sun size={15} /> : <Moon size={15} />}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={onSave}
          data-testid="btn-save-workflow"
          className="h-9"
        >
          <Save size={14} className="mr-1.5" />
          Save
        </Button>
        <Button
          size="sm"
          onClick={onRun}
          disabled={running}
          data-testid="btn-run-workflow"
          className="h-9 bg-emerald-600 hover:bg-emerald-500 text-white"
        >
          <Play size={14} className="mr-1.5" />
          {running ? "Running..." : "Run"}
        </Button>
      </div>
    </header>
  );
}
