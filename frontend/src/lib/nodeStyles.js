import * as Icons from "lucide-react";

export const NODE_COLORS = {
  trigger: { bg: "bg-yellow-500", text: "text-yellow-50", ring: "ring-yellow-500", category: "trigger" },
  email_agent: { bg: "bg-blue-600", text: "text-blue-50", ring: "ring-blue-600", category: "agent" },
  crm_agent: { bg: "bg-blue-600", text: "text-blue-50", ring: "ring-blue-600", category: "agent" },
  knowledge_agent: { bg: "bg-blue-600", text: "text-blue-50", ring: "ring-blue-600", category: "agent" },
  slack_agent: { bg: "bg-blue-600", text: "text-blue-50", ring: "ring-blue-600", category: "agent" },
  ai_agent: { bg: "bg-blue-600", text: "text-blue-50", ring: "ring-blue-600", category: "agent" },
  condition: { bg: "bg-orange-600", text: "text-orange-50", ring: "ring-orange-600", category: "logic" },
  loop: { bg: "bg-orange-600", text: "text-orange-50", ring: "ring-orange-600", category: "logic" },
  merge: { bg: "bg-orange-600", text: "text-orange-50", ring: "ring-orange-600", category: "logic" },
  human_approval: { bg: "bg-zinc-600", text: "text-zinc-50", ring: "ring-zinc-600", category: "utility" },
  end: { bg: "bg-zinc-700", text: "text-zinc-50", ring: "ring-zinc-700", category: "utility" },
};

export function getIcon(name) {
  return Icons[name] || Icons.Box;
}

export function getNodeStyle(nodeType) {
  return NODE_COLORS[nodeType] || NODE_COLORS.end;
}
