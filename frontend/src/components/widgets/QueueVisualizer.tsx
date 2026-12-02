import { useState } from "react";
import { ArrowLeftRight, LayoutList } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface QueueVisualizerProps {
  skillId?: string;
  items: Array<{ value: string; index: number }>;
  operations: Array<{ type: "enqueue" | "dequeue"; value?: string; result?: string }>;
}

export default function QueueVisualizer({
  skillId = "dsa.queue_viz",
  items = [],
  operations = [],
}: QueueVisualizerProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Queue Visualizer</h3>
      </div>

      <div className="p-6">
        {/* Queue visual */}
        <div className="flex items-center justify-between h-20 border border-border rounded-lg p-2 bg-black/10 mb-4">
          <span className="text-[10px] text-text-muted">Front</span>
          <div className="flex gap-1">
            {items.map((item, idx) => (
              <div
                key={item.index}
                className="w-16 h-10 border border-border rounded-lg flex items-center justify-center text-xs font-mono text-text-primary"
              >
                {item.value}
              </div>
            ))}
          </div>
          <span className="text-[10px] text-text-muted">Rear</span>
        </div>

        {/* Operations */}
        <div className="space-y-2">
          <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-3">Recent Operations</h4>
          {operations.length === 0 ? (
            <p className="text-xs text-text-muted text-center py-4">No operations yet</p>
          ) : (
            operations.map((op, idx) => (
              <div key={idx} className="flex items-center gap-3 p-2 rounded border border-border/10">
                <span className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold ${op.type === "enqueue" ? "bg-emerald-500/10 text-emerald-600 border border-emerald-500/20" : "bg-rose-500/10 text-rose-600 border border-rose-500/20"}`}>
                  {op.type === "enqueue" ? "+" : "−"}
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
