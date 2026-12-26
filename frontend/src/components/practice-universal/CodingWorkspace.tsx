/**
 * Coding Workspace Components - Session 2
 * 
 * Actual React components that render coding practice experiences.
 * These are consumed by the Universal Practice Renderer.
 */

import { useCallback, useEffect, useMemo, useState, useRef } from "react";
import { Play, RotateCcw, Copy, Terminal, Bot, Sparkles, CheckCircle2, XCircle, ArrowRight, Clock, StopCircle } from "lucide-react";
import api from "@/services/api";
import { browserCompilerEnabled, isStandaloneProgram, prepareBrowserRuntime, precompileBrowserCode, runBrowserCode, runBrowserTests, supportsBrowserLanguage, type RuntimeProgress } from "@/services/browserCompiler";
import { buildFunctionProgram, parseFunctionContract, supportsFunctionContract } from "@/services/browserFunctionHarness";
import { Button } from "@/design-system/Button";
import { Card } from "@/design-system/Card";
import CaptainBytePanel from "@/components/captain-byte/CaptainBytePanel";
import useAuthStore from "@/store/authStore";
import { draftKey, executionInputKey, functionStarter, isCurrentExecution, LANGUAGE_STARTERS, normalizeVerifiedSubmission, readDrafts } from "./workspaceState";

// ─── Code Editor Component ─────────────────────────────────────────────

interface CodeEditorProps {
  code: string;
  language: string;
  onCodeChange: (code: string) => void;
  onLanguageChange?: (language: string) => void;
  readOnly?: boolean;
  fontSize?: number;
  wrapLines?: boolean;
  showLineNumbers?: boolean;
  theme?: string;
}

export function CodeEditor({
  code,
  language,
  onCodeChange,
  onLanguageChange,
  readOnly = false,
  fontSize = 14,
  wrapLines = true,
  showLineNumbers = true,
  theme = "light",
}: CodeEditorProps) {
  const editorRef = useRef<HTMLTextAreaElement>(null);

  const handleChange = useCallback(
    (e: React.ChangeEvent<HTMLTextAreaElement>) => {
      onCodeChange((e.target as HTMLTextAreaElement).value);
    },
    [onCodeChange]
  );

  const languages = [
    { id: "python", label: "Python", icon: "🐍" },
    { id: "c", label: "C", icon: "🔷" },
    { id: "cpp", label: "C++", icon: "💎" },
    { id: "java", label: "Java", icon: "☕" },
  ];

  return (
    <div className="flex flex-col h-full border border-brand-primary/10 rounded-2xl bg-white shadow-soft-lg overflow-hidden">
      {/* Editor header */}
      <div className="flex items-center justify-between gap-3 border-b border-brand-primary/5 bg-gradient-to-r from-white to-brand-gold-pale px-3 py-2">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-brand-secondary"></div>
          <div className="w-2 h-2 rounded-full bg-brand-coral/80"></div>
          <div className="w-2 h-2 rounded-full bg-brand-green/80"></div>
        </div>
        <div className="flex items-center gap-3">
          {onLanguageChange ? <select aria-label="Programming language" value={language} onChange={(e) => onLanguageChange(e.target.value)} className="rounded border border-brand-primary/15 bg-white px-2 py-1 text-[10px] font-mono text-brand-muted uppercase">
            {languages.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select> : <span className="text-[10px] font-mono text-brand-muted uppercase">{language.toUpperCase()}</span>}
        </div>
      </div>

      {/* A controlled textarea is intentional: contentEditable spans do not emit
          React change events reliably and used to lose student edits on rerender. */}
      <div className="flex-1 flex min-h-0 bg-white">
        {showLineNumbers && <pre aria-hidden="true" className="select-none overflow-hidden border-r border-brand-primary/5 px-2 py-3 text-right font-mono text-xs leading-6 text-brand-muted">{code.split("\n").map((_, i) => `${i + 1}\n`)}</pre>}
        <textarea
          ref={editorRef}
          aria-label={`${language} source code`}
          value={code}
          onChange={handleChange}
          readOnly={readOnly}
          spellCheck={false}
          wrap={wrapLines ? "soft" : "off"}
          placeholder="Start typing your code here..."
          className="min-h-[18rem] flex-1 resize-none overflow-auto bg-white p-3 font-mono text-sm leading-6 text-text-primary outline-none"
          style={{ fontSize }}
        />
      </div>
    </div>
  );
}

// ─── Public Test Runner Component ──────────────────────────────────────

interface PublicTestRunnerProps {
  code: string;
  language: string;
  testCases: Array<{ input: string; expected: string }>;
  onRun: (code: string, language: string, testCases: Array<{ input: string; expected: string }>) => void;
  running: boolean;
  results?: Array<{ passed: boolean; input: string; expected: string; actual: string; executionTime: number }>;
  onCopy?: (text: string) => void;
}

export function PublicTestRunner({
  code,
  language,
  testCases,
  onRun,
  running,
  results,
  onCopy,
}: PublicTestRunnerProps) {
  const [mode, setMode] = useState<"input" | "result">("input");

  const passedCount = results?.filter((r) => r.passed).length ?? 0;
  const totalCount = results?.length ?? 0;
  const avgTime = results?.length ? results.reduce((sum, r) => sum + r.executionTime, 0) / results.length : 0;

  const handleCopyResult = useCallback(() => {
    if (onCopy && results) {
      const text = results
        .map((r, i) => `Test ${i + 1}: ${r.passed ? "PASS" : "FAIL"}\n  Input: ${r.input}\n  Expected: ${r.expected}\n  Actual: ${r.actual}\n  Time: ${r.executionTime.toFixed(3)}s`)
        .join("\n");
      onCopy(text);
    }
  }, [onCopy, results]);

  return (
    <div className="flex flex-col h-full gap-3 rounded-2xl border border-brand-primary/10 bg-white shadow-soft-lg overflow-hidden">
      {/* Test controls */}
      <div className="flex items-center justify-between gap-3 border-b border-brand-primary/5 bg-gradient-to-r from-white to-brand-gold-pale px-3 py-2">
        <div className="flex items-center gap-2">
          <Terminal size={14} className="text-brand-secondary" />
          <span className="text-xs font-bold text-text-primary uppercase tracking-wider">Public Tests</span>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant="primary"
            size="sm"
            disabled={running}
            onClick={() => onRun(code, language, testCases)}
          >
            {running ? <StopCircle size={14} className="mr-2" /> : <Play size={14} className="mr-2" />}
            {running ? "Running..." : "Run Tests"}
          </Button>
          {results && (
            <Button variant="outline" size="sm" onClick={handleCopyResult}>
              <Copy size={14} />
            </Button>
          )}
        </div>
      </div>

      {/* Test results */}
      <div className="flex-1 p-4 overflow-y-auto">
        {!results && (
          <div className="flex flex-col items-center justify-center h-full p-8 text-center">
            <div className="w-10 h-10 rounded-full bg-brand-bg flex items-center justify-center text-brand-muted mb-3">
              <Terminal size={18} />
            </div>
            <p className="text-sm text-brand-muted">Run your code to see test results</p>
          </div>
        )}
        {results && (
          <div className="space-y-2">
            <div className="flex items-center justify-between px-2 py-2 rounded-lg border border-brand-primary/5 bg-brand-bg/50 mb-2">
              <span className="text-xs font-bold text-text-muted">Results</span>
              <div className="text-xs font-mono text-brand-muted">
                {passedCount}/{totalCount} passed • {avgTime.toFixed(3)}s avg
              </div>
            </div>
            {results.map((r, i) => (
              <div
                key={i}
                className={`flex items-center gap-3 rounded-xl border p-3 ${r.passed ? "border-emerald-200 bg-emerald-50" : "border-brand-coral/20 bg-brand-coral-pale"}`}
              >
                {r.passed ? (
                  <CheckCircle2 size={16} className="text-emerald-600 shrink-0" />
                ) : (
                  <XCircle size={16} className="text-brand-coral shrink-0" />
                )}
                <div className="min-w-0 flex-1">
                  <div className="text-xs font-medium text-text-primary">Test {i + 1}</div>
                  <div className="text-[10px] font-mono text-brand-muted mb-1">Input: {r.input}</div>
                  <div className="text-[10px] font-mono text-brand-muted">Expected: {r.expected}</div>
                  {!r.passed && <div className="text-[10px] font-mono text-brand-coral mt-0.5">Actual: {r.actual}</div>}
                </div>
                <div className="text-[10px] font-mono text-brand-muted">{r.executionTime.toFixed(3)}s</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

// ─── Coding Workspace Container ────────────────────────────────────────

interface CodingWorkspaceProps {
  configuration: {
    starterCode: string;
    language: string;
    testCases: Array<{ input: string; expected: string }>;
    problemTitle: string;
    problemStatement: string;
    constraints: string[];
    examples: Array<{ input: string; output: string }>;
    functionName?: string;
    browserFunction?: unknown;
    difficulty?: string;
    canonicalSkillId?: string;
    questionId?: string;
    draftId?: string;
    maxAttempts?: number;
    hints?: Array<{ level: number; text: string }>;
    lockLanguage?: boolean;
    allowVerifiedSubmit?: boolean;
  };
  studentState?: {
    attempts: number;
    hintsUsed: number;
    timeSpentSeconds: number;
  };
  onSubmit: (result: { code: string; language: string; score: number; passed: boolean; results: any[] }) => void;
  onVerifiedSubmit?: (result: { code: string; language: string }) => Promise<{ score: number; passed: boolean; results: any[] }>;
  onHint: (level: number) => void;
  onComplete: (result: { score: number; passed: boolean; evidence: Record<string, any> }) => void;
}

export default function CodingWorkspace(props: CodingWorkspaceProps) {
  const userId=useAuthStore(state=>state.user?.id);
  const c=props.configuration;
  const identity=JSON.stringify([userId??null,c.questionId??c.draftId??c.problemTitle,c.language,functionStarter(c.language,c.browserFunction)??c.starterCode]);
  return <CodingWorkspaceSession key={identity} {...props} />;
}

function CodingWorkspaceSession({
  configuration,
  studentState,
  onSubmit,
  onVerifiedSubmit,
  onHint,
  onComplete,
}: CodingWorkspaceProps) {
  const { starterCode, language, testCases, problemTitle, problemStatement, constraints, examples, functionName } = configuration;
  const userId = useAuthStore((state) => state.user?.id);
  // Assessment sessions receive a session-scoped draft ID. Prefer it over the
  // reusable question ID so a draft from one assessment cannot leak into
  // ordinary practice or another assessment attempt.
  const draftIdentity = configuration.draftId ?? configuration.questionId;
  const contractStarter = functionStarter(language, configuration.browserFunction);
  const initialStarter = contractStarter ?? starterCode;
  const [code, setCode] = useState(()=>readDrafts(userId,draftIdentity)[language]??initialStarter);
  const [currentLanguage, setCurrentLanguage] = useState(language);
  const [drafts, setDrafts] = useState<Record<string, string>>(() => ({ ...readDrafts(userId, draftIdentity), [language]: readDrafts(userId, draftIdentity)[language] ?? initialStarter }));
  const [running, setRunning] = useState(false);
  const [runtimeStatus,setRuntimeStatus]=useState("");
  const [runtimeProgress,setRuntimeProgress]=useState<RuntimeProgress | null>(null);
  const [results, setResults] = useState<Array<{ passed: boolean; input: string; expected: string; actual: string; executionTime: number }>>([]);
  const [submissionResult, setSubmissionResult] = useState<{ score: number; passed: boolean; results: any[] } | null>(null);
  const [attemptCount, setAttemptCount] = useState(studentState?.attempts ?? 0);
  const [hintLevel, setHintLevel] = useState(studentState?.hintsUsed ?? 0);
  const timeStarted = useRef<number | null>(null);
  const [runError, setRunError] = useState("");
  const [localPractice, setLocalPractice] = useState(false);
  const [customInput, setCustomInput] = useState("");
  const [customOutput, setCustomOutput] = useState<{stdout: string; stderr: string; error?: string} | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const precompileAbortRef = useRef<AbortController | null>(null);
  const precompileTimerRef = useRef<number | undefined>(undefined);
  const executionVersionRef = useRef(0);
  const executionInputRef = useRef("");
  const submissionInFlightRef = useRef(false);

  const currentExecutionInput = useMemo(() => executionInputKey({
    source: code,
    language: currentLanguage,
    stdin: customInput,
    visibleCases: testCases,
  }), [code, currentLanguage, customInput, testCases]);

  const invalidateExecution = useCallback((nextInput?: string) => {
    if (nextInput !== undefined) executionInputRef.current = nextInput;
    executionVersionRef.current += 1;
    abortRef.current?.abort("execution-input-changed");
    abortRef.current = null;
    setRunning(false);
    setResults([]);
    setCustomOutput(null);
    setSubmissionResult(null);
    setRunError("");
    setRuntimeStatus("");
    setRuntimeProgress(null);
  }, []);

  // A result is a snapshot, never a live view of the editor. In particular,
  // this also catches in-place mutation of a visible-case array because the
  // key is derived from its values rather than its object identity.
  useEffect(() => {
    if (!executionInputRef.current) {
      executionInputRef.current = currentExecutionInput;
      return;
    }
    if (executionInputRef.current === currentExecutionInput) return;
    invalidateExecution(currentExecutionInput);
  }, [currentExecutionInput, invalidateExecution]);

  // Identity changes remount this session. Old async work cannot mutate a new
  // question or write an old draft into a different user's storage key.
  useEffect(()=>()=>{executionVersionRef.current+=1;abortRef.current?.abort();abortRef.current=null;},[]);
  useEffect(() => {
    precompileAbortRef.current?.abort();
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    precompileAbortRef.current = null;
    const nativeLanguage = currentLanguage === "c" || currentLanguage === "cpp";
    const javaLanguage = currentLanguage === "java" && import.meta.env.VITE_BROWSER_JAVA_SPLIT_WORKERS === "true" && import.meta.env.VITE_BROWSER_JAVA_PREWARM === "true";
    if (javaLanguage) {
      const controller = new AbortController();
      precompileAbortRef.current = controller;
      setRuntimeProgress(null);
      setRuntimeStatus("Preparing Java locally while you edit…");
      const timer = window.setTimeout(() => {
        precompileTimerRef.current = undefined;
        void prepareBrowserRuntime("java", controller.signal, progress => {
          if (precompileAbortRef.current !== controller || controller.signal.aborted) return;
          if (progress.total > 0) setRuntimeProgress(progress);
        })
          .then(() => {
            if (precompileAbortRef.current === controller && !controller.signal.aborted) {
              setRuntimeProgress(null);
              setRuntimeStatus("Java runtime ready.");
            }
          })
          .catch(() => {
            if (precompileAbortRef.current === controller && !controller.signal.aborted) {
              setRuntimeProgress(null);
              setRuntimeStatus("Java preparation failed. Run to retry.");
            }
          })
          .finally(() => { if (precompileAbortRef.current === controller) precompileAbortRef.current = null; });
      }, 1200);
      precompileTimerRef.current = timer;
      return () => { window.clearTimeout(timer); if (precompileTimerRef.current === timer) precompileTimerRef.current = undefined; controller.abort(); };
    }
    if (!nativeLanguage || !browserCompilerEnabled(currentLanguage)) return;
    let source = code;
    if (!isStandaloneProgram(currentLanguage, source)) {
      const contract = parseFunctionContract(configuration.browserFunction);
      if (!contract || (functionName && contract.name !== functionName) ||
          !supportsFunctionContract(currentLanguage, contract) || !testCases.length) return;
      try {
        // The harness keeps the wrapper source stable and puts each sample's
        // values on stdin, so compiling the first visible case prewarms every
        // later case without sharing student execution state.
        source = buildFunctionProgram(currentLanguage, code, contract, testCases[0].input).code;
      } catch { return; }
    }
    if (!isStandaloneProgram(currentLanguage, source)) return;
    const controller = new AbortController();
    precompileAbortRef.current = controller;
    const label = currentLanguage === "cpp" ? "C++" : "C";
    setRuntimeProgress(null);
    setRuntimeStatus(`Preparing this ${label} draft locally while you edit…`);
    const timer = window.setTimeout(() => {
      precompileTimerRef.current = undefined;
      void precompileBrowserCode(currentLanguage, source, controller.signal, (progress) => {
        if (precompileAbortRef.current !== controller || controller.signal.aborted) return;
        if (progress.loaded === progress.total) {
          setRuntimeProgress(null);
          setRuntimeStatus(`Compiling ${label} draft…`);
        } else setRuntimeProgress(progress);
      })
        .then(() => {
          if (precompileAbortRef.current === controller && !controller.signal.aborted) {
            setRuntimeProgress(null);
            setRuntimeStatus("Draft ready.");
          }
        })
        .catch(() => {
          if (precompileAbortRef.current === controller && !controller.signal.aborted) {
            setRuntimeProgress(null);
            setRuntimeStatus("Preparation failed. Run to retry.");
          }
        })
        .finally(() => { if (precompileAbortRef.current === controller) precompileAbortRef.current = null; });
    }, 1200);
    precompileTimerRef.current = timer;
    return () => { window.clearTimeout(timer); if (precompileTimerRef.current === timer) precompileTimerRef.current = undefined; controller.abort(); };
  }, [code, configuration.browserFunction, currentLanguage, functionName, testCases]);
  const externalAttempts=studentState?.attempts,externalHints=studentState?.hintsUsed;
  useEffect(()=>{
    if(externalAttempts!==undefined)setAttemptCount(n=>Math.max(n,externalAttempts));
    if(externalHints!==undefined)setHintLevel(n=>Math.max(n,externalHints));
  },[externalAttempts,externalHints]);
  const draftRef=useRef(drafts);
  const saveDraft=useCallback((next:Record<string,string>)=>{
    draftRef.current=next;setDrafts(next);
    const key=draftKey(userId,draftIdentity);
    if(key){try{window.localStorage.setItem(key,JSON.stringify(next));}catch{}}
  },[userId,draftIdentity]);
  const editCode=(next:string)=>{
    if (next !== code) {
      precompileAbortRef.current?.abort("draft-edited");
      invalidateExecution(executionInputKey({source: next, language: currentLanguage, stdin: customInput, visibleCases: testCases}));
    }
    setCode(next);saveDraft({...draftRef.current,[currentLanguage]:next});
  };

  const editCustomInput = (next: string) => {
    if (next !== customInput) {
      invalidateExecution(executionInputKey({source: code, language: currentLanguage, stdin: next, visibleCases: testCases}));
    }
    setCustomInput(next);
  };

  const handleRun = useCallback(async () => {
    if (submissionInFlightRef.current || abortRef.current) return;
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    precompileAbortRef.current = null;
    if (!timeStarted.current) timeStarted.current = Date.now();
    setRunning(true);
    const version = ++executionVersionRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      setRunError("");
      setResults([]);
      const contract = parseFunctionContract(configuration.browserFunction);
      const local = browserCompilerEnabled(currentLanguage);
      const functionMode = Boolean(functionName || configuration.browserFunction != null);
      if(local&&functionMode&&(!contract||(functionName&&contract.name!==functionName)||!supportsFunctionContract(currentLanguage,contract)))throw new Error("This signature is not supported by browser practice. Verified submission remains available.");
      setLocalPractice(local);
      setRuntimeStatus(local?"Preparing browser compiler…":"Running practice tests…");
      const data: any = local
        ? await runBrowserTests(currentLanguage, code, testCases, controller.signal, functionMode ? contract! : undefined,(phase,index,total)=>{if(isCurrentExecution(version,executionVersionRef.current))setRuntimeStatus(`Test ${index}/${total}: ${phase}`);})
        : await api.executeCompilerTestCases({
        code,
        language: currentLanguage,
        test_cases: testCases.map((tc) => ({ input: tc.input, expected: tc.expected })),
        timeout: 10,
      });
      if (!isCurrentExecution(version, executionVersionRef.current)) return;
      setResults((data.results || []).map((r: any) => ({...r, executionTime:Number(r.executionTime ?? r.execution_time ?? 0)})));
    } catch (err: any) {
      if (isCurrentExecution(version, executionVersionRef.current)) {
        setRunError(err?.message || "Practice execution failed");
      }
    } finally {
      if(abortRef.current===controller)abortRef.current=null;
      if (isCurrentExecution(version, executionVersionRef.current)) {setRunning(false);setRuntimeStatus("");}
    }
  }, [code, currentLanguage, testCases, functionName, configuration.browserFunction]);

  const handleCustomRun = useCallback(async () => {
    if (submissionInFlightRef.current || abortRef.current) return;
    clearTimeout(precompileTimerRef.current);
    precompileTimerRef.current = undefined;
    precompileAbortRef.current = null;
    setRunning(true);
    const version = ++executionVersionRef.current;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    try {
      setCustomOutput(null);setRunError("");setRuntimeStatus("Preparing execution…");
      const local = browserCompilerEnabled(currentLanguage);
      setLocalPractice(local);
      let program = {code, stdin: customInput};
      if (functionName || configuration.browserFunction != null) {
        const contract = parseFunctionContract(configuration.browserFunction);
        if (!local || !supportsBrowserLanguage(currentLanguage) || !contract || (functionName && contract.name !== functionName) || !supportsFunctionContract(currentLanguage, contract)) {
          throw new Error("Custom function input requires a supported browser function contract. Use visible tests or verified submission instead.");
        }
        program = buildFunctionProgram(currentLanguage, code, contract, customInput);
      }
      const result = local
        ? await runBrowserCode(currentLanguage, program.code, program.stdin, controller.signal,undefined,phase=>{if(isCurrentExecution(version,executionVersionRef.current))setRuntimeStatus(phase);})
        : await api.compiler.executeCode({ code, language: currentLanguage, stdin: customInput, timeout: 10 });
      if (!isCurrentExecution(version, executionVersionRef.current)) return;
      const output = result as any;
      setCustomOutput({ stdout: output.stdout || "", stderr: output.stderr || "", error: output.compile_error });
    } catch (err: any) {
      if (isCurrentExecution(version, executionVersionRef.current)) {
        setCustomOutput({ stdout: "", stderr: "", error: err?.message || "Custom run failed" });
      }
    } finally {
      if(abortRef.current===controller)abortRef.current=null;
      if (isCurrentExecution(version, executionVersionRef.current)) {setRunning(false);setRuntimeStatus("");}
    }
  }, [code, currentLanguage, customInput, functionName, configuration.browserFunction]);

  const handleCancel = useCallback(() => {
    if(!abortRef.current)return;
    executionVersionRef.current+=1;
    abortRef.current.abort();abortRef.current=null;
    setRunning(false);setRuntimeStatus("");setRunError("Practice run cancelled.");
  }, []);

  const handleLanguageChange = useCallback((nextLanguage: string) => {
    if(submissionInFlightRef.current||nextLanguage===currentLanguage)return;
    abortRef.current?.abort();abortRef.current=null;
    saveDraft({...draftRef.current,[currentLanguage]:code});
    const nextCode = drafts[nextLanguage] ?? (nextLanguage === language ? initialStarter : functionStarter(nextLanguage, configuration.browserFunction) ?? LANGUAGE_STARTERS[nextLanguage] ?? "");
    invalidateExecution(executionInputKey({source: nextCode, language: nextLanguage, stdin: customInput, visibleCases: testCases}));
    setCurrentLanguage(nextLanguage);
    setCode(nextCode);
  }, [code, currentLanguage, drafts, language, initialStarter, configuration.browserFunction, customInput, testCases, invalidateExecution, saveDraft]);

  const handleSubmit = useCallback(async () => {
    if (configuration.allowVerifiedSubmit === false || abortRef.current) return;
    if (submissionInFlightRef.current || submissionResult?.passed || (configuration.maxAttempts !== undefined && attemptCount >= configuration.maxAttempts)) return;
    submissionInFlightRef.current = true;
    setRunning(true);
    const version = ++executionVersionRef.current;
    try {
      const data = onVerifiedSubmit
        ? await onVerifiedSubmit({ code, language: currentLanguage })
        : configuration.questionId
          ? await api.questions.submitCode(configuration.questionId, { code, language: currentLanguage })
          : (() => { throw new Error("This practice item has no canonical question ID or verified submit handler."); })();
      if (!isCurrentExecution(version, executionVersionRef.current)) return;
      const result = normalizeVerifiedSubmission(data);
      setAttemptCount((count) => count + 1);
      setSubmissionResult(result);
      onSubmit?.({ code, language: currentLanguage, score: result.score, passed: result.passed, results: result.results });
      onComplete?.({
        score: result.score,
        passed: result.passed,
        evidence: {
          code,
          language: currentLanguage,
          testResults: result.results,
          timeSpent: timeStarted.current ? Math.floor((Date.now() - timeStarted.current) / 1000) : 0,
          attempts: attemptCount + 1,
          hintsUsed: hintLevel,
        },
      });
    } catch (err: any) {
      if (isCurrentExecution(version, executionVersionRef.current)) {
        setRunError(err?.detail || err?.message || "Verified submission failed. Your draft is saved; try again.");
      }
    } finally {
      submissionInFlightRef.current = false;
      if (isCurrentExecution(version, executionVersionRef.current)) setRunning(false);
    }
  }, [code, currentLanguage, configuration.allowVerifiedSubmit, configuration.questionId, configuration.maxAttempts, attemptCount, hintLevel, submissionResult?.passed, studentState, onSubmit, onComplete, onVerifiedSubmit]);

  const handleHint = useCallback((level: number) => {
    setHintLevel((current) => Math.max(current, level));
    onHint?.(level);
  }, [onHint]);

  const timeSpent = timeStarted.current ? Math.floor((Date.now() - timeStarted.current) / 1000) : 0;

  return (
    <div className="flex flex-col h-full gap-3 rounded-2xl border border-brand-primary/10 bg-white shadow-soft-lg overflow-hidden">
      {runtimeStatus && <div role="status" aria-live="polite" className="px-4 text-xs text-text-muted">
        <p>{runtimeStatus}</p>
        {runtimeProgress && runtimeProgress.total > 0 && <div className="mt-1 flex items-center gap-2" aria-label={`${Math.round((runtimeProgress.loaded / runtimeProgress.total) * 100)}% runtime prepared`}>
          <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-brand-primary/10"><div className="h-full rounded-full bg-brand-secondary transition-[width]" style={{ width: `${Math.min(100, Math.round((runtimeProgress.loaded / runtimeProgress.total) * 100))}%` }} /></div>
          <span className="shrink-0 font-mono text-[10px]">Compiler modules {Math.floor((runtimeProgress.loaded / runtimeProgress.total) * 100)}%</span>
        </div>}
      </div>}
      {runError && <p role="alert" className="text-xs text-brand-coral px-4">{runError}</p>}
      {localPractice && <p className="text-xs text-text-muted px-4">Local practice only — Submit for verified grading.</p>}
      {/* Problem header */}
      <div className="p-4 border-b border-brand-primary/10 bg-gradient-to-r from-white to-brand-gold-pale">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 text-[10px] font-mono uppercase tracking-[0.24em] text-brand-muted mb-1">
              <span className="text-xs font-bold text-brand-primary uppercase">{configuration.difficulty || "intermediate"}</span>
              <span className="text-xs font-bold text-brand-secondary uppercase">{currentLanguage.toUpperCase()}</span>
            </div>
            <h2 className="text-lg font-bold text-text-primary mb-2">{problemTitle}</h2>
            <div className="prose-sm text-text-muted whitespace-pre-line">{problemStatement}</div>
          </div>
          <div className="w-1/4">
            <div className="space-y-3">
              <div className="rounded-xl border border-brand-primary/10 bg-brand-bg p-3">
                <div className="text-[10px] font-mono text-brand-muted uppercase mb-1">Constraints</div>
                <ul className="text-xs text-text-muted space-y-1">
                  {constraints.map((c, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <span className="text-[10px] text-brand-muted">•</span>
                      {c}
                    </li>
                  ))}
                </ul>
              </div>
              {examples.length > 0 && (
                <div className="rounded-xl border border-brand-primary/10 bg-brand-bg p-3">
                  <div className="text-[10px] font-mono text-brand-muted uppercase mb-1">Examples</div>
                  {examples.map((ex, i) => (
                    <div key={i} className="mt-2 p-2 rounded-lg border border-brand-primary/5 bg-white">
                      <div className="text-[10px] font-mono text-brand-muted mb-1">Input: {ex.input}</div>
                      <div className="text-[10px] font-mono text-brand-green">Output: {ex.output}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Main workspace: Editor + Test Runner side by side */}
      <div className="flex-1 grid grid-cols-1 md:grid-cols-2 gap-3 p-4">
        <div className="flex flex-col h-full">
          <CodeEditor
            code={code}
            language={currentLanguage}
            onCodeChange={editCode}
            readOnly={submissionInFlightRef.current}
            onLanguageChange={configuration.lockLanguage || submissionInFlightRef.current ? undefined : handleLanguageChange}
            fontSize={14}
            wrapLines
            showLineNumbers
          />
        </div>
        <PublicTestRunner
          code={code}
          language={currentLanguage}
          testCases={testCases}
          onRun={handleRun}
          running={running}
          results={results}
        />
      </div>

      <div className="mx-4 mb-1 rounded-xl border border-brand-primary/10 bg-brand-bg/40 p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label htmlFor="custom-stdin" className="text-xs font-bold uppercase tracking-wider text-text-muted">{functionName || configuration.browserFunction != null ? "Custom JSON arguments" : "Custom stdin"}</label>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={handleCustomRun} disabled={running}>Run input</Button>
            {running && abortRef.current && <Button variant="outline" size="sm" onClick={handleCancel}><StopCircle size={14} className="mr-1" />Cancel</Button>}
          </div>
        </div>
        <textarea id="custom-stdin" value={customInput} onChange={(e) => editCustomInput(e.target.value)} placeholder={functionName || configuration.browserFunction != null ? "Enter a JSON argument array, e.g. [[1,2,3]]" : "Enter stdin for your complete program"} className="mt-2 min-h-16 w-full rounded-lg border border-brand-primary/10 bg-white p-2 font-mono text-xs text-text-primary" />
        {customOutput && <pre className="mt-2 max-h-32 overflow-auto rounded-lg bg-white p-2 font-mono text-xs text-text-primary">{customOutput.error ? `Error: ${customOutput.error}\n` : ""}{customOutput.stdout}{customOutput.stderr ? `\n${customOutput.stderr}` : ""}</pre>}
      </div>

      {/* Action bar */}
      <div className="border-t border-brand-primary/10 bg-white px-4 py-3">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-4 text-xs text-brand-muted">
            <span>Attempts: {attemptCount}{configuration.maxAttempts !== undefined ? `/${configuration.maxAttempts}` : ""}</span>
            <span>Hints: {hintLevel}</span>
            <span>Time: {timeSpent}s</span>
          </div>
          <div className="flex items-center gap-3">
            <Button variant="outline" size="sm" onClick={() => editCode(currentLanguage===language?initialStarter:functionStarter(currentLanguage,configuration.browserFunction)??LANGUAGE_STARTERS[currentLanguage]??"")} disabled={running}>
              <RotateCcw size={14} />
              Reset
            </Button>
            {running && abortRef.current && <Button variant="outline" size="sm" onClick={handleCancel}><StopCircle size={14} className="mr-2" />Cancel</Button>}
            <Button variant="outline" size="sm" disabled={running || hintLevel >= (configuration.hints?.length ?? 0)} onClick={() => handleHint(hintLevel + 1)}>
              Hint
            </Button>
            <Button variant="primary" size="sm" disabled={configuration.allowVerifiedSubmit === false || running || submissionResult?.passed || (configuration.maxAttempts !== undefined && attemptCount >= configuration.maxAttempts)} onClick={handleSubmit}>
              {submissionResult?.passed ? <CheckCircle2 size={14} className="mr-2" /> : <ArrowRight size={14} className="mr-2" />}
              {submissionResult?.passed ? "Solved!" : configuration.allowVerifiedSubmit === false ? "Practice Only" : "Submit Solution"}
            </Button>
          </div>
        </div>
      </div>

      {/* Submission result */}
      {submissionResult && (
        <div className={`p-4 rounded-xl border ${submissionResult.passed ? "border-emerald-200 bg-emerald-50" : "border-brand-coral/20 bg-brand-coral-pale"}`}>
          <div className="flex items-center gap-2 mb-2">
            {submissionResult.passed ? (
              <CheckCircle2 size={16} className="text-emerald-600" />
            ) : (
              <XCircle size={16} className="text-brand-coral" />
            )}
            <span className={`text-sm font-semibold ${submissionResult.passed ? "text-emerald-700" : "text-brand-coral"}`}>
              {submissionResult.passed ? "Solution Accepted" : "Solution Needs Improvement"}
            </span>
            <span className="text-[10px] font-mono text-brand-muted ml-auto">Score: {submissionResult.score}%</span>
          </div>
        </div>
      )}

      {configuration.hints && hintLevel > 0 && (
        <div className="mx-4 mb-3 rounded-xl border border-brand-primary/10 bg-brand-bg p-3 text-sm text-text-muted">
          {configuration.hints.slice(0, hintLevel).map((hint) => <p key={hint.level}>Hint {hint.level}: {hint.text}</p>)}
        </div>
      )}

      {/* Captain Byte Panel */}
      <CaptainBytePanel
        activityContext={{
          activity_type: "practice",
          skill_id: configuration.canonicalSkillId || "coding",
          language: currentLanguage,
          code,
          output: results?.[0]?.actual,
          error_message: results?.some((r) => !r.passed) ? "Test failures detected" : undefined,
          test_results: results,
          question_id: configuration.questionId,
          metadata: {
            problem_title: problemTitle,
            difficulty: configuration.difficulty,
            verdict: submissionResult?.passed ? "Accepted" : submissionResult ? "Needs Improvement" : "Draft",
          },
        }}
        compact={false}
        className="w-full"
      />
    </div>
  );
}
