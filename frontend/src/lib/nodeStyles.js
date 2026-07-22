import * as Icons from "lucide-react";

// Single source of node visuals + ports. Everything is sourced from the
// Definition (served by /agents as a catalog entry): `icon` (lucide name),
// `color` (hex), and `inputs`/`outputs` (a count OR a list of named ports).
// No per-nodeType maps live in components anymore.

// Fallback color by category, used only when a catalog entry lacks `color`.
const CATEGORY_FALLBACK = {
  Trigger: "#EAB308",
  Agents: "#2563EB",
  Logic: "#EA580C",
  Utility: "#52525B",
  Other: "#52525B",
};

export function getIcon(name) {
  return Icons[name] || Icons.Box;
}

/** Resolve the icon component + accent color for a catalog entry. */
export function getNodeVisual(entry) {
  const color = entry?.color || CATEGORY_FALLBACK[entry?.category] || "#52525B";
  const Icon = getIcon(entry?.icon || "Box");
  return { Icon, color };
}

/**
 * Turn a port spec (count or named list) into `[{id,label,color}]`.
 * The first port keeps the legacy id (`in`/`out`) so existing edges still
 * attach; extra ports are suffixed (`in-1`, `out-1`, ...).
 */
function toPorts(spec, prefix) {
  if (Array.isArray(spec)) {
    return spec.map((p, i) => ({
      id: p.id ?? (i === 0 ? prefix : `${prefix}-${i}`),
      label: p.label ?? "",
      color: p.color || null,
    }));
  }
  const n = Number.isFinite(spec) ? spec : 1;
  return Array.from({ length: Math.max(0, n) }, (_, i) => ({
    id: i === 0 ? prefix : `${prefix}-${i}`,
    label: "",
    color: null,
  }));
}

/** Resolve input + output ports for a catalog entry. */
export function resolvePorts(entry) {
  return {
    inputs: toPorts(entry?.inputs ?? 1, "in"),
    outputs: toPorts(entry?.outputs ?? 1, "out"),
  };
}
