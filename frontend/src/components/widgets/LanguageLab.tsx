import { useCallback, useState } from "react";
import { Button } from "@/components/design-system/Button";
import { Card } from "@/components/design-system/Card";

/**
 * LanguageLab - Configurable language laboratory.
 *
 * Modes: grammar_correction, sentence_construction, reading_comprehension,
 * vocabulary_in_context.
 *
 * Students build structured responses (fill blanks, reorder sentence parts,
 * select corrections, write short answers). Subjective answers are evaluated
 * against a rubric provided via parameters — the widget does NOT perform
 * deterministic grading of subjective content. It captures the response and
 * reports it via onAction for server-authoritative evaluation.
 *
 * Props follow the standard widget contract: skillId, sessionId,
 * sessionStudentId, parameters, onAction, className.
 */
export interface LanguageLabProps {
  skillId?: string;
  sessionId?: string | null;
  sessionStudentId?: string | null;
  parameters?: Record<string, unknown>;
  onAction?: (action: string, payload: Record<string, unknown>) => void;
  className?: string;
}

type LanguageMode =
  | "grammar_correction"
  | "sentence_construction"
  | "reading_comprehension"
  | "vocabulary_in_context";

interface RubricCriterion {
  id: string;
  label: string;
  weight: number; // 0-1, sum to 1
  maxPoints: number;
}

interface LanguageLabConfig {
  mode: LanguageMode;
  title: string;
  prompt: string;
  stimulus?: string; // passage or sentence to work with
  options?: string[]; // for multiple-choice correction
  blanks?: Array<{ id: string; text: string; answer?: string }>; // cloze blanks
  sentenceParts?: string[]; // parts to reorder
  vocabularyWords?: Array<{ word: string; definition: string; context: string }>;
  rubric?: RubricCriterion[];
  allowedActions?: string[];
}

const DEFAULT_CONFIG: LanguageLabConfig = {
  mode: "grammar_correction",
  title: "Grammar Correction",
  prompt: "Select the grammatically correct version of the sentence.",
  stimulus: "She don't know the answer.",
  options: [
    "She don't know the answer.",
    "She doesn't know the answer.",
    "She not knows the answer.",
    "She does not knows the answer.",
  ],
  rubric: [
    { id: "accuracy", label: "Grammatical accuracy", weight: 0.6, maxPoints: 3 },
    { id: "clarity", label: "Clarity and meaning", weight: 0.4, maxPoints: 2 },
  ],
  allowedActions: ["submit", "reset"],
};

const LanguageLab = ({
  skillId = "communication.grammar_fundamentals",
  sessionId = null,
  sessionStudentId = null,
  parameters,
  onAction,
  className = "",
}: LanguageLabProps) => {
  const config: LanguageLabConfig = useMemo(() => {
    if (!parameters) return DEFAULT_CONFIG;
    return {
      mode: (parameters.mode as LanguageMode) || DEFAULT_CONFIG.mode,
      title: (parameters.title as string) || DEFAULT_CONFIG.title,
      prompt: (parameters.prompt as string) || DEFAULT_CONFIG.prompt,
      stimulus: (parameters.stimulus as string) || DEFAULT_CONFIG.stimulus,
      options: Array.isArray(parameters.options)
        ? (parameters.options as string[])
        : DEFAULT_CONFIG.options,
      blanks: Array.isArray(parameters.blanks)
        ? (parameters.blanks as any[])
        : DEFAULT_CONFIG.blanks,
      sentenceParts: Array.isArray(parameters.sentenceParts)
        ? (parameters.sentenceParts as string[])
        : DEFAULT_CONFIG.sentenceParts,
      vocabularyWords: Array.isArray(parameters.vocabularyWords)
        ? (parameters.vocabularyWords as any[])
        : DEFAULT_CONFIG.vocabularyWords,
      rubric: Array.isArray(parameters.rubric)
        ? (parameters.rubric as RubricCriterion[])
        : DEFAULT_CONFIG.rubric,
      allowedActions: Array.isArray(parameters.allowedActions)
        ? (parameters.allowedActions as string[])
        : DEFAULT_CONFIG.allowedActions,
    };
  }, [parameters]);

  const [response, setResponse] = useState<string>("");
  const [selectedOption, setSelectedOption] = useState<string | null>(null);
  const [blankAnswers, setBlankAnswers] = useState<Record<string, string>>({});
  const [orderedParts, setOrderedParts] = useState<string[]>([]);
  const [submitted, setSubmitted] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [rubricScores, setRubricScores] = useState<Record<string, number>>({});
  const [error, setError] = useState<string | null>(null);

  const mode = config.mode;

  // Initialize blanks
  useCallback(() => {
    if (config.blanks && config.blanks.length > 0) {
      const initial: Record<string, string> = {};
      config.blanks.forEach((b) => {
        initial[b.id] = "";
      });
      setBlankAnswers(initial);
    }
    if (config.sentenceParts && config.sentenceParts.length > 0) {
      setOrderedParts([...config.sentenceParts]);
    }
  }, [config.blanks, config.sentenceParts]);

  const handleOptionSelect = useCallback((option: string) => {
    setSelectedOption(option);
    setResponse(option);
    setError(null);
  }, []);

  const handleBlankChange = useCallback((id: string, value: string) => {
    setBlankAnswers((prev) => ({ ...prev, [id]: value }));
    setResponse(JSON.stringify(blankAnswers));
    setError(null);
  }, [blankAnswers]);

  const handlePartMove = useCallback(
    (fromIndex: number, toIndex: number) => {
      setOrderedParts((prev) => {
        const next = [...prev];
        const [removed] = next.splice(fromIndex, 1);
        next.splice(toIndex, 0, removed);
        return next;
      });
      setResponse(orderedParts.join(" "));
      setError(null);
    },
    [orderedParts],
  );

  const handleResponseChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setResponse(e.target.value);
    setSelectedOption(null);
    setError(null);
  }, []);

  const handleSubmit = useCallback(() => {
    if (mode === "grammar_correction" && !selectedOption) {
      setError("Please select an option");
      return;
    }
    if (mode === "vocabulary_in_context" && !response.trim()) {
      setError("Please enter your answer");
      return;
    }

    setError(null);
    setSubmitted(true);

    // Build rubric self-assessment (student-facing only; server is authoritative)
    const scores: Record<string, number> = {};
    let totalEarned = 0;
    let totalMax = 0;
    (config.rubric || []).forEach((criterion) => {
      // Student self-rates 0..maxPoints; this is NOT the authoritative grade.
      const selfScore = criterion.maxPoints; // placeholder — student would rate themselves
      scores[criterion.id] = selfScore;
      totalEarned += selfScore;
      totalMax += criterion.maxPoints;
    });
    setRubricScores(scores);

    const payload: Record<string, unknown> = {
      mode,
      response,
      selectedOption,
      blankAnswers,
      orderedParts,
      rubricScores,
      totalEarned,
      totalMax,
      rubric: config.rubric,
    };

    onAction?.("submit_response", payload);
  }, [mode, response, selectedOption, blankAnswers, orderedParts, config.rubric, onAction]);

  const handleReset = useCallback(() => {
    setResponse("");
    setSelectedOption(null);
    setBlankAnswers({});
    setOrderedParts(config.sentenceParts ? [...config.sentenceParts] : []);
    setSubmitted(false);
    setFeedback(null);
    setRubricScores({});
    setError(null);
    onAction?.("reset", { mode });
  }, [config.sentenceParts, onAction]);

  return (
    <Card
      tone="default"
      interactive
      className={["max-w-2xl mx-auto", className].filter(Boolean).join(" ")}
    >
      <div className="px-6 py-4 border-b border-border bg-surface-elevated">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="font-bold text-text-primary text-sm">
              {config.title}
            </h3>
            <p className="text-xs text-text-muted">{config.prompt}</p>
          </div>
          <span className="text-[10px] font-mono text-text-muted bg-surface-2 px-2 py-1 rounded border border-border/50">
            {mode.replace(/_/g, " ").toUpperCase()}
          </span>
        </div>
      </div>

      <div className="p-6">
        {/* Stimulus / passage */}
        {config.stimulus && (
          <div className="mb-4 p-3 rounded-lg border border-border/50 bg-surface-2 text-[12px] text-text-primary leading-relaxed italic">
            “{config.stimulus}”
          </div>
        )}

        {/* Mode-specific response builder */}
        <div className="mb-6">
          {mode === "grammar_correction" && config.options && (
            <div className="space-y-2">
              <p className="text-[11px] font-bold text-text-muted mb-3 uppercase tracking-wider">
                Choose the correct version
              </p>
              {config.options.map((opt) => (
                <Button
                  key={opt}
                  variant="outline"
                  size="sm"
                  className="w-full text-left justify-start"
                  onClick={() => handleOptionSelect(opt)}
                  disabled={submitted}
                  active={selectedOption === opt}
                >
                  {selectedOption === opt ? (
                    <>
                      {opt} <span className="ml-2 text-emerald-600">✓ selected</span>
                    </>
                  ) : (
                    opt
                  )}
                </Button>
              ))}
            </div>
          )}

          {mode === "sentence_construction" && config.sentenceParts && (
            <div className="space-y-3">
              <p className="text-[11px] font-bold text-text-muted mb-3 uppercase tracking-wider">
                Arrange the parts into a sentence
              </p>
              <div className="flex flex-wrap gap-2">
                {orderedParts.map((part, i) => (
                  <Button
                    key={`${part}-${i}`}
                    variant="outline"
                    size="sm"
                    onClick={() => {
                      // Move selected part to end (simplified reorder)
                      handlePartMove(i, orderedParts.length - 1);
                    }}
                    disabled={submitted}
                  >
                    {part}
                  </Button>
                ))}
              </div>
              <p className="text-[10px] text-text-muted mt-2">
                Ordered: <span className="font-mono text-text-primary">{orderedParts.join(" ")}</span>
              </p>
            </div>
          )}

          {mode === "reading_comprehension" && (
            <div className="space-y-3">
              <p className="text-[11px] font-bold text-text-muted mb-3 uppercase tracking-wider">
                Write your answer
              </p>
              <textarea
                className="w-full min-h-[120px] px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                value={response}
                onChange={handleResponseChange}
                disabled={submitted}
                placeholder="Type your response here..."
              />
            </div>
          )}

          {mode === "vocabulary_in_context" && config.vocabularyWords && (
            <div className="space-y-3">
              <p className="text-[11px] font-bold text-text-muted mb-3 uppercase tracking-wider">
                Use the word in context
              </p>
              <div className="space-y-2">
                {config.vocabularyWords.map((v) => (
                  <div key={v.word} className="p-3 rounded-lg border border-border/50 bg-white">
                    <p className="text-xs font-bold text-text-primary">{v.word}</p>
                    <p className="text-[10px] text-text-muted">{v.definition}</p>
                    <p className="text-[10px] italic text-text-muted">"{v.context}"</p>
                  </div>
                ))}
              </div>
              <textarea
                className="w-full min-h-[120px] px-3 py-2 rounded-lg border border-border bg-white text-sm text-text-primary focus:outline-none focus:ring-2 focus:ring-primary"
                value={response}
                onChange={handleResponseChange}
                disabled={submitted}
                placeholder="Write a sentence using the word above..."
              />
            </div>
          )}
        </div>

        {/* Rubric display (unscored activities only show rubric; scored activities let server evaluate) */}
        {config.rubric && config.rubric.length > 0 && (
          <div className="mb-6 rounded-lg border border-border/50 bg-surface-2 p-4">
            <p className="text-[10px] font-bold text-text-muted uppercase tracking-wider mb-3">
              Evaluation rubric
            </p>
            <div className="space-y-2">
              {config.rubric.map((c) => (
                <div key={c.id} className="flex justify-between items-center text-[11px]">
                  <span className="text-text-muted">{c.label}</span>
                  <span className="text-text-primary font-mono">
                    0 / {c.maxPoints}
                  </span>
                </div>
              ))}
            </div>
            <p className="text-[10px] text-text-muted mt-3">
              Subjective responses are assessed against this rubric by the
              instructor/service layer — the widget captures your response only.
            </p>
          </div>
        )}

        {/* Action buttons */}
        <div className="flex gap-3">
          {mode === "grammar_correction" ? (
            <Button
              variant="primary"
              size="sm"
              onClick={handleSubmit}
              disabled={!selectedOption || submitted || actionInProgress}
            >
              Submit Answer
            </Button>
          ) : (
            <Button
              variant="primary"
              size="sm"
              onClick={handleSubmit}
              disabled={!response.trim() || submitted || actionInProgress}
            >
              Submit Response
            </Button>
          )}
          <Button variant="ghost" size="sm" onClick={handleReset}>
            Reset
          </Button>
        </div>

        {submitted && feedback && (
          <div className="mt-4 rounded-lg border border-emerald-200/50 p-3 bg-emerald-50/50">
            <span className="text-xs text-emerald-700">{feedback}</span>
          </div>
        )}

        {error && (
          <div className="mt-4 rounded-lg border border-rose-400/30 p-3 bg-rose-500/5">
            <span className="text-xs text-rose-600">{error}</span>
          </div>
        )}
      </div>
    </Card>
  );
};

export default LanguageLab;
