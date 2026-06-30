import React, { memo } from "react";
import { Handle, Position } from "reactflow";
import { useFlowStore } from "@/store/flowStore";
import { getIcon, getNodeStyle } from "@/lib/nodeStyles";

const ICON_MAP = {
  trigger: "Zap",
  email_agent: "Mail",
  crm_agent: "Users",
  knowledge_agent: "BookOpen",
  slack_agent: "MessageSquare",
  ai_agent: "Bot",
  condition: "GitBranch",
  loop: "Repeat",
  merge: "GitMerge",
  human_approval: "UserCheck",
  end: "Flag",
};

function AgenticNode({ id, data, selected }) {
  const status = useFlowStore((s) => s.nodeStatus[id]);
  const style = getNodeStyle(data.nodeType);
  const Icon = getIcon(ICON_MAP[data.nodeType] || "Box");
  const showInput = data.nodeType !== "trigger";
  const showOutput = data.nodeType !== "end";
  const isCondition = data.nodeType === "condition";

  const statusClass =
    status === "running" ? "node-running" :
    status === "success" ? "node-success" :
    status === "failed" ? "node-failed" : "";

  return (
    <div
      data-testid={`canvas-node-${id}`}
      className={`group relative bg-card border border-border rounded-lg w-60 shadow-sm transition-all hover:shadow-md ${
        selected ? "ring-2 ring-foreground ring-offset-2 ring-offset-background" : ""
      } ${statusClass}`}
    >
      {showInput && (
        <Handle
          type="target"
          position={Position.Left}
          id="in"
          className="!w-3 !h-3"
        />
      )}

      <div className="flex items-center gap-2.5 p-3 border-b border-border">
        <div className={`${style.bg} ${style.text} w-7 h-7 rounded-md flex items-center justify-center shrink-0`}>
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
        {Object.keys(data.config || {}).length === 0 ? (
          <span className="italic">no config</span>
        ) : (
          <div className="space-y-0.5">
            {Object.entries(data.config).slice(0, 3).map(([k, v]) => (
              <div key={k} className="truncate">
                <span className="text-foreground/70">{k}:</span>{" "}
                <span className="text-foreground">{String(v).slice(0, 28)}</span>
              </div>
            ))}
            {Object.keys(data.config).length > 3 && (
              <div className="text-foreground/50">+{Object.keys(data.config).length - 3} more</div>
            )}
          </div>
        )}
      </div>

      {showOutput && !isCondition && (
        <Handle
          type="source"
          position={Position.Right}
          id="out"
          className="!w-3 !h-3"
        />
      )}
      {isCondition && (
        <>
          <Handle
            type="source"
            position={Position.Right}
            id="true"
            style={{ top: "35%" }}
            className="!w-3 !h-3 !bg-emerald-500 !border-emerald-600"
          />
          <div className="absolute right-[-44px] top-[28%] text-[10px] font-mono text-emerald-500 uppercase tracking-wider pointer-events-none">true</div>
          <Handle
            type="source"
            position={Position.Right}
            id="false"
            style={{ top: "70%" }}
            className="!w-3 !h-3 !bg-red-500 !border-red-600"
          />
          <div className="absolute right-[-44px] top-[63%] text-[10px] font-mono text-red-500 uppercase tracking-wider pointer-events-none">false</div>
        </>
      )}
    </div>
  );
}

export default memo(AgenticNode);
