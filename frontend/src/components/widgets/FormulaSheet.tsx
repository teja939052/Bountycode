import { useState } from "react";
import { FileText, Search, Copy } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface FormulaEntry {
  name: string;
  formula: string;
  description: string;
  category: string;
  example?: string;
}

interface FormulaSheetProps {
  skillId?: string;
  formulas: FormulaEntry[];
  category?: string;
}

export default function FormulaSheet({
  skillId = "quant.formula_sheet",
  formulas = [],
  category,
}: FormulaSheetProps) {
  const [search, setSearch] = useState("");
  const filtered = formulas.filter(
    (f) =>
      (!category || f.category === category) &&
      f.name.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <Card tone="aptitude" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Formula Sheet</h3>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <div className="flex gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search formulas..."
              className="flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:border-primary"
            />
            <Button variant="ghost" size="sm">
              <Search size={14} />
            </Button>
            <Button variant="ghost" size="sm" onClick={() => navigator.clipboard.writeText(filtered.map(f => `${f.name}: ${f.formula}`).join("\n"))}>
              <Copy size={14} />
            </Button>
          </div>
        </div>

        <div className="space-y-3">
          {filtered.length === 0 ? (
            <p className="text-xs text-text-muted text-center py-4">No formulas found</p>
          ) : (
            filtered.map((f) => (
              <div key={f.name} className="p-3 rounded border border-border/10 bg-white/5">
                <div className="flex items-center justify-between mb-1">
                  <span className="font-bold text-xs text-text-primary">{f.name}</span>
                  <span className="text-[10px] text-text-muted">{f.category}</span>
                </div>
                <div className="font-mono text-xs text-emerald-600 bg-black/10 px-2 py-1 rounded inline-block">
                  {f.formula}
                </div>
                <p className="text-[10px] text-text-secondary mt-1">{f.description}</p>
                {f.example && (
                  <p className="text-[10px] text-text-muted mt-1 font-mono">Example: {f.example}</p>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </Card>
  );
}
