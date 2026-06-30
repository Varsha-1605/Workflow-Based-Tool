import React, { useEffect, useState } from "react";
import { api } from "@/services/api";
import { Sheet, SheetContent, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { ScrollArea } from "@/components/ui/scroll-area";
import { CheckCircle2, XCircle, Loader2, Clock, ChevronRight } from "lucide-react";

const STATUS_ICONS = {
  success: { Icon: CheckCircle2, cls: "text-emerald-500" },
  failed: { Icon: XCircle, cls: "text-red-500" },
  running: { Icon: Loader2, cls: "text-blue-500 animate-spin" },
  pending: { Icon: Clock, cls: "text-muted-foreground" },
};

export default function HistoryDrawer({ open, onClose, workflowId }) {
  const [executions, setExecutions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [active, setActive] = useState(null);

  useEffect(() => {
    if (!open || !workflowId) return;
    setLoading(true);
    api.listExecutions(workflowId)
      .then(setExecutions)
      .finally(() => setLoading(false));
  }, [open, workflowId]);

  return (
    <Sheet open={open} onOpenChange={(o) => !o && onClose()}>
      <SheetContent side="right" className="w-[480px] sm:max-w-[480px] p-0 flex flex-col" data-testid="history-drawer">
        <SheetHeader className="px-5 py-4 border-b border-border">
          <SheetTitle className="text-base">Execution History</SheetTitle>
        </SheetHeader>

        <div className="flex-1 overflow-hidden flex">
          <ScrollArea className="w-56 border-r border-border shrink-0">
            <div className="p-2 space-y-1">
              {loading && <div className="px-2 py-3 text-xs text-muted-foreground">Loading...</div>}
              {!loading && executions.length === 0 && (
                <div className="px-2 py-3 text-xs text-muted-foreground">No executions yet.</div>
              )}
              {executions.map((e) => {
                const { Icon, cls } = STATUS_ICONS[e.status] || STATUS_ICONS.pending;
                return (
                  <button
                    key={e.id}
                    onClick={() => setActive(e)}
                    data-testid={`history-item-${e.id}`}
                    className={`w-full text-left px-2.5 py-2 rounded-md hover:bg-secondary flex items-center gap-2 ${active?.id === e.id ? "bg-secondary" : ""}`}
                  >
                    <Icon size={13} className={cls + " shrink-0"} />
                    <div className="min-w-0 flex-1">
                      <div className="text-xs font-medium truncate">
                        {new Date(e.started_at).toLocaleString()}
                      </div>
                      <div className="text-[10px] text-muted-foreground font-mono">
                        {e.status} · {e.duration_ms ? `${e.duration_ms}ms` : "—"}
                      </div>
                    </div>
                    <ChevronRight size={12} className="text-muted-foreground" />
                  </button>
                );
              })}
            </div>
          </ScrollArea>

          <div className="flex-1 overflow-hidden flex flex-col">
            {!active ? (
              <div className="p-6 text-sm text-muted-foreground">Select an execution to view details.</div>
            ) : (
              <>
                <div className="px-5 py-3 border-b border-border">
                  <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-0.5">Run</div>
                  <div className="text-sm font-mono truncate">{active.id}</div>
                  <div className="text-xs text-muted-foreground mt-1">
                    {active.status} · {active.duration_ms ? `${active.duration_ms}ms` : "—"} · {(active.logs?.length || 0)} logs
                  </div>
                </div>
                <ScrollArea className="flex-1">
                  <div className="p-3 font-mono text-[11px] space-y-1">
                    {(active.logs || []).map((l, i) => (
                      <div key={i} className="flex gap-2">
                        <span className="text-muted-foreground shrink-0">
                          {new Date(l.timestamp).toLocaleTimeString()}
                        </span>
                        {l.node_label && (
                          <span className="text-foreground shrink-0">[{l.node_label}]</span>
                        )}
                        <span className={
                          l.level === "error" ? "text-red-500" :
                          l.level === "success" ? "text-emerald-500" :
                          l.level === "warn" ? "text-yellow-500" : "text-foreground"
                        }>
                          {l.message}
                        </span>
                        {l.duration_ms != null && (
                          <span className="text-muted-foreground ml-auto">{l.duration_ms}ms</span>
                        )}
                      </div>
                    ))}
                  </div>
                </ScrollArea>
              </>
            )}
          </div>
        </div>
      </SheetContent>
    </Sheet>
  );
}
