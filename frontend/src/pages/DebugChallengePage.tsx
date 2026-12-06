import { useState, useCallback } from "react";
import { useParams, useNavigate } from "react-router-dom";
import {
  Bug, Code2, Play, RefreshCw, CheckCircle, XCircle, Lightbulb, Terminal
} from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface DebugChallengePageProps {
  lessonId?: string;
  buggyCode?: string;
  language?: string;
  errorMessage?: string;
  hint?: string;
  fixedCode?: string;
}

export default function DebugChallengePage({
  lessonId,
  buggyCode = "# Buggy code here",
  language = "python",
  errorMessage = "There is an error in the code below.",
  hint = "Look for common syntax or logic issues.",
  fixedCode = "# Fixed code",
}: DebugChallengePageProps) {
  const [userCode, setUserCode] = useState(buggyCode);
  const [runMessage,setRunMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);
  const navigate = useNavigate();

  const handleSubmit = useCallback(() => {
    const isCorrect = userCode.trim() === fixedCode.trim() && fixedCode !== "# Fixed code";
    setCorrect(isCorrect);
    setSubmitted(true);
  }, [userCode, fixedCode]);

  const handleReset = useCallback(() => {
    setUserCode(buggyCode);
    setSubmitted(false);
    setCorrect(null);
  }, [buggyCode]);

  const handleRun = useCallback(async () => {
    try {
      const result = await api.compiler.executeCode({ language, code: userCode });
      setRunMessage(result.success ? result.output || "Program ran without output." : result.error || "Execution failed.");
    } catch (err: any) {
      setRunMessage(err?.message || "Execution unavailable.");
    }
  }, [userCode, language]);

  return (
    <Card tone="programming" interactive={false} className="max-w-3xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Bug size={14} className="text-rose-500" />
            <h3 className="font-bold text-text-primary text-sm">Debug Challenge</h3>
          </div>
          {submitted && (
            <span className={`text-[10px] font-bold ${correct ? "text-emerald-600" : "text-rose-600"}`}>
              {correct ? "Matches example solution" : "Compare with example"}
            </span>
          )}
        </div>
      </div>

      <div className="p-6">
        {runMessage && <pre role="status" className="mb-3 whitespace-pre-wrap rounded-lg border p-3 text-xs">{runMessage}</pre>}
        <div className="mb-6">
          <div className="flex items-start gap-3">
            <Lightbulb size={16} className="text-amber-500 mt-0.5" />
            <div>
              <p className="text-sm text-text-secondary">{errorMessage}</p>
              <p className="text-xs text-text-muted mt-1">Fix the code below to resolve the error.</p>
            </div>
          </div>
        </div>

        <div className="mb-6">
          <textarea
            value={userCode}
            onChange={(e) => setUserCode(e.target.value)}
            rows={10}
            className="w-full font-mono text-xs bg-black/50 border border-border rounded-lg p-3 text-text-primary focus:outline-none focus:border-primary"
          />
        </div>

        <div className="flex items-center gap-3 mb-6">
          <Button variant="outline" size="sm" onClick={handleRun}>
            <Terminal size={14} className="mr-2" /> Run Code
          </Button>
          <Button variant="primary" size="sm" onClick={handleSubmit} disabled={submitted}>
            {submitted ? <RefreshCw size={14} /> : <CheckCircle size={14} />}
            {submitted ? "Re-submit" : "Submit Fix"}
          </Button>
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>

        {submitted && (
          <div className={correct ? "bg-emerald-500/10 border border-emerald-500/20" : "bg-rose-500/10 border border-rose-400/20"}>
            <div className="p-3 rounded-lg">
              <div className="flex items-center gap-2">
                {correct ? <CheckCircle size={14} className="text-emerald-600" /> : <XCircle size={14} className="text-rose-600" />}
                <span className={`text-xs font-bold ${correct ? "text-emerald-600" : "text-rose-600"}`}>
                  {correct ? "Bug fixed successfully!" : "Not quite right — keep trying."}
                </span>
              </div>
              {!correct && hint && (
                <p className="text-xs text-text-secondary mt-2">
                  <Lightbulb size={12} className="mr-1 text-amber-500" /> Hint: {hint}
                </p>
              )}
            </div>
          </div>
        )}

        {lessonId && correct && (
          <div className="mt-6 pt-6 border-t border-border/50">
            <Button
              variant="outline"
              size="sm"
              onClick={() => navigate(`/learn/lesson/${lessonId}?step=complete`)}
              className="w-full"
            >
              <Code2 size={14} className="mr-2" /> Continue to Next Step
            </Button>
          </div>
        )}
      </div>
    </Card>
  );
}
