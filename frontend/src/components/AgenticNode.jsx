import React, { memo } from "react";
import { Handle, Position } from "reactflow";
import { useFlowStore } from "@/store/flowStore";
import { getNodeVisual, resolvePorts } from "@/lib/nodeStyles";
import { fieldVisible } from "@/lib/configFields";

function AgenticNode({ id, data, selected }) {
  const status = useFlowStore((s) => s.nodeStatus[id]);
  const entry = useFlowStore((s) => s.agentsCatalog.find((c) => c.type === data.nodeType));

  const { Icon, color } = getNodeVisual(entry);
  const { inputs, outputs } = resolvePorts(entry);

  // Only show config values whose field is currently visible (respects show_if),
  // so a value that doesn't apply to the current mode never shows on the card.
  const schema = entry?.config_schema || [];
  const visibleConfig = Object.entries(data.config || {}).filter(([k]) => {
    const f = schema.find((s) => s.key === k);
    return !f || fieldVisible(f, data.config);
  });

  const statusClass =
    status === "running" ? "node-running" :
    status === "success" ? "node-success" :
    status === "failed" ? "node-failed" :
    status === "skipped" ? "node-skipped" : "";

  const portTop = (i, count) => `${((i + 1) / (count + 1)) * 100}%`;

  return (
    <div
      data-testid={`canvas-node-${id}`}
      className={`group relative bg-card border border-border rounded-lg w-60 shadow-sm transition-all hover:shadow-md ${
        selected ? "ring-2 ring-foreground ring-offset-2 ring-offset-background" : ""
      } ${statusClass}`}
    >
      {inputs.map((p, i) => (
        <Handle
          key={p.id}
          type="target"
          position={Position.Left}
          id={p.id}
          data-testid={`node-${id}-in-${p.id}`}
          style={{
            top: portTop(i, inputs.length),
            ...(p.color ? { background: p.color, borderColor: p.color } : {}),
          }}
          className="!w-3 !h-3"
        />
      ))}

      <div className="flex items-center gap-2.5 p-3 border-b border-border">
        <div
          className="w-7 h-7 rounded-md flex items-center justify-center shrink-0 text-white"
          style={{ backgroundColor: color }}
        >
          <Icon size={16} strokeWidth={2.25} />
        </div>
        <div className="min-w-0 flex-1">
          <div className="text-sm font-semibold tracking-tight truncate">{data.label}</div>
          <div className="text-[10px] uppercase tracking-wider text-muted-foreground font-mono">
            {data.nodeType.replace(/_/g, " ")}
          </div>
        </div>
      </div>

      <div className="p-3 text-xs text-muted-foreground font-mono">
        {visibleConfig.length === 0 ? (
          <span className="italic">no config</span>
        ) : (
          <div className="space-y-0.5">
            {visibleConfig.slice(0, 3).map(([k, v]) => (
              <div key={k} className="truncate">
                <span className="text-foreground/70">{k}:</span>{" "}
                <span className="text-foreground">{String(v).slice(0, 28)}</span>
              </div>
            ))}
            {visibleConfig.length > 3 && (
              <div className="text-foreground/50">+{visibleConfig.length - 3} more</div>
            )}
          </div>
        )}
      </div>

      {outputs.map((p, i) => (
        <React.Fragment key={p.id}>
          <Handle
            type="source"
            position={Position.Right}
            id={p.id}
            data-testid={`node-${id}-out-${p.id}`}
            style={{
              top: portTop(i, outputs.length),
              ...(p.color ? { background: p.color, borderColor: p.color } : {}),
            }}
            className="!w-3 !h-3"
          />
          {p.label && (
            <div
              className="absolute right-[-42px] text-[10px] font-mono uppercase tracking-wider pointer-events-none"
              style={{ top: `calc(${portTop(i, outputs.length)} - 7px)`, color: p.color || undefined }}
            >
              {p.label}
            </div>
          )}
        </React.Fragment>
      ))}
    </div>
  );
}

export default memo(AgenticNode);
