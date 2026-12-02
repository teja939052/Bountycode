import { useState } from "react";
import { LayoutList, ArrowUpDown } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface StackVisualizerProps {
  skillId?: string;
  items: Array<{ value: string; index: number }>;
  operations: Array<{ type: "push" | "pop"; value?: string; result?: string }>;
}

export default function StackVisualizer({
  skillId = "dsa.stack_viz",
  items = [],
  operations = [],
}: StackVisualizerProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Stack Visualizer</h3>
      </div>

      <div className="p-6">
        {/* Stack visual */}
        <div className="flex items-end justify-center h-48 mb-6 border border-border rounded-lg p-2 bg-black/10">
          {[...items].reverse().map((item, idx) => (
            <div
              key={item.index}
              className="w-24 h-12 border border-border rounded-t-lg flex items-center justify-center text-xs font-mono text-text-primary transition-all duration-500"
              style={{
                borderColor:
                  idx === items.length - 1 ? "emerald-500" : "border",
                bg: idx === items.length - 1 ? "emerald-500/10" : "transparent",
              }}
            >
              {item.value}
            </div>
          ))}
        </div>

        {/* Top indicator */}
        <div className="flex justify-center mb-6">
          <span className="text-[10px] text-text-muted">Top → {items.length > 0 ? items[items.length - 1].value : "empty"}</span>
        </div>

        {/* Operations */}
        <div className="space-y-2">
          <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-3">Recent Operations</h4>
          {operations.length === 0 ? (
            <p className="text-xs text-text-muted text-center py-4">No operations yet</p>
          ) : (
            operations.map((op, idx) => (
              <div key={idx} className="flex items-center gap-3 p-2 rounded border border-border/10">
                <span className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold ${op.type === "push" ? "bg-emerald-500/10 text-emerald-600 border border-emerald-500/20" : "bg-rose-500/10 text-rose-600 border border-rose-500/20"}`}>
                  {op.type === "push" ? "+" : "−"}
                </span>
                <span className="text-xs font-mono text-text-primary">{op.value ?? "-"}</span>
                {op.result && <span className="ml-auto text-xs text-text-secondary">{op.result}</span>}
              </div>
            ))
          )}
        </div>
      </div>
    </Card>
  );
}
