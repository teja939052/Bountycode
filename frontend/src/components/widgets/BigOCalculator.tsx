import { useState } from "react";
import { BarChart2, Code2, Zap } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface BigOCalculatorProps {
  skillId?: string;
  operations: Array<{ name: string; best: string; average: string; worst: string; space: string }>;
}

const DEFAULT_OPERATIONS = [
  { name: "Access", best: "O(1)", average: "O(1)", worst: "O(1)", space: "O(1)" },
  { name: "Search", best: "O(1)", average: "O(n)", worst: "O(n)", space: "O(1)" },
  { name: "Insertion", best: "O(1)", average: "O(n)", worst: "O(n)", space: "O(1)" },
  { name: "Deletion", best: "O(1)", average: "O(n)", worst: "O(n)", space: "O(1)" },
];

export default function BigOCalculator({
  skillId = "dsa.complexity_analysis",
  operations = DEFAULT_OPERATIONS,
}: BigOCalculatorProps) {
  return (
    <Card tone="dsa" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Complexity Analysis</h3>
      </div>

      <div className="p-6">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border">
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Operation</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Best</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Average</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Worst</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Space</th>
              </tr>
            </thead>
            <tbody>
              {operations.map((op, idx) => (
                <tr key={idx} className={`border-b border-border/10 ${idx % 2 === 0 ? "bg-white/5" : ""}`}>
                  <td className="px-3 py-2 text-sm font-mono text-text-primary">{op.name}</td>
                  <td className="px-3 py-2 text-sm font-mono text-emerald-600">{op.best}</td>
                  <td className="px-3 py-2 text-sm font-mono text-amber-600">{op.average}</td>
                  <td className="px-3 py-2 text-sm font-mono text-rose-600">{op.worst}</td>
                  <td className="px-3 py-2 text-sm font-mono text-text-secondary">{op.space}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Card>
  );
}
