import React, { useState } from "react";
import { useFlowStore } from "@/store/flowStore";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { Trash2 } from "lucide-react";
import { toast } from "sonner";

export default function ConfigPanel() {
  const selectedId = useFlowStore((s) => s.selectedNodeId);
  const nodes = useFlowStore((s) => s.nodes);
  const catalog = useFlowStore((s) => s.agentsCatalog);
  const updateNodeData = useFlowStore((s) => s.updateNodeData);
  const updateNodeConfig = useFlowStore((s) => s.updateNodeConfig);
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
          {schema.map((field) => {
            const value = node.data.config[field.key] ?? "";
            return (
              <div key={field.key} className="space-y-1.5">
                <Label className="text-[11px] uppercase tracking-wider font-medium text-muted-foreground">
                  {field.label}
                </Label>
                {field.type === "textarea" && (
                  <Textarea
                    data-testid={`config-field-${field.key}`}
                    value={value}
                    rows={4}
                    onChange={(e) => updateNodeConfig(node.id, { [field.key]: e.target.value })}
                    className="font-mono text-xs"
                  />
                )}
                {field.type === "text" && (
                  <Input
                    data-testid={`config-field-${field.key}`}
                    value={value}
                    onChange={(e) => updateNodeConfig(node.id, { [field.key]: e.target.value })}
                  />
                )}
                {field.type === "number" && (
                  <Input
                    data-testid={`config-field-${field.key}`}
                    type="number"
                    value={value}
                    step="0.1"
                    onChange={(e) => updateNodeConfig(node.id, { [field.key]: parseFloat(e.target.value) })}
                  />
                )}
                {field.type === "select" && (
                  <Select
                    value={String(value)}
                    onValueChange={(v) => updateNodeConfig(node.id, { [field.key]: v })}
                  >
                    <SelectTrigger data-testid={`config-field-${field.key}`}>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {field.options.map((opt) => (
                        <SelectItem key={opt} value={opt}>{opt}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                )}
              </div>
            );
          })}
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
