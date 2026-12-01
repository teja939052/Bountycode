import { useState, useCallback, useMemo, useRef, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import { QuestionRenderer } from "@/components/QuestionRenderer";
import api from "@/services/api";
import type { QuestionDetail, SubmitResult, LanguageInfo } from "@/services/api/types";
import { ChevronDown, Clock, Code2, Play, RotateCcw, CheckCircle, XCircle, Terminal, Save, Plus } from "lucide-react";

const LANGUAGE_OPTIONS: LanguageInfo[] = [
  { language: "python", version: "3.11", aliases: ["py", "python3"] },
  { language: "cpp", version: "17", aliases: ["cpp", "c++"] },
  { language: "java", version: "17", aliases: ["java"] },
  { language: "c", version: "11", aliases: ["c"] },
];

const TIMER_PRESETS = [
  { label: "15 min", seconds: 900 },
  { label: "30 min", seconds: 1800 },
  { label: "45 min", seconds: 2700 },
  { label: "60 min", seconds: 3600 },
];

const reduced = typeof window !== "undefined" ? window.matchMedia("(prefers-reduced-motion: reduce)").matches : false;

export default function CodingWorkspace({
  questionId,
  onSolved,
}: {
  questionId: string;
  onSolved?: () => void;
}) {
  const [question, setQuestion] = useState<QuestionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState("python");
  const [customInput, setCustomInput] = useState("");
  const [output, setOutput] = useState("");
  const [executionError, setExecutionError] = useState("");
  const [isExecuting, setIsExecuting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitResult, setSubmitResult] = useState<SubmitResult | null>(null);
  const [showTimerMenu, setShowTimerMenu] = useState(false);
  const [timerActive, setTimerActive] = useState(false);
  const [timerSeconds, setTimerSeconds] = useState(1800);
  const [timerPaused, setTimerPaused] = useState(false);
  const timerRef = useRef<number | null>(null);
  const [showCustomTests, setShowCustomTests] = useState(false);
  const [customTests, setCustomTests] = useState<{ input: string; expected: string }[]>([]);
  const [customTestInput, setCustomTestInput] = useState("");
  const [customTestExpected, setCustomTestExpected] = useState("");

  useEffect(() => {
    loadQuestion();
  }, [questionId]);

  useEffect(() => {
    return () => {
      if (timerRef.current) window.clearInterval(timerRef.current);
    };
  }, []);

  const loadQuestion = async () => {
    setLoading(true);
    try {
      const data = await api.questions.getFull(questionId);
      setQuestion(data);
      setCode(data.starter_code || "");
      setLanguage(data.language || "python");
    } catch {
      setQuestion(null);
    } finally {
      setLoading(false);
    }
  };

  const startTimer = useCallback((seconds: number) => {
    setTimerSeconds(seconds);
    setTimerActive(true);
    setTimerPaused(false);
    setShowTimerMenu(false);
    if (timerRef.current) window.clearInterval(timerRef.current);
    timerRef.current = window.setInterval(() => {
      setTimerSeconds((prev) => {
        if (prev <= 1) {
          if (timerRef.current) window.clearInterval(timerRef.current);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  }, []);

  const togglePause = useCallback(() => {
    if (timerPaused) {
      setTimerPaused(false);
      if (timerRef.current) window.clearInterval(timerRef.current);
      timerRef.current = window.setInterval(() => {
        setTimerSeconds((prev) => {
          if (prev <= 1) {
            if (timerRef.current) window.clearInterval(timerRef.current);
            return 0;
          }
          return prev - 1;
        });
      }, 1000);
      return;
    }
    setTimerPaused(true);
    if (timerRef.current) window.clearInterval(timerRef.current);
  }, [timerPaused]);

  const resetTimer = useCallback(() => {
    if (timerRef.current) window.clearInterval(timerRef.current);
    setTimerActive(false);
    setTimerSeconds(1800);
    setTimerPaused(false);
  }, []);

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, "0")}`;
  };

  const runCode = async () => {
    setIsExecuting(true);
    setExecutionError("");
    setOutput("");
    try {
      const result = await api.questions.submitCode(questionId, {
        code,
        language,
        custom_input: customInput,
        custom_tests: customTests,
      });
      setOutput(result.output || "");
      if (result.error) setExecutionError(result.error);
    } catch (err: any) {
      setExecutionError(err.message || "Execution failed");
    } finally {
      setIsExecuting(false);
    }
  };

  const submitSolution = async () => {
    setSubmitting(true);
    try {
      const result = await api.questions.submitCode(questionId, {
        code,
        language,
        submit: true,
        custom_tests: customTests,
      });
      setSubmitResult(result);
      if (result.passed && onSolved) {
        onSolved();
      }
    } catch (err: any) {
      setExecutionError(err.message || "Submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  const addCustomTest = () => {
    if (!customTestInput || !customTestExpected) return;
    setCustomTests([...customTests, { input: customTestInput, expected: customTestExpected }]);
    setCustomTestInput("");
    setCustomTestExpected("");
  };

  const removeCustomTest = (index: number) => {
    setCustomTests(customTests.filter((_, i) => i !== index));
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>
    );
  }

  if (!question) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4">
        <Card tone="error" interactive className="text-center py-12">
          <div className="text-text-muted mb-4">Question not found</div>
          <Button variant="outline" asChild>
            <a href="/question-bank">Back to Question Bank</a>
          </Button>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-[calc(100vh-64px)] bg-[#f4efed]">
      <div className="mx-auto flex min-h-[calc(100vh-64px)] max-w-[1600px] flex-col px-3 py-3 md:px-4 md:py-4">
        {/* Header */}
        <div className="sticky top-0 z-20 mb-3 rounded-2xl border border-primary/10 bg-white px-3 py-2 shadow-soft backdrop-blur md:px-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex min-w-0 items-center gap-3">
              <Button variant="outline" asChild>
                <a href="/question-bank">Back</a>
              </Button>
              <div className="min-w-0">
                <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-text-muted">
                  Coding Practice
                </div>
                <h1 className="truncate text-sm font-semibold text-text-primary md:text-base">
                  {question.question_title || question.question || "Problem"}
                </h1>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              {!timerActive ? (
                <div className="relative">
                  <button
                    onClick={() => setShowTimerMenu((prev) => !prev)}
                    className="inline-flex items-center gap-2 rounded-full border border-primary/10 bg-white px-3 py-2 text-xs font-semibold text-text-muted transition-colors hover:text-text-primary"
                  >
                    <Clock size={14} />
                    Start timer
                    <ChevronDown size={12} />
                  </button>
                  <AnimatePresence>
                    {showTimerMenu && (
                      <>
                        <div className="fixed inset-0 z-30" onClick={() => setShowTimerMenu(false)} />
                        <motion.div
                          initial={{ opacity: 0, y: -4 }}
                          animate={{ opacity: 1, y: 0 }}
                          exit={{ opacity: 0, y: -4 }}
                          className="absolute right-0 top-full z-40 mt-2 min-w-[160px] rounded-2xl border border-primary/10 bg-white p-1 shadow-soft-lg"
                        >
                          {TIMER_PRESETS.map((preset) => (
                            <button
                              key={preset.seconds}
                              onClick={() => startTimer(preset.seconds)}
                              className="block w-full rounded-xl px-3 py-2 text-left text-xs font-medium text-text-muted transition-colors hover:bg-primary/5 hover:text-text-primary"
                            >
                              {preset.label}
                            </button>
                          ))}
                        </motion.div>
                      </>
                    )}
                  </AnimatePresence>
                </div>
              ) : (
                <div className="flex items-center gap-2 rounded-full border border-primary/10 bg-white px-3 py-1.5 text-xs font-semibold">
                  <Clock size={14} className="text-primary" />
                  <span className="tabular-nums text-primary">{formatTime(timerSeconds)}</span>
                  <button
                    onClick={togglePause}
                    className="rounded-full bg-white p-1 text-primary transition-colors hover:text-primary-dark"
                  >
                    {timerPaused ? <Play size={12} /> : <Stop size={12} />}
                  </button>
                  <button onClick={resetTimer} className="rounded-full bg-white p-1 text-primary transition-colors hover:text-primary-dark">
                    <RotateCcw size={12} />
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="grid min-h-0 flex-1 gap-3 lg:grid-cols-[1.02fr_0.98fr]">
          {/* Problem Statement */}
          <motion.div
            className="min-h-0 overflow-hidden rounded-3xl border border-primary/10 bg-white shadow-soft-lg"
            initial={reduced ? {} : { opacity: 0, x: -12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25 }}
          >
            <Card interactive className="border border-primary/10">
              <div className="p-4">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-text-muted">
                      Problem Statement
                    </div>
                    <h2 className="text-lg font-black text-text-primary">{question.question_title || question.question}</h2>
                  </div>
                  <div className="flex items-center gap-1">
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                        question.difficulty === "easy"
                          ? "bg-subject-verbal/10 text-subject-verbal border border-subject-verbal/20"
                          : question.difficulty === "medium"
                          ? "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20"
                          : "bg-subject-boss/10 text-subject-boss border border-subject-boss/20"
                      }`}
                    >
                      {question.difficulty}
                    </span>
                    <span className="px-2 py-0.5 rounded-full border border-border/50 text-[10px] font-mono text-text-muted">
                      {question.type}
                    </span>
                  </div>
                </div>
                <div className="prose prose-sm max-w-none text-text-secondary mb-4">
                  {question.question || question.description || ""}
                </div>
                {question.examples?.length && (
                  <div className="space-y-2">
                    <h3 className="text-xs font-bold text-text-primary mb-2">Examples</h3>
                    {question.examples.map((ex, i) => (
                      <div key={i} className="rounded-lg border border-border/50 bg-white p-3 font-mono text-xs">
                        <div className="text-text-muted mb-1">Input:</div>
                        <div className="font-mono text-sm text-text-primary mb-1">{ex.input}</div>
                        <div className="text-text-muted mb-1">Output:</div>
                        <div className="font-mono text-sm text-text-primary">{ex.output}</div>
                      </div>
                    ))}
                  </div>
                )}
                {question.constraints?.length && (
                  <div className="mt-4">
                    <h3 className="text-xs font-bold text-text-primary mb-2">Constraints</h3>
                    <ul className="list-disc list-inside text-sm text-text-secondary space-y-1">
                      {question.constraints.map((c, i) => (
                        <li key={i}>{c}</li>
                      ))}
                    </ul>
                  </div>
                )}
                </div>
              </Card>
            </motion.div>

          {/* Code Editor */}
          <motion.div
            className="min-h-0 overflow-hidden"
            initial={reduced ? {} : { opacity: 0, x: 12 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ duration: 0.25 }}
          >
            <Card interactive className="border border-primary/10">
              <div className="p-4">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-[0.24em] text-text-muted">
                      Code Editor
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={language}
                      onChange={(e) => setLanguage(e.target.value)}
                      className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
                    >
                      {LANGUAGE_OPTIONS.map((lang) => (
                        <option key={lang.language} value={lang.language}>
                          {lang.language} {lang.version}
                        </option>
                      ))}
                    </select>
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={runCode}
                      disabled={isExecuting}
                      className="text-xs font-bold shadow-primary"
                    >
                      {isExecuting ? <Terminal size={14} className="animate-spin" /> : <Play size={14} />}
                      Run Code
                    </Button>
                    <Button
                      variant={submitResult?.passed ? "success" : "default"}
                      size="sm"
                      onClick={submitSolution}
                      disabled={submitting}
                      className="text-xs font-bold shadow-primary"
                    >
                      {submitting ? <Terminal size={14} className="animate-spin" /> : <Save size={14} />}
                      Submit
                    </Button>
                  </div>
                </div>
                <textarea
                  value={code}
                  onChange={(e) => setCode(e.target.value)}
                  className="w-full min-h-[400px] px-3 py-2 rounded-xl border border-border bg-white font-mono text-sm text-text focus:border-primary focus:ring-1 focus:ring-primary"
                  placeholder="Write your solution..."
                />
                {customInput && (
                  <div className="mt-3 p-3 rounded-lg border border-primary/10 bg-primary/5">
                    <div className="flex items-center gap-2 mb-1">
                      <Terminal size={12} className="text-primary" />
                      <span className="text-[10px] font-bold text-primary">Custom Input</span>
                    </div>
                    <div className="font-mono text-xs text-text-primary">{customInput}</div>
                  </div>
                )}
                {output && (
                  <div className="mt-3 p-3 rounded-lg border border-success/10 bg-success/5">
                    <div className="flex items-center gap-2 mb-1">
                      <Terminal size={12} className="text-success" />
                      <span className="text-[10px] font-bold text-success">Output</span>
                    </div>
                    <div className="font-mono text-xs text-text-primary whitespace-pre-wrap">{output}</div>
                  </div>
                )}
                {executionError && (
                  <div className="mt-3 p-3 rounded-lg border border-error/10 bg-error/5">
                    <div className="flex items-center gap-2 mb-1">
                      <XCircle size={12} className="text-error" />
                      <span className="text-[10px] font-bold text-error">Error</span>
                    </div>
                    <div className="font-mono text-xs text-text-primary whitespace-pre-wrap">{executionError}</div>
                  </div>
                )}
              </div>
            </Card>
          </motion.div>

          {/* Submit Result */}
          {submitResult && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="min-h-0 overflow-hidden"
            >
              <Card interactive className="border border-success/20 bg-success/5">
                <div className="p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
                      Submission Result
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-xs font-bold ${
                        submitResult.passed
                          ? "bg-subject-verbal/10 text-subject-verbal border border-subject-verbal/20"
                          : "bg-subject-boss/10 text-subject-boss border border-subject-boss/20"
                      }`}
                    >
                      {submitResult.passed ? "All Tests Passed" : "Failed"}
                    </span>
                  </div>
                  <div className="flex gap-2 mb-3">
                    <Button variant="outline" size="sm" onClick={() => setSubmitResult(null)}>
                      <RotateCcw size={14} />
                      Resubmit
                    </Button>
                    {onSolved && (
                      <Button variant="primary" size="sm" onClick={onSolved}>
                        Next Problem
                      </Button>
                    )}
                  </div>
                  {submitResult.test_results && submitResult.test_results.length > 0 && (
                    <div className="space-y-1">
                      {submitResult.test_results.map((test, i) => (
                        <div key={i} className="flex items-center justify-between px-2 py-1 text-xs">
                          <span className="text-text-muted">{test.name}</span>
                          <span
                            className={`font-bold ${test.passed ? "text-subject-verbal" : "text-subject-boss"}`}
                          >
                            {test.passed ? "✓ Passed" : "✗ Failed"}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                  {submitResult.feedback && (
                    <div className="mt-3 p-3 rounded-lg border border-primary/10 bg-primary/5">
                      <div className="text-[10px] font-bold text-primary mb-1">Feedback</div>
                      <div className="text-xs text-text-primary">{submitResult.feedback}</div>
                    </div>
                  )}
                </div>
              </Card>
            </motion.div>
          )}
        </div>

        {/* Custom Tests */}
        <AnimatePresence>
          {showCustomTests && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="mt-3 overflow-hidden"
            >
              <Card interactive className="border border-primary/10">
                <div className="p-4">
                  <div className="flex items-center justify-between mb-3">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
                      Custom Test Cases
                    </div>
                    <Button variant="ghost" size="sm" onClick={() => setShowCustomTests(false)}>
                      Hide
                    </Button>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1 block">
                        Input
                      </label>
                      <textarea
                        value={customTestInput}
                        onChange={(e) => setCustomTestInput(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                        placeholder="Enter test input..."
                      />
                    </div>
                    <div>
                      <label className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1 block">
                        Expected Output
                      </label>
                      <textarea
                        value={customTestExpected}
                        onChange={(e) => setCustomTestExpected(e.target.value)}
                        className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
                        placeholder="Enter expected output..."
                      />
                    </div>
                  </div>
                  <div className="mt-3 flex gap-2">
                    <Button variant="outline" size="sm" onClick={addCustomTest}>
                      <Plus size={14} />
                      Add Test
                    </Button>
                    {customTests.length > 0 && (
                      <Button variant="ghost" size="sm" onClick={() => setCustomTests([])}>
                        Clear All
                      </Button>
                    )}
                  </div>
                  {customTests.length > 0 && (
                    <div className="mt-3 space-y-1">
                      {customTests.map((test, i) => (
                        <div key={i} className="flex items-center justify-between px-2 py-1 rounded-lg border border-border/50 text-xs">
                          <span className="font-mono text-text-primary">{test.input}</span>
                          <span className="arrow-right font-mono text-text-muted">→</span>
                          <span className="font-mono text-text-primary">{test.expected}</span>
                          <button
                            type="button"
                            onClick={() => removeCustomTest(i)}
                            className="text-text-muted hover:text-primary"
                          >
                            <XCircle size={12} />
                          </button>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </Card>
            </motion.div>
          )}
        </AnimatePresence>
        <button
          onClick={() => setShowCustomTests(!showCustomTests)}
          className="mt-3 text-xs font-medium text-primary hover:text-primary-dark"
        >
          {showCustomTests ? "Hide Custom Tests" : "Add Custom Test Cases"}
        </button>
      </div>
    </div>
  );
}

const TYPE_COLORS: Record<string, string> = {
  coding: "bg-subject-coding/10 text-subject-coding border border-subject-coding/20",
  aptitude: "bg-subject-aptitude/10 text-subject-aptitude border border-subject-aptitude/20",
  behavioral: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
  system_design: "bg-subject-interview/10 text-subject-interview border border-subject-interview/20",
  hr: "bg-subject-reasoning/10 text-subject-reasoning border border-subject-reasoning/20",
};