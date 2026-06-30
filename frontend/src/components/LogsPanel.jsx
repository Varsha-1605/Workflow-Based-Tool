import React from "react";
import { useFlowStore } from "@/store/flowStore";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Terminal, AlertTriangle, CheckCircle2, Info, X } from "lucide-react";
import { Button } from "@/components/ui/button";

const LEVEL_ICON = {
  info: { Icon: Info, cls: "text-blue-500" },
  success: { Icon: CheckCircle2, cls: "text-emerald-500" },
  error: { Icon: AlertTriangle, cls: "text-red-500" },
  warn: { Icon: AlertTriangle, cls: "text-yellow-500" },
};

export default function LogsPanel({ open, onClose }) {
  const logs = useFlowStore((s) => s.logs);
  const executionStatus = useFlowStore((s) => s.executionStatus);

  if (!open) return null;

  return (
    <div
      data-testid="logs-panel"
      className="absolute bottom-0 left-0 right-0 h-56 border-t border-border bg-card/95 backdrop-blur-md z-30 flex flex-col"
    >
      <div className="flex items-center justify-between px-4 py-2 border-b border-border">
        <div className="flex items-center gap-2 text-sm font-medium">
          <Terminal size={14} />
          <span>Execution Logs</span>
          <span
            data-testid="execution-status-badge"
            className={`ml-2 text-[10px] uppercase tracking-wider px-2 py-0.5 rounded-full border ${
              executionStatus === "running"
                ? "border-blue-500/40 text-blue-500"
                : executionStatus === "success"
                ? "border-emerald-500/40 text-emerald-500"
                : executionStatus === "failed"
                ? "border-red-500/40 text-red-500"
                : "border-border text-muted-foreground"
            }`}
          >
            {executionStatus}
          </span>
        </div>
        <Button
          variant="ghost"
          size="icon"
          className="h-7 w-7"
          onClick={onClose}
          data-testid="logs-close"
        >
          <X size={14} />
        </Button>
      </div>
      <ScrollArea className="flex-1">
        <div className="p-3 space-y-1 font-mono text-xs">
          {logs.length === 0 && (
            <div className="text-muted-foreground italic">No logs yet. Click Run to execute.</div>
          )}
          {logs.map((log, idx) => {
            const { Icon, cls } = LEVEL_ICON[log.level] || LEVEL_ICON.info;
            return (
              <div key={idx} className="flex items-start gap-2 leading-relaxed" data-testid={`log-row-${idx}`}>
                <Icon size={12} className={`mt-0.5 shrink-0 ${cls}`} />
                <span className="text-muted-foreground shrink-0">
                  {new Date(log.timestamp).toLocaleTimeString()}
                </span>
                {log.node_label && (
                  <span className="text-foreground shrink-0">[{log.node_label}]</span>
                )}
                <span className="text-foreground flex-1">{log.message}</span>
                {log.duration_ms != null && (
                  <span className="text-muted-foreground shrink-0">{log.duration_ms}ms</span>
                )}
              </div>
            );
          })}
        </div>
      </ScrollArea>
    </div>
  );
}
