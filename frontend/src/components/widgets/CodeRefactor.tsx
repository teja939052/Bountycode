import { useState, useCallback } from "react";
import { Code2, Sparkles, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface CodeRefactorProps {
  skillId?: string;
  originalCode: string;
  language: string;
  refactoredCode: string;
  improvements: string[];
  onComplete?: (refactored: boolean) => void;
}

export default function CodeRefactor({
  skillId = "programming.code_refactor",
  originalCode,
  language = "python",
  refactoredCode,
  improvements = [],
  onComplete,
}: CodeRefactorProps) {
  const [userCode, setUserCode] = useState(originalCode);
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);

  const handleSubmit = useCallback(() => {
    const isCorrect = userCode.trim() === refactoredCode.trim();
    setCorrect(isCorrect);
    setSubmitted(true);
    onComplete?.(isCorrect);
  }, [userCode, refactoredCode, onComplete]);

  const handleReset = useCallback(() => {
    setUserCode(originalCode);
    setSubmitted(false);
    setCorrect(null);
  }, [originalCode]);

  return (
    <Card tone="programming" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">Code Refactoring</h3>
          <Sparkles size={14} className="text-amber-500" />
        </div>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <p className="text-sm text-text-secondary">Refactor the following code to improve readability and maintainability.</p>
        </div>

        {/* Original code */}
        <div className="mb-4">
          <h4 className="font-bold text-text-primary text-xs uppercase tracking-wider mb-2">Original Code</h4>
          <div className="bg-rose-500/5 border border-rose-500/20 rounded-lg p-3 font-mono text-xs text-text-secondary overflow-x-auto">
            {originalCode}
          </div>
        </div>

        <div className="mb-4">
          <textarea
            value={userCode}
            onChange={(e) => setUserCode(e.target.value)}
            rows={6}
            className="w-full font-mono text-xs bg-black/50 border border-border rounded-lg p-3 text-text-primary focus:outline-none focus:border-primary"
            placeholder="Write your refactored code..."
          />
        </div>

        <div className="flex items-center gap-3 mb-4">
          <Button variant="primary" size="sm" onClick={handleSubmit} disabled={submitted}>
            <CheckCircle size={14} /> Submit
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {submitted && (
          <div className={correct ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-400/20"}>
            <div className="p-3 rounded-lg">
              <span className={`flex items-center gap-2 text-xs font-bold ${correct ? "text-emerald-600" : "text-rose-600"}`}>
                {correct ? <CheckCircle size={14} /> : <XCircle2 size={14} />}
                {correct ? "Excellent refactoring!" : "Close, but try again."}
              </span>
            </div>
          </div>
        )}

        {/* Improvements reference */}
        <div className="mt-4 p-3 rounded bg-blue-500/5 border border-blue-500/20">
          <h4 className="font-bold text-xs text-blue-600 mb-2">Expected Improvements</h4>
          <ul className="text-[10px] text-text-secondary list-disc list-inside space-y-1">
            {improvements.map((imp, idx) => (
              <li key={idx}>{imp}</li>
            ))}
          </ul>
        </div>
      </div>
    </Card>
  );
}

function CheckCircle({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <polyline points="20 6 9 17 4 12"></polyline>
    </svg>
  );
}

function XCircle2({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="12" cy="12" r="10"></circle>
      <line x1="15" y1="9" x2="9" y2="15"></line>
      <line x1="9" y1="9" x2="15" y2="15"></line>
    </svg>
  );
}
