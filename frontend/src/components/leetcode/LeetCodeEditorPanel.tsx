import { useCallback, useEffect, useMemo, useState } from "react";
import Editor from "@monaco-editor/react";
import { motion } from "framer-motion";
import { Activity, Bug, CheckCircle2, Copy, Play, RotateCcw, Send, Terminal, Timer, XCircle, Bot } from "lucide-react";
import api from "../../services/api";
import { browserCompilerEnabled, runBrowserCode, runBrowserTests, isStandaloneProgram } from "../../services/browserCompiler";
import { parseFunctionContract, supportsFunctionContract } from "../../services/browserFunctionHarness";
import useReducedMotion from "../../hooks/useReducedMotion";
import { Mentor } from "../../design-system/Mentor";
import { normalizeTrace } from "../../utils/tracePresentation.mjs";
import { questionIntelligenceApi, type CompilerEvidenceResponse } from "../../services/api/questionIntelligence";

const LANGUAGES = [
  { id: "python", label: "Python" },
  { id: "c", label: "C" },
  { id: "cpp", label: "C++" },
  { id: "java", label: "Java" },
  { id: "javascript", label: "JavaScript" },
  { id: "typescript", label: "TypeScript" },
  { id: "go", label: "Go" },
  { id: "rust", label: "Rust" },
];

const DEFAULT_CODE: Record<string, string> = {
  c: "#include <stdio.h>\nint main(void) { return 0; }",
  python: `def solution(nums, target):\n    # Write your solution here\n    pass`,
  cpp: `class Solution {\npublic:\n    // Write your solution here\n};`,
  java: `class Solution {\n    // Write your solution here\n}`,
  javascript: `function solution(nums, target) {\n  // Write your solution here\n}`,
  typescript: `function solution(nums: number[], target: number): any {\n  // Write your solution here\n}`,
  go: `package main\n\nfunc main() {\n  // Write your solution here\n}`,
  rust: `fn main() {\n    // Write your solution here\n}`,
};

function cacheKey(problemId: string, language: string) {
  return `pp_solve_code_${problemId}_${language}`;
}

function loadCachedCode(problemId: string, language: string) {
  try {
    const raw = localStorage.getItem(cacheKey(problemId, language));
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.code && Date.now() - parsed.ts < 7 * 86400000) return parsed.code;
  } catch {}
  return null;
}

function saveCachedCode(problemId: string, language: string, code: string) {
  try {
    localStorage.setItem(cacheKey(problemId, language), JSON.stringify({ code, ts: Date.now() }));
  } catch {}
}

function getDefaultLanguage(problem: any) {
  const text = JSON.stringify(problem || {}).toLowerCase();
  if (text.includes("javascript") || text.includes("js")) return "javascript";
  return "python";
}

function formatMemory(bytes: number | null | undefined) {
  if (!bytes) return "0 MB";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function summarizeVerdict(result: any) {
  if (!result) return { label: "Ready", tone: "text-brand-muted", detail: "Run samples or submit your solution" };
  if (result.surface === "practice" || result.source === "browser-practice") return {label: result.all_passed ? "Samples passed" : result.success ? "Practice run finished" : "Practice run failed", tone: result.success ? "text-emerald-600" : "text-brand-coral", detail:"Practice only — submit for server grading"};
  if (result.solved || result.all_passed) {
    return { label: "Accepted", tone: "text-emerald-600", detail: result.summary || "All checks passed" };
  }
  if (result.results?.some((r: any) => !r.passed)) {
    return { label: "Wrong Answer", tone: "text-brand-coral", detail: result.summary || "Some tests failed" };
  }
  if (result.stderr || result.error) {
    return { label: "Error", tone: "text-brand-coral", detail: result.error || result.stderr || "Execution failed" };
  }
  return { label: "Done", tone: "text-brand-secondary", detail: result.summary || "" };
}

type WorkspaceMode = "sample" | "input" | "result" | "evidence" | "submissions";

type TraceEvidence = {
  runtime?: CompilerEvidenceResponse;
  staticAnalysis?: CompilerEvidenceResponse;
  runtimeError?: string;
  staticError?: string;
};

function evidenceLabel(kind: string | undefined) {
  switch (kind) {
    case "recorded": return "Recorded runtime";
    case "observed": return "Browser observation · practice only";
    case "static": return "Static source landmarks";
    case "illustrative": return "Illustrative only · not measured";
    case "queued": return "Queued · awaiting worker";
    default: return "Unavailable";
  }
}

function failureSignal(result: any, fallback = "No diagnostic returned") {
  const declared = typeof result?.error_type === "string" ? result.error_type : "";
  if (declared) return declared.replace(/[_.-]+/g, " ");
  const raw = [result?.compile_error, result?.stderr, result?.error, fallback].filter(Boolean).join(" ").toLowerCase();
  if (raw.includes("timeout") || raw.includes("timed out")) return "Timeout";
  if (result?.compile_error || /syntax|compile|compiler/.test(raw)) return "Compile or syntax error";
  if (result?.results?.some((row: any) => !row.passed)) return "Output mismatch";
  if (result?.stderr || result?.error) return "Runtime error";
  return "Execution failed";
}

function asCompilerEvidence(trace: {
  evidence_kind: "runtime_verified" | "static_ast" | "illustrative" | "unavailable";
  source: string;
  execution_verified: boolean;
  steps: Array<Record<string, unknown>>;
  message?: string | null;
  error_code?: string | null;
}): CompilerEvidenceResponse {
  const source = trace.evidence_kind === "runtime_verified"
    ? "runtime_trace"
    : trace.evidence_kind === "static_ast"
      ? "static_ast"
      : trace.evidence_kind === "illustrative"
        ? "ai_trace"
        : "unavailable";
  return {
    success: trace.evidence_kind !== "unavailable",
    source,
    execution_verified: trace.execution_verified,
    trace_kind: trace.evidence_kind,
    steps: trace.steps,
    error: trace.evidence_kind === "unavailable" ? trace.message || trace.error_code || "Trace unavailable" : undefined,
  };
}

type Props = {
  problemId: string;
  problem?: any;
  className?: string;
  onSolved?: (result: any) => void;
  onResult?: (result: any) => void;
};

export default function LeetCodeEditorPanel({ problemId, problem, className = "", onSolved, onResult }: Props) {
  const reduced = useReducedMotion();
  const [language, setLanguage] = useState(() => getDefaultLanguage(problem));
  const [code, setCode] = useState(() => loadCachedCode(problemId, getDefaultLanguage(problem)) || DEFAULT_CODE[getDefaultLanguage(problem)]);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string>("");
  const [customInput, setCustomInput] = useState("");
  const [mode, setMode] = useState<WorkspaceMode>("sample");
  const [traceEvidence, setTraceEvidence] = useState<TraceEvidence | null>(null);
  const [traceLoading, setTraceLoading] = useState(false);
  const [traceError, setTraceError] = useState("");
  const [captainMessage, setCaptainMessage] = useState<string>("");
  const [captainLoading, setCaptainLoading] = useState(false);
  const [captainMood, setCaptainMood] = useState<"welcome" | "briefing" | "proud" | "encouraging" | "serious" | "celebrating">("encouraging");

  const samples = useMemo(() => {
    const visible = Array.isArray(problem?.visible_test_cases) ? problem.visible_test_cases : [];
    if (visible.length) return visible.slice(0, 4).map((tc: any, index: number) => ({
      id: index + 1,
      input: tc.input || tc.stdin || "",
      expected: tc.expected || tc.expected_output || "",
    }));
    const examples = Array.isArray(problem?.examples) ? problem.examples : [];
    return examples.slice(0, 3).map((ex: any, index: number) => ({
      id: index + 1,
      input: ex.input || ex.input_text || "",
      expected: ex.output || ex.output_text || "",
    }));
  }, [problem]);

  useEffect(() => {
    const nextLanguage = getDefaultLanguage(problem);
    setLanguage(nextLanguage);
    const cached = loadCachedCode(problemId, nextLanguage);
    setCode(cached || DEFAULT_CODE[nextLanguage] || DEFAULT_CODE.python);
    setResult(null);
    setError("");
    setCustomInput(samples[0]?.input || "");
    setTraceEvidence(null);
    setTraceError("");
    setMode("sample");
  }, [problemId, problem, samples]);

  useEffect(() => {
    saveCachedCode(problemId, language, code);
  }, [problemId, language, code]);

  const handleReset = () => {
    const fallback = DEFAULT_CODE[language] || DEFAULT_CODE.python;
    setCode(loadCachedCode(problemId, language) || fallback);
    setResult(null);
    setError("");
    setTraceEvidence(null);
    setTraceError("");
  };

  const handleCopy = async () => {
    await navigator.clipboard?.writeText(code);
  };

  const runSamples = useCallback(async () => {
    setRunning(true);
    setError("");
    try {
      const contract = parseFunctionContract(problem?.browser_function?.[language]);
      const useFunction = contract !== null && supportsFunctionContract(language,contract) && samples.length > 0;
      const local = browserCompilerEnabled(language) && (isStandaloneProgram(language, code) || useFunction);
      if (samples.length > 0) {
        const data: any = local ? await runBrowserTests(language, code, samples.map(s => ({input:s.input, expected:s.expected})), undefined, useFunction && !isStandaloneProgram(language,code) ? contract! : undefined) : await api.executeCompilerTestCases({
          code,
          language,
          test_cases: samples.map((s) => ({ input: s.input, expected: s.expected })),
          timeout: 10,
        });
        setResult({ kind: "samples", surface: "practice", ...data });
        setMode("result");
      } else {
        const data: any = local ? await runBrowserCode(language, code) : await api.executeCompilerCode({ code, language, stdin: "", timeout: 10 });
        setResult({ kind: "run", surface: "practice", ...data });
        setMode("result");
      }
    } catch (err: any) {
      setError(err?.message || "Failed to run code");
      setMode("result");
    } finally {
      setRunning(false);
    }
  }, [code, language, samples, problem]);

  const runCustomInput = useCallback(async () => {
    setRunning(true);
    setError("");
    try {
      const local = browserCompilerEnabled(language) && isStandaloneProgram(language, code);
      const data: any = local
        ? await runBrowserCode(language, code, customInput)
        : await questionIntelligenceApi.runPractice({ code, language, stdin: customInput, timeout: 10 });
      setResult({ kind: "custom", surface: "practice", ...data });
      setMode("result");
    } catch (err: any) {
      setError(err?.message || "Failed to run custom input");
      setMode("result");
    } finally {
      setRunning(false);
    }
  }, [code, customInput, language]);

  const inspectCode = useCallback(async () => {
    setTraceLoading(true);
    setTraceError("");
    setTraceEvidence(null);
    setMode("evidence");

    const [runtime, staticAnalysis] = await Promise.allSettled([
      questionIntelligenceApi.traceQuestionCode(problemId, { code, language, stdin: customInput }).then(asCompilerEvidence),
      questionIntelligenceApi.analyzeSource({ code, language }),
    ]);
    const next: TraceEvidence = {};
    if (runtime.status === "fulfilled") next.runtime = runtime.value;
    else next.runtimeError = runtime.reason instanceof Error ? runtime.reason.message : "Runtime trace unavailable.";
    if (staticAnalysis.status === "fulfilled") next.staticAnalysis = staticAnalysis.value;
    else next.staticError = staticAnalysis.reason instanceof Error ? staticAnalysis.reason.message : "Static source inspection unavailable.";
    if (!next.runtime && !next.staticAnalysis) setTraceError("No trace or source evidence is available for this run.");
    setTraceEvidence(next);
    setTraceLoading(false);
  }, [code, customInput, language]);

  const submitSolution = useCallback(async () => {
    setSubmitting(true);
    setError("");
    try {
      const data = await api.questions.submitCode(problemId, { code, language });
      setResult({ kind: "submit", surface: "server-grading", ...data });
      setMode("result");
      onResult?.(data);
      if (data?.passed || data?.all_passed) onSolved?.(data);
    } catch (err: any) {
      setError(err?.message || "Failed to submit solution");
      setMode("result");
    } finally {
      setSubmitting(false);
    }
  }, [code, language, problemId, onSolved, onResult]);

  const askCaptainByte = useCallback(async () => {
    setCaptainLoading(true);
    setCaptainMood("encouraging");
    try {
      const data = await api.captainByte.respond({
        activity_type: "practice",
        skill_id: problem?.skill_id || problem?.topic || "coding",
        language,
        code,
        output: result?.stdout || result?.output || undefined,
        expected_output: problem?.visible_test_cases?.[0]?.expected || undefined,
        error_message: error || undefined,
        test_results: result?.results || undefined,
        hints_used: 0,
        attempt_number: 1,
        time_spent_seconds: 0,
        question_id: problemId,
        metadata: {
          problem_title: problem?.title || problem?.question_title,
          difficulty: problem?.difficulty,
          verdict: summarizeVerdict(result).label,
        },
      });
      setCaptainMessage(data.message || "Captain Byte is thinking...");
    } catch (err: any) {
      setCaptainMessage("Captain Byte is taking a break. Try running your code first, then ask for help.");
    } finally {
      setCaptainLoading(false);
    }
  }, [code, language, problem, problemId, result, error, summarizeVerdict]);

  const verdict = summarizeVerdict(result);
  const completedCount = result?.results?.filter((r: any) => r.passed).length || 0;
  const totalCount = result?.results?.length || 0;
  const lineCount = Math.max(1, code.split(/\r?\n/).length);
  const runtimeTrace = traceEvidence?.runtime ? normalizeTrace(traceEvidence.runtime, lineCount) : null;
  const staticTrace = traceEvidence?.staticAnalysis ? normalizeTrace(traceEvidence.staticAnalysis, lineCount) : null;
  const practiceResult = result?.surface === "practice";
  const outputText = practiceResult && typeof (result?.stdout ?? result?.output) === "string"
    ? String(result.stdout ?? result.output)
    : "";
  const diagnosticText = result?.compile_error || result?.stderr || result?.error;

  return (
    <motion.section
      initial={reduced ? {} : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className={`flex h-full min-h-0 flex-col overflow-hidden rounded-3xl border border-brand-primary/10 bg-white shadow-soft-lg ${className}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale px-4 py-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">
            <Terminal size={11} />
            Code
          </div>
          <div className={`mt-1 text-sm font-semibold ${verdict.tone}`}>{verdict.label}</div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs text-text-primary outline-none"
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.id} value={lang.id}>{lang.label}</option>
            ))}
          </select>
          <button
            onClick={runSamples}
            disabled={running}
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand-secondary px-3 py-2 text-xs font-semibold text-text-primary transition-colors hover:bg-nature-moss disabled:opacity-50"
          >
            <Play size={12} />
            Run samples
          </button>
          <button
            onClick={inspectCode}
            disabled={traceLoading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary disabled:opacity-50"
          >
            <Bug size={12} />
            {traceLoading ? "Inspecting…" : "Trace & debug"}
          </button>
          <button
            onClick={submitSolution}
            disabled={submitting}
            className="inline-flex items-center gap-1.5 rounded-xl bg-brand-primary px-3 py-2 text-xs font-semibold text-white transition-colors hover:opacity-90 disabled:opacity-50"
          >
            <Send size={12} />
            Submit
          </button>
          <button
            onClick={handleReset}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
          >
            <RotateCcw size={12} />
            Reset
          </button>
          <button
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary"
          >
            <Copy size={12} />
            Copy
          </button>
          <button
            onClick={askCaptainByte}
            disabled={captainLoading}
            className="inline-flex items-center gap-1.5 rounded-xl border border-brand-primary/15 bg-white px-3 py-2 text-xs font-semibold text-brand-muted transition-colors hover:text-text-primary disabled:opacity-50"
          >
            <Bot size={12} />
            Captain Byte
          </button>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col">
        <div className="min-h-[320px] flex-1 border-b border-brand-primary/10">
          <Editor
            height="100%"
            language={language === "cpp" ? "cpp" : language === "typescript" ? "typescript" : language}
            theme="vs-light"
            value={code}
            onChange={(value) => setCode(value || "")}
            options={{
              minimap: { enabled: false },
              fontSize: 14,
              lineNumbers: "on",
              tabSize: 2,
              wordWrap: "on",
              automaticLayout: true,
              scrollBeyondLastLine: false,
              padding: { top: 14 },
              bracketPairColorization: { enabled: true },
            }}
          />
        </div>

        <div className="border-t border-brand-primary/10 bg-brand-bg px-4 py-3">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setMode("sample")}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${mode === "sample" ? "bg-brand-primary text-white" : "bg-white text-brand-muted"}`}
            >
              Samples
            </button>
            <button
              onClick={() => setMode("input")}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${mode === "input" ? "bg-brand-primary text-white" : "bg-white text-brand-muted"}`}
            >
              Custom input
            </button>
            <button
              onClick={() => setMode("result")}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${mode === "result" ? "bg-brand-primary text-white" : "bg-white text-brand-muted"}`}
            >
              Output
            </button>
            <button
              onClick={() => setMode("evidence")}
              className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${mode === "evidence" ? "bg-brand-primary text-white" : "bg-white text-brand-muted"}`}
            >
              <Activity size={12} />
              Trace & debug
            </button>
            <button
              onClick={() => setMode("submissions")}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition-colors ${mode === "submissions" ? "bg-brand-primary text-white" : "bg-white text-brand-muted"}`}
            >
              Submissions
            </button>
            <div className="ml-auto flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.22em] text-brand-muted">
              <Timer size={11} />
              LeetCode mode
            </div>
          </div>
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto bg-white px-4 py-4">
          {mode === "sample" && (
            <div className="space-y-3">
              {samples.length > 0 ? samples.map((sample, index) => (
                <div key={sample.id} className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                  <div className="mb-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted">Example {index + 1}</div>
                  <div className="grid gap-3 md:grid-cols-2">
                    <div>
                      <div className="mb-1 text-xs font-semibold text-brand-muted">Input</div>
                      <pre className="whitespace-pre-wrap rounded-xl bg-white p-3 font-mono text-xs text-text-primary">{sample.input || "(empty)"}</pre>
                    </div>
                    <div>
                      <div className="mb-1 text-xs font-semibold text-brand-muted">Expected</div>
                      <pre className="whitespace-pre-wrap rounded-xl bg-white p-3 font-mono text-xs text-text-primary">{sample.expected || "(empty)"}</pre>
                    </div>
                  </div>
                </div>
              )) : (
                <div className="rounded-2xl border border-dashed border-brand-primary/20 bg-brand-bg p-5 text-sm text-brand-muted">
                  No visible samples. Use Submit to run hidden tests.
                </div>
              )}
            </div>
          )}

          {mode === "input" && (
            <div className="space-y-3">
              <div>
                <div className="flex items-center justify-between gap-3">
                  <label htmlFor="question-custom-input" className="text-xs font-semibold text-text-primary">Standard input</label>
                  <span className="text-[10px] font-mono uppercase tracking-[0.16em] text-text-muted">Practice only</span>
                </div>
                <textarea
                  id="question-custom-input"
                  aria-label="Custom input"
                  value={customInput}
                  onChange={(event) => setCustomInput(event.target.value)}
                  placeholder="Enter stdin for this run…"
                  className="mt-2 min-h-28 w-full resize-y rounded-2xl border border-brand-primary/10 bg-brand-bg p-3 font-mono text-xs text-text-primary outline-none transition-colors focus:border-brand-primary/40"
                  spellCheck={false}
                />
              </div>
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                <p className="max-w-xl text-xs leading-5 text-brand-muted">Run your current source against this input only. It does not change the assessment attempt or reveal private tests.</p>
                <button
                  type="button"
                  onClick={runCustomInput}
                  disabled={running}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-brand-secondary px-3 py-2 text-xs font-semibold text-text-primary transition-colors hover:bg-nature-moss disabled:opacity-50"
                >
                  <Play size={12} />
                  {running ? "Running…" : "Run custom input"}
                </button>
              </div>
            </div>
          )}

          {mode === "result" && (
            <div className="space-y-3">
              {running && (
                <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4 text-sm text-brand-muted">
                  Running...
                </div>
              )}
              {error && (
                <div className="rounded-2xl border border-brand-coral/20 bg-brand-coral-pale p-4 text-sm text-brand-coral">
                  {error}
                </div>
              )}
                  {result && !error && (
                    <div className="space-y-3">
                      <div className={`flex items-start gap-3 rounded-2xl border p-4 ${practiceResult ? "border-brand-primary/10 bg-brand-bg" : "border-emerald-200 bg-emerald-50"}`}>
                        <Activity size={16} className={`mt-0.5 shrink-0 ${practiceResult ? "text-brand-muted" : "text-emerald-600"}`} />
                        <div>
                          <div className="text-xs font-semibold uppercase tracking-[0.14em] text-text-primary">
                            {practiceResult ? "Browser practice" : "Authoritative server grading"}
                          </div>
                          <p className="mt-1 text-xs leading-5 text-text-muted">
                            {practiceResult ? "This run is feedback only. Submit when you want the server-owned assessment result." : "Private tests and answer keys remain server-side; this response is the grading record."}
                          </p>
                        </div>
                      </div>
                      {captainMessage && (
                        <Mentor
                          mood={captainMood}
                          message={captainMessage}
                          size="compact"
                          className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4"
                        />
                      )}
                      <div className={`rounded-2xl border p-4 ${result.solved || result.all_passed ? "border-emerald-200 bg-emerald-50" : "border-brand-gold/20 bg-brand-gold-pale"}`}>
                    <div className={`text-sm font-semibold ${result.solved || result.all_passed ? "text-emerald-700" : "text-brand-coral"}`}>
                      {result.summary || verdict.detail}
                    </div>
                    <div className="mt-2 flex flex-wrap gap-3 text-xs text-brand-muted">
                      {typeof result.score === "number" && <span>Score: {result.score}%</span>}
                      {typeof result.xp_gained === "number" && <span>Diamonds: +{result.xp_gained}</span>}
                      {typeof result.execution_time === "number" && <span>Time: {result.execution_time.toFixed(3)}s</span>}
                      {typeof result.memory_usage === "number" && <span>Memory: {formatMemory(result.memory_usage)}</span>}
                      {totalCount > 0 && <span>{completedCount}/{totalCount} passed</span>}
                    </div>
                  </div>

                  {practiceResult && outputText && (
                    <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                      <div className="mb-2 flex items-center justify-between gap-3">
                        <div className="text-xs font-semibold uppercase tracking-[0.14em] text-text-primary">Program output</div>
                        <span className="text-[10px] font-mono uppercase tracking-[0.16em] text-text-muted">Local observation</span>
                      </div>
                      <pre className="max-h-48 overflow-auto whitespace-pre-wrap rounded-xl bg-white p-3 font-mono text-xs text-text-primary">{outputText}</pre>
                    </div>
                  )}

                  {diagnosticText && (
                    <div className="rounded-2xl border border-brand-coral/20 bg-brand-coral-pale p-4">
                      <div className="text-xs font-semibold uppercase tracking-[0.14em] text-brand-coral">{failureSignal(result)}</div>
                      <pre className="mt-2 max-h-40 overflow-auto whitespace-pre-wrap font-mono text-xs text-brand-coral">{String(diagnosticText)}</pre>
                    </div>
                  )}

                  {result.results?.length > 0 && (
                    <div className="space-y-2">
                      {result.results.map((row: any, index: number) => (
                        <div key={index} className={`flex items-center gap-3 rounded-2xl border px-4 py-3 ${row.passed ? "border-emerald-200 bg-emerald-50" : "border-brand-coral/20 bg-brand-coral-pale"}`}>
                          {row.passed ? <CheckCircle2 size={16} className="text-emerald-600" /> : <XCircle size={16} className="text-brand-coral" />}
                          <div className="min-w-0 flex-1">
                            <div className="text-sm font-medium text-text-primary">Test {index + 1}</div>
                            {!row.passed && row.actual && practiceResult && row.is_hidden !== true && <div className="mt-1 text-xs text-brand-muted">Actual: {row.actual}</div>}
                          </div>
                          {typeof row.execution_time === "number" && <div className="text-xs font-mono text-brand-muted">{row.execution_time.toFixed(3)}s</div>}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {mode === "evidence" && (
            <div className="space-y-4">
              {traceLoading && (
                <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4 text-sm text-text-muted" role="status">
                  Inspecting the existing runtime and source-analysis services…
                </div>
              )}
              {!traceLoading && (
                <>
                  <div className="grid gap-3 md:grid-cols-2">
                    <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="text-xs font-semibold uppercase tracking-[0.14em] text-text-primary">Runtime trace</div>
                        <span className="rounded-full border border-brand-primary/10 bg-white px-2 py-1 text-[10px] font-semibold text-text-muted">
                          {evidenceLabel(runtimeTrace?.kind)}
                        </span>
                      </div>
                      <p className="mt-2 text-xs leading-5 text-text-muted">
                        {runtimeTrace?.message || traceEvidence?.runtimeError || "No runtime trace response was returned."}
                      </p>
                    </div>
                    <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4">
                      <div className="flex items-center justify-between gap-3">
                        <div className="text-xs font-semibold uppercase tracking-[0.14em] text-text-primary">Source analysis</div>
                        <span className="rounded-full border border-brand-primary/10 bg-white px-2 py-1 text-[10px] font-semibold text-text-muted">
                          {evidenceLabel(staticTrace?.kind)}
                        </span>
                      </div>
                      <p className="mt-2 text-xs leading-5 text-text-muted">
                        {staticTrace?.message || traceEvidence?.staticError || "No static source response was returned."}
                      </p>
                    </div>
                  </div>

                  {traceError && (
                    <div className="rounded-2xl border border-brand-coral/20 bg-brand-coral-pale p-4 text-sm text-brand-coral">
                      {traceError}
                    </div>
                  )}

                  {runtimeTrace && runtimeTrace.steps.length > 0 && runtimeTrace.kind !== "unavailable" && runtimeTrace.kind !== "queued" && (
                    <div className="rounded-2xl border border-brand-primary/10 bg-white p-4">
                      <div className="mb-3 flex items-center justify-between gap-3">
                        <div>
                          <div className="text-xs font-semibold uppercase tracking-[0.14em] text-text-primary">Trace events</div>
                          <p className="mt-1 text-xs text-text-muted">Only values provided by the selected evidence source are shown.</p>
                        </div>
                        <span className="text-xs tabular-nums text-text-muted">{runtimeTrace.steps.length} shown</span>
                      </div>
                      <div className="space-y-2">
                        {runtimeTrace.steps.slice(0, 12).map((step, index) => (
                          <div key={`${step.line ?? "na"}-${index}`} className="rounded-xl border border-brand-primary/10 bg-brand-bg p-3">
                            <div className="flex items-start justify-between gap-3">
                              <div className="text-sm font-medium text-text-primary">{step.action}</div>
                              <span className="shrink-0 text-[10px] font-mono uppercase tracking-[0.12em] text-text-muted">
                                {step.line ? `Line ${step.line}` : "Line unavailable"}
                              </span>
                            </div>
                            {step.explanation && <p className="mt-1 text-xs leading-5 text-text-muted">{step.explanation}</p>}
                            {step.cells.length > 0 && (
                              <div className="mt-2 flex flex-wrap gap-2">
                                {step.cells.map((cell) => (
                                  <span key={cell.label} className="rounded-lg border border-brand-primary/10 bg-white px-2 py-1 font-mono text-[11px] text-text-primary">
                                    {cell.label} = {cell.value}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                      {runtimeTrace.output && (
                        <div className="mt-3 border-t border-brand-primary/10 pt-3">
                          <div className="mb-1 text-[10px] font-mono uppercase tracking-[0.16em] text-text-muted">Observed output</div>
                          <pre className="whitespace-pre-wrap rounded-xl bg-brand-bg p-3 font-mono text-xs text-text-primary">{runtimeTrace.output}</pre>
                        </div>
                      )}
                    </div>
                  )}

                  <div className="rounded-2xl border border-brand-primary/10 bg-brand-bg p-4 text-xs leading-5 text-text-muted">
                    <div className="font-semibold text-text-primary">Evidence boundary</div>
                    <p className="mt-1">Recorded runtime is shown only when the response explicitly carries verified runtime provenance. Static landmarks, browser observations, illustrative traces, queued jobs, and unavailable responses are labeled as such and never become grading evidence.</p>
                  </div>
                </>
              )}
            </div>
          )}

          {mode === "submissions" && (
            <div className="rounded-2xl border border-dashed border-brand-primary/20 bg-brand-bg p-5 text-sm text-brand-muted">
              Submission history is shown in the full compiler and the backend record keeps the solved state.
            </div>
          )}
        </div>
      </div>
    </motion.section>
  );
}
