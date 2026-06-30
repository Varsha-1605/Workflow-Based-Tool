import React, { useState } from "react";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { FileText, Workflow, Mail } from "lucide-react";

const TEMPLATES = [
  {
    id: "blank",
    name: "Blank canvas",
    desc: "Start fresh with just a Trigger and End node.",
    Icon: FileText,
    build: () => ({
      nodes: [
        { id: "n1", type: "agentic", position: { x: 160, y: 220 },
          data: { label: "Trigger", nodeType: "trigger",
            config: { trigger_type: "manual", payload: '{"hello":"world"}' } } },
        { id: "n2", type: "agentic", position: { x: 520, y: 220 },
          data: { label: "End", nodeType: "end", config: {} } },
      ],
      edges: [{ id: "e1", source: "n1", target: "n2", type: "smoothstep" }],
    }),
  },
  {
    id: "ai-chain",
    name: "AI Chain",
    desc: "Trigger → AI Agent → End. Add a real LLM call quickly.",
    Icon: Workflow,
    build: () => ({
      nodes: [
        { id: "n1", type: "agentic", position: { x: 120, y: 220 },
          data: { label: "Trigger", nodeType: "trigger",
            config: { trigger_type: "manual", payload: '{"topic":"workflow automation"}' } } },
        { id: "n2", type: "agentic", position: { x: 440, y: 220 },
          data: { label: "Generate", nodeType: "ai_agent",
            config: { provider: "openai", model: "gpt-5.4-mini",
              system_prompt: "You are a concise assistant.",
              prompt: "Write 2 short bullet points about the input topic.",
              temperature: 0.6, timeout: 30 } } },
        { id: "n3", type: "agentic", position: { x: 800, y: 220 },
          data: { label: "End", nodeType: "end", config: {} } },
      ],
      edges: [
        { id: "e1", source: "n1", target: "n2", type: "smoothstep" },
        { id: "e2", source: "n2", target: "n3", type: "smoothstep" },
      ],
    }),
  },
  {
    id: "approval",
    name: "Approval Gate",
    desc: "Trigger → AI Agent → Human Approval → Slack → End.",
    Icon: Mail,
    build: () => ({
      nodes: [
        { id: "n1", type: "agentic", position: { x: 80, y: 220 },
          data: { label: "Trigger", nodeType: "trigger",
            config: { trigger_type: "manual", payload: '{"customer":"acme","amount":4200}' } } },
        { id: "n2", type: "agentic", position: { x: 380, y: 220 },
          data: { label: "Draft Refund", nodeType: "ai_agent",
            config: { provider: "openai", model: "gpt-5.4-mini",
              system_prompt: "Draft refund decisions in one sentence.",
              prompt: "Decide whether to refund based on the customer history.",
              temperature: 0.3, timeout: 30 } } },
        { id: "n3", type: "agentic", position: { x: 700, y: 220 },
          data: { label: "Manager OK?", nodeType: "human_approval",
            config: { approver: "manager@company.com" } } },
        { id: "n4", type: "agentic", position: { x: 1020, y: 220 },
          data: { label: "Notify Slack", nodeType: "slack_agent",
            config: { channel: "#refunds" } } },
        { id: "n5", type: "agentic", position: { x: 1320, y: 220 },
          data: { label: "End", nodeType: "end", config: {} } },
      ],
      edges: [
        { id: "e1", source: "n1", target: "n2", type: "smoothstep" },
        { id: "e2", source: "n2", target: "n3", type: "smoothstep" },
        { id: "e3", source: "n3", target: "n4", type: "smoothstep" },
        { id: "e4", source: "n4", target: "n5", type: "smoothstep" },
      ],
    }),
  },
];

export default function CreateWorkflowDialog({ open, onOpenChange, onCreate }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [templateId, setTemplateId] = useState("blank");

  const handleCreate = () => {
    const tpl = TEMPLATES.find((t) => t.id === templateId) || TEMPLATES[0];
    const { nodes, edges } = tpl.build();
    onCreate({
      name: (name || "Untitled Workflow").trim(),
      description: description.trim(),
      nodes, edges,
    });
    setName(""); setDescription(""); setTemplateId("blank");
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl" data-testid="create-workflow-dialog">
        <DialogHeader>
          <DialogTitle>Create a new workflow</DialogTitle>
        </DialogHeader>
        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label className="text-xs uppercase tracking-wider">Name</Label>
            <Input
              data-testid="dialog-workflow-name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Onboarding Email Bot"
              autoFocus
            />
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs uppercase tracking-wider">Description (optional)</Label>
            <Textarea
              data-testid="dialog-workflow-description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Short summary of what this workflow does"
              rows={2}
            />
          </div>
          <div className="space-y-1.5">
            <Label className="text-xs uppercase tracking-wider">Start from</Label>
            <div className="grid grid-cols-3 gap-2">
              {TEMPLATES.map((t) => {
                const selected = templateId === t.id;
                return (
                  <button
                    key={t.id}
                    onClick={() => setTemplateId(t.id)}
                    data-testid={`template-${t.id}`}
                    className={`text-left rounded-lg border p-3 transition-colors ${
                      selected ? "border-foreground bg-secondary" : "border-border hover:bg-secondary"
                    }`}
                  >
                    <t.Icon size={16} className="mb-2" />
                    <div className="text-sm font-medium">{t.name}</div>
                    <div className="text-[11px] text-muted-foreground mt-0.5 leading-snug">{t.desc}</div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button onClick={handleCreate} data-testid="dialog-create-btn">Create Workflow</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
