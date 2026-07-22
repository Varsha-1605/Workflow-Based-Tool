import React, { useState, useMemo } from "react";
import { useFlowStore } from "@/store/flowStore";
import { getNodeVisual } from "@/lib/nodeStyles";
import { Input } from "@/components/ui/input";
import { Search, ChevronDown } from "lucide-react";

// Preferred ordering; any category the catalog returns that isn't listed here
// is appended after these in first-seen order.
const CATEGORY_ORDER = ["Workflow", "Trigger", "AI", "Agents", "Variables", "Logic", "Utility"];

export default function NodePalette() {
  const catalog = useFlowStore((s) => s.agentsCatalog);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState({});

  const grouped = useMemo(() => {
    const q = query.trim().toLowerCase();
    const filtered = catalog.filter(
      (c) => !q || c.label.toLowerCase().includes(q) || c.type.includes(q)
    );
    const out = {};
    filtered.forEach((c) => {
      const cat = c.category || "Other";
      out[cat] = out[cat] || [];
      out[cat].push(c);
    });
    return out;
  }, [catalog, query]);

  // Known categories first, then any extras present in the catalog.
  const categories = useMemo(() => {
    const present = Object.keys(grouped);
    const extras = present.filter((c) => !CATEGORY_ORDER.includes(c));
    return [...CATEGORY_ORDER, ...extras];
  }, [grouped]);

  const onDragStart = (event, entry) => {
    event.dataTransfer.setData("application/agentic-node", JSON.stringify(entry));
    event.dataTransfer.effectAllowed = "move";
  };

  return (
    <aside
      data-testid="node-palette"
      className="border-r border-border bg-card flex flex-col h-full overflow-hidden w-[280px] shrink-0"
    >
      <div className="px-4 py-3 border-b border-border">
        <div className="text-[10px] uppercase tracking-[0.12em] text-muted-foreground font-medium mb-2">
          Node Palette
        </div>
        <div className="relative">
          <Search size={14} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input
            data-testid="palette-search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search nodes..."
            className="pl-8 h-9 text-sm"
          />
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-2 py-2 space-y-3">
        {categories.map((cat) => {
          const items = grouped[cat];
          if (!items?.length) return null;
          const isOpen = open[cat] !== false; // default open
          return (
            <div key={cat}>
              <button
                onClick={() => setOpen({ ...open, [cat]: !isOpen })}
                className="w-full flex items-center justify-between px-2 py-1.5 text-[11px] uppercase tracking-wider text-muted-foreground font-medium hover:text-foreground"
                data-testid={`palette-category-${cat.toLowerCase()}`}
              >
                <span>{cat}</span>
                <ChevronDown size={12} className={`transition-transform ${isOpen ? "" : "-rotate-90"}`} />
              </button>
              {isOpen && (
                <div className="space-y-1 mt-1">
                  {items.map((entry) => {
                    const { Icon, color } = getNodeVisual(entry);
                    return (
                      <div
                        key={entry.type}
                        draggable
                        onDragStart={(e) => onDragStart(e, entry)}
                        data-testid={`palette-item-${entry.type}`}
                        className="cursor-grab active:cursor-grabbing rounded-md border border-border bg-background hover:bg-secondary px-2.5 py-2 flex items-center gap-2.5 transition-colors"
                      >
                        <div
                          className="w-7 h-7 rounded-md flex items-center justify-center shrink-0 text-white"
                          style={{ backgroundColor: color }}
                        >
                          <Icon size={14} strokeWidth={2.25} />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="text-sm font-medium truncate">{entry.label}</div>
                          <div className="text-[10px] text-muted-foreground truncate">
                            {entry.description}
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </aside>
  );
}
