import { useState } from "react";
import { Code2, GitBranch, RefreshCw } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface RecursionTreeProps {
  skillId?: string;
  functionName: string;
  levels: Array<{ depth: number; calls: Array<{ args: string; returnValue?: string }> }>;
}

export default function RecursionTree({
  skillId = "dsa.recursion_tree",
  functionName = "fib(n)",
  levels = [],
}: RecursionTreeProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Recursion Tree</h3>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <p className="text-sm text-text-secondary">{functionName} recursion visualization</p>
        </div>

        <div className="overflow-x-auto">
          <div className="flex flex-col items-center gap-4">
            {levels.map((level, levelIdx) => (
              <div key={levelIdx} className="flex gap-4">
                <span className="text-[10px] text-text-muted mt-2">Depth {level.depth}</span>
                <div className="flex gap-2">
                  {level.calls.map((call, callIdx) => (
                    <div key={callIdx} className="p-2 rounded border border-border/30 bg-white/5">
                      <div className="text-[10px] font-mono text-text-secondary">{call.args}</div>
                      {call.returnValue !== undefined && (
                        <div className="text-[10px] font-mono text-emerald-600">{call.returnValue}</div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </Card>
  );
}
