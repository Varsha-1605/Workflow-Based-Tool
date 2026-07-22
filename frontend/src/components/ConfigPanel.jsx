import React, { useEffect, useState } from "react";
import { useFlowStore } from "@/store/flowStore";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Trash2, KeyRound } from "lucide-react";
import { toast } from "sonner";
import { fieldVisible, pruneHiddenConfig } from "@/lib/configFields";

/** Client-side validation for a single field. Returns an error string or null. */
function fieldError(field, value) {
  const empty = value === "" || value === undefined || value === null;
  if (field.required && empty && field.type !== "boolean") return "Required";
  if (field.type === "number" && !empty) {
    const n = typeof value === "number" ? value : parseFloat(value);
    if (Number.isNaN(n)) return "Must be a number";
    if (field.min !== undefined && n < field.min) return `Must be ≥ ${field.min}`;
    if (field.max !== undefined && n > field.max) return `Must be ≤ ${field.max}`;
  }
  if (field.type === "json" && !empty) {
    try { JSON.parse(value); } catch { return "Invalid JSON"; }
  }
  return null;
}

/** One config field. Owns async option loading for `options_url` selects. */
function ConfigField({ field, value, onChange }) {
  const [asyncOptions, setAsyncOptions] = useState(null);

  useEffect(() => {
    let cancelled = false;
    if (field.type === "select" && field.options_url) {
      fetch(field.options_url)
        .then((r) => r.json())
        .then((data) => {
          if (cancelled) return;
          // Accept ["a","b"] or [{value,label}]
          setAsyncOptions(Array.isArray(data) ? data : data.options || []);
        })
        .catch(() => !cancelled && setAsyncOptions([]));
    }
    return () => { cancelled = true; };
  }, [field.type, field.options_url]);

  const error = fieldError(field, value);
  const tid = `config-field-${field.key}`;

  const options = (asyncOptions ?? field.options ?? []).map((o) =>
    typeof o === "object" ? o : { value: o, label: String(o) }
  );

  return (
    <div className="space-y-1.5">
      {field.type !== "boolean" && (
        <Label className="text-[11px] uppercase tracking-wider font-medium text-muted-foreground">
          {field.label}
          {field.required && <span className="text-destructive ml-0.5">*</span>}
        </Label>
      )}

      {field.type === "textarea" && (
        <Textarea data-testid={tid} value={value} rows={4}
          onChange={(e) => onChange(e.target.value)} className="font-mono text-xs" />
      )}

      {field.type === "json" && (
        <Textarea data-testid={tid} value={value} rows={5}
          onChange={(e) => onChange(e.target.value)}
          className={`font-mono text-xs ${error ? "border-destructive" : ""}`}
          placeholder='{ "key": "value" }' />
      )}

      {field.type === "text" && (
        <Input data-testid={tid} value={value} onChange={(e) => onChange(e.target.value)} />
      )}

      {field.type === "credential" && (
        <>
          <div className="relative">
            <KeyRound size={13} className="absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <Input data-testid={tid} value={value} className="pl-8 font-mono text-xs"
              placeholder="{{secret.MY_KEY}}"
              onChange={(e) => onChange(e.target.value)} />
          </div>
          <div className="text-[10px] text-muted-foreground">
            Reference a stored secret — resolved at run time (Secrets: Phase 15).
          </div>
        </>
      )}

      {field.type === "number" && (
        <Input data-testid={tid} type="number" value={value}
          step={field.step ?? "any"} min={field.min} max={field.max}
          className={error ? "border-destructive" : ""}
          onChange={(e) => {
            const raw = e.target.value;
            if (raw === "") return onChange("");            // allow clearing
            const n = parseFloat(raw);
            onChange(Number.isNaN(n) ? raw : n);            // never write NaN
          }} />
      )}

      {field.type === "boolean" && (
        <label className="flex items-center gap-2 cursor-pointer select-none">
          <input type="checkbox" data-testid={tid} checked={!!value}
            onChange={(e) => onChange(e.target.checked)}
            className="h-4 w-4 rounded border-border accent-foreground" />
          <span className="text-sm">{field.label}</span>
        </label>
      )}

      {field.type === "select" && (
        <Select value={value === "" || value == null ? undefined : String(value)}
          onValueChange={(v) => onChange(v)}>
          <SelectTrigger data-testid={tid}><SelectValue placeholder="Select…" /></SelectTrigger>
          <SelectContent>
            {options.map((opt) => (
              <SelectItem key={opt.value} value={String(opt.value)}>{opt.label}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      )}

      {error && <div className="text-[10px] text-destructive">{error}</div>}
    </div>
  );
}

export default function ConfigPanel() {
  const selectedId = useFlowStore((s) => s.selectedNodeId);
  const nodes = useFlowStore((s) => s.nodes);
  const catalog = useFlowStore((s) => s.agentsCatalog);
  const updateNodeData = useFlowStore((s) => s.updateNodeData);
  const setNodeConfig = useFlowStore((s) => s.setNodeConfig);
  const deleteSelected = useFlowStore((s) => s.deleteSelected);
  const [tab, setTab] = useState("config");

  const node = nodes.find((n) => n.id === selectedId);

  if (!node) {
    return (
      <aside className="w-[340px] shrink-0 border-l border-border bg-card flex flex-col h-full">
        <div className="px-4 py-3 border-b border-border">
          <div className="text-[10px] uppercase tracking-[0.12em] text-muted-foreground font-medium">
            Inspector
          </div>
        </div>
        <div className="p-6 text-sm text-muted-foreground">
          Select a node on the canvas to configure it.
        </div>
      </aside>
    );
  }

  const schemaEntry = catalog.find((c) => c.type === node.data.nodeType);
  const schema = schemaEntry?.config_schema || [];

  // Apply a field change, then drop any values whose field is now hidden by
  // `show_if` (e.g. switching Start mode to manual removes the payload value).
  const applyChange = (key, value) => {
    const next = pruneHiddenConfig(schema, { ...node.data.config, [key]: value });
    setNodeConfig(node.id, next);
  };

  return (
    <aside
      data-testid="config-panel"
      className="w-[340px] shrink-0 border-l border-border bg-card flex flex-col h-full overflow-hidden"
    >
      <div className="px-4 py-3 border-b border-border flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="text-[10px] uppercase tracking-[0.12em] text-muted-foreground font-medium mb-0.5">
            {node.data.nodeType.replace(/_/g, " ")}
          </div>
          <Input
            data-testid="config-node-label"
            value={node.data.label}
            onChange={(e) => updateNodeData(node.id, { label: e.target.value })}
            className="h-8 text-base font-semibold border-0 px-0 focus-visible:ring-0 shadow-none"
          />
          <div className="text-xs text-muted-foreground mt-1">{schemaEntry?.description}</div>
        </div>
        <Button
          data-testid="config-delete-node"
          variant="ghost"
          size="icon"
          onClick={() => { deleteSelected(); toast.success("Node deleted"); }}
          className="text-muted-foreground hover:text-destructive h-8 w-8"
        >
          <Trash2 size={15} />
        </Button>
      </div>

      <Tabs value={tab} onValueChange={setTab} className="flex flex-col flex-1 overflow-hidden">
        <TabsList className="mx-4 mt-3 grid grid-cols-2 w-auto">
          <TabsTrigger value="config" data-testid="tab-config">Config</TabsTrigger>
          <TabsTrigger value="json" data-testid="tab-json">JSON</TabsTrigger>
        </TabsList>

        <TabsContent value="config" className="flex-1 overflow-y-auto px-4 py-4 space-y-4 mt-0">
          {schema.length === 0 && (
            <div className="text-sm text-muted-foreground">No configuration required.</div>
          )}
          {schema
            .filter((field) => fieldVisible(field, node.data.config))
            .map((field) => (
              <ConfigField
                key={field.key}
                field={field}
                value={node.data.config[field.key] ?? (field.type === "boolean" ? false : "")}
                onChange={(v) => applyChange(field.key, v)}
              />
            ))}
        </TabsContent>

        <TabsContent value="json" className="flex-1 overflow-y-auto px-4 py-4 mt-0">
          <pre
            data-testid="config-json-preview"
            className="text-[11px] font-mono bg-background border border-border rounded-md p-3 overflow-x-auto whitespace-pre-wrap"
          >
            {JSON.stringify(node, null, 2)}
          </pre>
        </TabsContent>
      </Tabs>
    </aside>
  );
}
