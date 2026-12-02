import { useState } from "react";
import { MemoryChip, ArrowLeftRight } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface MemoryLayoutProps {
  skillId?: string;
  stack: Array<{ name: string; value: string; address: string }>;
  heap: Array<{ name: string; value: string; address: string; referencedBy?: string[] }>;
}

export default function MemoryLayout({
  skillId = "c.memory_layout",
  stack = [],
  heap = [],
}: MemoryLayoutProps) {
  return (
    <Card tone="programming" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">Memory Layout</h3>
          <span className="text-xs text-text-muted">Stack & Heap</span>
        </div>
      </div>

      <div className="p-6 grid grid-cols-2 gap-6">
        {/* Stack */}
        <div className="flex flex-col h-64 border border-border rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="font-bold text-xs text-text-primary">Stack (LIFO)</span>
            <span className="text-[10px] text-text-muted">{stack.length} frames</span>
          </div>
          <div className="flex-1 overflow-y-auto border-t border-border/30 mt-1">
            {stack.map((frame, idx) => (
              <div key={idx} className="flex items-center justify-between py-1 px-2 text-xs font-mono border-b border-border/10 last:border-0">
                <span className="text-text-secondary">{frame.address}</span>
                <span className="text-text-primary">{frame.name}</span>
                <span className="ml-2 text-text-primary">{frame.value}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Heap */}
        <div className="flex flex-col h-64 border border-border rounded-lg p-4">
          <div className="flex items-center justify-between mb-2">
            <span className="font-bold text-xs text-text-primary">Heap (Dynamic)</span>
            <span className="text-[10px] text-text-muted">{heap.length} objects</span>
          </div>
          <div className="flex-1 overflow-y-auto border-t border-border/30 mt-1">
            {heap.map((obj, idx) => (
              <div key={idx} className="flex items-center justify-between py-1 px-2 text-xs font-mono border-b border-border/10 last:border-0">
                <span className="text-text-secondary">{obj.address}</span>
                <span className="text-text-primary">{obj.name}</span>
                <span className="ml-2 text-text-primary">{obj.value}</span>
                {obj.referencedBy && obj.referencedBy.length > 0 && (
                  <span className="ml-1 text-[10px] text-emerald-500">{obj.referencedBy.join(",")}</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}
