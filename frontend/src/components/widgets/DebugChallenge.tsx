import { useState, useCallback } from "react";
import { Bug, RefreshCw, CheckCircle, XCircle } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

interface DebugChallengeProps {
  skillId?: string;
  buggyCode: string;
  language: string;
  errorMessage: string;
  hint: string;
  fixedCode: string;
  onComplete?: (fixed: boolean) => void;
}

export default function DebugChallenge({
  skillId = "programming.debug_challenge",
  buggyCode,
  language = "python",
  errorMessage,
  hint,
  fixedCode,
  onComplete,
}: DebugChallengeProps) {
  const [userCode, setUserCode] = useState(buggyCode);
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);

  const handleSubmit = useCallback(() => {
    const isCorrect = userCode.trim() === fixedCode.trim();
    setCorrect(isCorrect);
    setSubmitted(true);
    onComplete?.(isCorrect);
  }, [userCode, fixedCode, onComplete]);

  const handleReset = useCallback(() => {
    setUserCode(buggyCode);
    setSubmitted(false);
    setCorrect(null);
  }, [buggyCode]);

  return (
    <Card tone="programming" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <h3 className="font-bold text-text-primary text-sm">Debug Challenge</h3>
          <Bug size={14} className="text-rose-500" />
        </div>
      </div>

      <div className="p-6">
        <div className="mb-4">
          <p className="text-sm text-text-secondary">{errorMessage}</p>
          <p className="text-xs text-text-muted mt-1">Fix the code below to resolve the error.</p>
        </div>

        <div className="mb-4">
          <textarea
            value={userCode}
            onChange={(e) => setUserCode(e.target.value)}
            rows={8}
            className="w-full font-mono text-xs bg-black/50 border border-border rounded-lg p-3 text-text-primary focus:outline-none focus:border-primary"
          />
        </div>

        <div className="flex items-center gap-3 mb-4">
          <Button variant="primary" size="sm" onClick={handleSubmit} disabled={submitted}>
            <CheckCircle size={14} /> Submit Fix
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {submitted && (
          <div className={correct ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-400/20"}>
            <div className="p-3 rounded-lg">
              <span className={`flex items-center gap-2 text-xs font-bold ${correct ? "text-emerald-600" : "text-rose-600"}`}>
                {correct ? <CheckCircle size={14} /> : <XCircle size={14} />}
                {correct ? "Bug fixed successfully!" : "Not quite right. Keep trying."}
              </span>
              {!correct && hint && (
                <p className="text-xs text-text-secondary mt-2">Hint: {hint}</p>
              )}
            </div>
          </div>
        )}
      </div>
    </Card>
  );
}
