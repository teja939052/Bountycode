import { useState, useCallback, useEffect } from "react";
import { CheckCircle, XCircle, Calculator, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";

interface NumericalEntryProps {
  skillId?: string;
  question: string;
  expectedValue: number;
  tolerance?: number;
  hint?: string;
  onComplete?: (correct: boolean) => void;
}

export default function NumericalEntry({
  skillId = "aptitude.percentage_fundamentals",
  question,
  expectedValue,
  tolerance = 0.01,
  hint,
  onComplete,
}: NumericalEntryProps) {
  const [value, setValue] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [correct, setCorrect] = useState<boolean | null>(null);
  const [feedback, setFeedback] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId]);

  const handleSubmit = useCallback(async () => {
    const val = parseFloat(value);
    if (isNaN(val)) return;

    const isCorrect = Math.abs(val - expectedValue) <= tolerance;
    setCorrect(isCorrect);
    setSubmitted(true);

    if (isCorrect) {
      setFeedback("Correct! You've discovered the mathematical relationship.");
      onComplete?.(true);
    } else {
      setFeedback(
        "Incorrect. The correct answer is " +
          expectedValue.toFixed(2) +
          ". " +
          (hint || "")
      );
    }

    if (sessionId) {
      try {
        await api.lessonRuntime.submitInteraction(
          sessionId,
          "student",
          "submit_answer",
          {
            submission_id: "ne_" + Date.now(),
            predicted_value: val,
          }
        );
      } catch {
        // fail-open
      }
    }
  }, [value, skillId, sessionId, expectedValue, tolerance, hint, onComplete]);

  const handleReset = useCallback((): void => {
    setValue("");
    setSubmitted(false);
    setCorrect(null);
    setFeedback("");
  }, []);

  const containerStyle = correct
    ? "p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20"
    : "p-3 rounded-lg bg-rose-500/10 border border-rose-400/20";
  const containerTextStyle = correct
    ? "text-xs font-bold text-emerald-600 flex items-center gap-1"
    : "text-xs font-bold text-rose-600 flex items-center gap-1";
  const inputClass = submitted
    ? "flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:border-primary opacity-50"
    : "flex-1 px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:border-primary";

  return (
    <Card tone="aptitude" interactive={false} className="max-w-lg mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <h3 className="font-bold text-text-primary text-sm">Numerical Challenge</h3>
      </div>

      <div className="p-6">
        <div className="mb-6">
          <p className="text-sm text-text-secondary mb-3">{question}</p>
          <div className="flex gap-3">
            <input
              type="number"
              step="any"
              value={value}
              onChange={(e) => setValue(e.target.value)}
              placeholder="Enter answer"
              disabled={submitted}
              className={inputClass}
            />
            <Button
              variant="primary"
              size="sm"
              onClick={handleSubmit}
              disabled={submitted || !value.trim()}
            >
              Check
            </Button>
          </div>
        </div>

        {submitted && (
          <div className={containerStyle}>
            <span className={containerTextStyle}>
              {correct ? <CheckCircle size={12} /> : <XCircle size={12} />}
              {feedback}
            </span>
          </div>
        )}

        {!submitted && hint && (
          <div className="mt-4 p-3 rounded-lg bg-amber-500/5 border border-amber-500/20">
            <span className="text-xs text-amber-600 flex items-center gap-1">
              <Calculator size={14} /> {hint}
            </span>
          </div>
        )}

        <div className="flex justify-end mt-4">
          <Button variant="ghost" size="sm" onClick={handleReset}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}
