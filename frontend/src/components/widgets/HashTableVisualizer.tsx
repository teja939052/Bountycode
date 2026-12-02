import { useState } from "react";
import { Database, Share2 } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface HashTableVisualizerProps {
  skillId?: string;
  buckets: Array<{ index: number; key: string; value: string; hash: number } | null>;
  size: number;
}

export default function HashTableVisualizer({
  skillId = "dsa.hashtable_viz",
  buckets = [],
  size = 10,
}: HashTableVisualizerProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Hash Table Visualizer</h3>
      </div>

      <div className="p-6">
        <div className="grid grid-cols-4 gap-2 mb-6">
          {Array.from({ length: size }).map((_, idx) => {
            const bucket = buckets.find((b) => b && b.index === idx);
            return (
              <div
                key={idx}
                className={`h-12 flex items-center justify-center rounded border text-[10px] font-mono ${bucket ? "bg-emerald-500/10 border-emerald-500/20 text-emerald-600" : "bg-white/5 border-border/30 text-text-muted border-dashed"}`}
              >
                {bucket ? `${bucket.key}:${bucket.value}` : "null"}
              </div>
            )}
          )}
        </div>

        <div className="space-y-2">
          <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-3">Buckets</h4>
          {buckets.filter(Boolean).map((b) => (
            <div key={b!.index} className="flex items-center gap-3 p-2 rounded border border-border/10">
              <span className="w-8 text-[10px] font-mono text-text-secondary">{b!.index}</span>
              <span className="text-xs font-mono text-text-primary">{b!.key}</span>
              <span className="ml-2 text-xs text-text-secondary">{b!.value}</span>
              <span className="ml-auto text-[10px] text-text-muted">{b!.hash}</span>
            </div>
          ))}
        </div>
      </div>
    </Card>
  );
}
