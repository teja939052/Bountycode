import { useState } from "react";
import { LayoutList, Code2, MemoryChip } from "lucide-react";
import { Card } from "@/components/design-system/Card";

interface VariableInspectorProps {
  skillId?: string;
  variables: Record<string, { value: any; type: string; scope: string }>;
}

export default function VariableInspector({
  skillId = "programming.variable_inspector",
  variables = {},
}: VariableInspectorProps) {
  return (
    <Card tone="programming" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">Variable Inspector</h3>
          <span className="text-xs text-text-muted">{Object.keys(variables).length} variables</span>
        </div>
      </div>

      <div className="p-6">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="border-b border-border">
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Name</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Type</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Scope</th>
                <th className="px-3 py-2 text-xs font-bold text-text-primary uppercase tracking-wider">Value</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(variables).map(([name, info]) => (
                <tr key={name} className="border-b border-border/10">
                  <td className="px-3 py-2 text-sm font-mono text-text-primary">{name}</td>
                  <td className="px-3 py-2 text-sm font-mono text-text-secondary">{info.type}</td>
                  <td className="px-3 py-2 text-sm font-mono text-text-secondary">{info.scope}</td>
                  <td className="px-3 py-2 text-sm font-mono text-text-primary">{JSON.stringify(info.value)}</td>
                </tr>
              ))}
              {Object.keys(variables).length === 0 && (
                <tr>
                  <td colSpan={4} className="px-3 py-4 text-center text-xs text-text-muted">
                    No variables in scope
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </Card>
  );
}
