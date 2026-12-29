import React, { useState, useCallback, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { CheckCircle, XCircle, Terminal, Play, RefreshCw } from "lucide-react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";
import api from "@/services/api";
import { browserCompilerEnabled, runBrowserCode } from "@/services/browserCompiler";

/**
 * CodeSandbox — Code construction laboratory.
 *
 * Students write code that is graded server-side against test cases.
 * Server-authoritative evaluation through the compiler service.
 */

interface CodeSandboxProps {
  skillId?: string;
  sessionId?: string;
  sessionStudentId?: string;
  starterCode: string;
  language: string;
  stdin?: string;
  functionName?: string;
  signature?: string;
  description?: string;
  testCases: Array<{ input: unknown[]; expected: unknown }>;
  hiddenTests?: number;
  passingScore?: number;
  maxAttempts?: number;
  scored?: boolean;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  onGrade?: (code: string) => Promise<{ correct: boolean | null; feedback: string }>;
  misconceptionFeedback?: Record<string, string>;
}

export default function CodeSandbox({
  skillId = "coding.variables",
  sessionId,
  sessionStudentId,
  starterCode,
  language = "python",
  stdin = "",
  functionName,
  signature,
  description,
  testCases = [],
  hiddenTests = 0,
  passingScore = 70,
  maxAttempts = 3,
  scored = true,
  onAction,
  onGrade,
  misconceptionFeedback,
}: CodeSandboxProps) {
  const [code, setCode] = useState(starterCode);
  const [practiceStdin, setPracticeStdin] = useState(stdin);
  const [result, setResult] = useState<{
    success: boolean;
    passed: boolean;
    stdout: string;
    stderr: string;
    testResults?: Array<{ passed: boolean; expected: unknown; actual: unknown }>;
  } | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [practiceRunning, setPracticeRunning] = useState(false);
  const [grading, setGrading] = useState(false);
  const [practiceOutput, setPracticeOutput] = useState("");
  const [attempts, setAttempts] = useState(0);
  const [feedback, setFeedback] = useState("");
  const [sessionIdFromProp, setSessionId] = useState<string | null>(null);
  const [localStudentId,setLocalStudentId] = useState<string | null>(null);

  useEffect(() => {
    const init = async () => {
      try {
        if (!scored || (sessionId && sessionStudentId)) return; // Unscored preview never opens a grading session
        const started = await api.lessonRuntime.startSession(skillId);
        setSessionId(started.session_id);
        setLocalStudentId(started.student_id);
      } catch {
        // Local fallback
      }
    };
    init();
  }, [skillId, sessionId, sessionStudentId, scored]);

  const handleSubmit = useCallback(async () => {
    if (!scored || grading) return;
    setSubmitted(true);

    const sid = sessionId || sessionIdFromProp;
    const student = sessionStudentId || localStudentId;
    if (!sid || !student) {
      setResult(null);
      setFeedback("An authorized lesson session is required to grade code.");
      return;
    }
    try {
      setGrading(true);
      const result = onGrade ? await onGrade(code) : await api.lessonRuntime.submitInteraction(
        sid, student, "run_tests",
        { submission_id: crypto.randomUUID(), code }
      );
      if (result.correct === null) {
        setResult(null);
        setFeedback(result.feedback || "No verified result was recorded.");
        return;
      }
      setAttempts((a) => a + 1);
      setResult({
        success: result.correct === true, passed: result.correct === true,
        stdout: result.feedback || "", stderr: "", testResults: [],
      });
      setFeedback(result.feedback || "Server returned no verified verdict.");
      if (!onGrade && result.correct === true) onAction?.("complete", {});
    } catch {
      setResult(null);
      setFeedback("Grading unavailable. No successful result was recorded.");
    } finally {
      setGrading(false);
    }
  }, [code, scored, grading, sessionId, sessionStudentId, sessionIdFromProp, localStudentId, onAction, onGrade]);

  const handleReset = useCallback(() => {
    setCode(starterCode);
    setPracticeStdin(stdin);
    setResult(null);
    setSubmitted(false);
    setAttempts(0);
    setFeedback("");
  }, [starterCode, stdin]);

  return (
    <Card tone="coding" interactive={false} className="max-w-2xl mx-auto">
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">Code Laboratory</h3>
            <p className="text-xs text-text-muted">
              {scored ? "Write code that passes server-graded tests" : "Local preview · ungraded · progress is not persisted"}
            </p>
          </div>
          <span className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded">
            {language}
          </span>
        </div>
      </div>

      <div className="p-6">
        {signature && (
          <div className="mb-4 p-3 rounded-lg bg-surface font-mono text-xs text-text-muted border border-border">
            {signature}
          </div>
        )}

        {description && (
          <p className="text-xs text-text-secondary mb-4">{description}</p>
        )}

        <div className="mb-4 rounded-lg border border-border overflow-hidden">
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            rows={10}
            className="w-full h-48 p-3 font-mono text-sm bg-white text-text-primary focus:outline-none"
            spellCheck={false}
          ></textarea>
        </div>

        {!scored && (
          <label className="mb-4 block text-xs font-semibold text-text-secondary">
            Program input (stdin)
            <textarea
              aria-label="Program input (stdin)"
              value={practiceStdin}
              onChange={(event) => setPracticeStdin(event.target.value)}
              rows={2}
              className="mt-2 w-full rounded-lg border border-border bg-white p-3 font-mono text-sm text-text-primary"
            />
          </label>
        )}

        {result && (
          <div className="mb-4 p-3 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-xs font-bold text-text-muted">
                {result.passed ? "All tests passed" : "Tests failed"}
              </span>
              <span className={`text-xs font-bold ${result.passed ? "text-emerald-600" : "text-rose-600"}`}>
                {result.passed ? "✓" : "✗"}
              </span>
            </div>
            <p className="text-xs text-text-secondary">{result.stdout}</p>
            {result.stderr && (
              <p className="text-xs text-rose-600">{result.stderr}</p>
            )}
          </div>
        )}

        {submitted && feedback && (
          <div className="mb-4 p-3 rounded-lg">
            <span className={`text-xs font-bold ${result?.passed ? "text-emerald-600" : "text-rose-600"}`}>
              {feedback}
            </span>
          </div>
        )}

        {submitted && (
          <p className="text-xs text-text-muted mb-4">
            Attempt {attempts} of {maxAttempts}
          </p>
        )}

        {practiceOutput && <pre className="whitespace-pre-wrap text-xs mb-3" role="status">Local practice (ungraded):{"\n"}{practiceOutput}</pre>}
        <div className="flex gap-3">
          <Button variant="outline" size="sm" disabled={practiceRunning} onClick={async () => {
            setPracticeRunning(true);
            setPracticeOutput("");
            try {
              if (!browserCompilerEnabled(language)) throw new Error("Local practice runtime is not enabled for this language.");
              const run = await runBrowserCode(language, code, practiceStdin);
              setPracticeOutput((run.stdout + "\n" + (run.compile_error || run.stderr)).trim() || (run.success ? "Program finished (no output)" : "Execution failed"));
              onAction?.("run_local", { language, success: run.success });
            } catch (error) { setPracticeOutput(error instanceof Error ? error.message : "Practice unavailable"); }
            finally { setPracticeRunning(false); }
          }}>
            <Play size={14} /> Run
          </Button>
          {scored && <Button variant="primary" size="sm" onClick={handleSubmit} disabled={grading || (submitted && attempts >= maxAttempts)}>
            {submitted && attempts >= maxAttempts ? "Max attempts reached" : "Submit"}
          </Button>}
          <Button variant="ghost" size="sm" onClick={() => {
            setCode(starterCode);
            setPracticeStdin(stdin);
            setResult(null);
            setSubmitted(false);
            setAttempts(0);
            setFeedback("");
          }}>
            <RefreshCw size={14} /> Reset
          </Button>
        </div>
      </div>
    </Card>
  );
}
