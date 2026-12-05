import { useState, useCallback } from "react";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import { QuestionDetail } from "@/services/api/types";

function stringValue(value: unknown, fallback = ""): string {
  return typeof value === "string" ? value : fallback;
}
function stringList(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((item): item is string => typeof item === "string") : [];
}
function optionList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.map(item => typeof item === "string" ? item : item && typeof item.text === "string" ? item.text : "");
}
function indexList(value: string): number[] {
  try {
    const parsed: unknown = JSON.parse(value);
    return Array.isArray(parsed) ? parsed.filter((item): item is number => Number.isInteger(item)) : [];
  } catch { return []; }
}

type QuestionRendererProps = {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
};

// ============================================================================
// Helper: Word chip for drag-and-drop interactions
// ============================================================================
function WordChip({
  word,
  index,
  selected,
  onClick,
  disabled,
}: {
  word: string;
  index: number;
  selected: boolean;
  onClick: (index: number) => void;
  disabled?: boolean;
}) {
  return (
    <button
      key={index}
      type="button"
      onClick={() => onClick(index)}
      disabled={disabled}
      className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-xl text-xs font-medium transition-all ${
        selected
          ? "bg-primary/10 border-primary text-primary"
          : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
      }`}
    >
      <span className="w-5 h-5 rounded-full border flex items-center justify-center text-[10px] font-bold">
        {index + 1}
      </span>
      {word}
    </button>
  );
}

// ============================================================================
// 1. Single-choice MCQ - Clean A/B/C/D layout
// ============================================================================
function SingleChoiceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const options = optionList(question.options);
  const selectedIndex = answer ? parseInt(answer, 10) : -1;

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Select one answer
      </div>
      <div className="space-y-2">
        {options.map((opt: string, i: number) => (
          <button
            key={i}
            type="button"
            onClick={() => setAnswer(String(i))}
            disabled={disabled}
            className={`flex items-center gap-3 p-3 rounded-xl text-left border transition-all ${
              selectedIndex === i
                ? "bg-primary/10 border-primary text-primary"
                : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
            }`}
          >
            <div className="flex items-center gap-2 shrink-0">
              <span className="w-5 h-5 rounded-full border flex items-center justify-center text-[10px] font-bold">
                {String.fromCharCode(65 + i)}
              </span>
              <span className="text-sm text-text">{opt}</span>
            </div>
          </button>
        ))}
      </div>
    </div>
  );
}

// ============================================================================
// 2. Multiple-select MCQ - Checkbox-style
// ============================================================================
function MultipleChoiceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const options = optionList(question.options);
  const selected = new Set(answer ? answer.split(",").map(String) : []);

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Select all that apply
      </div>
      <div className="space-y-2">
        {options.map((opt: string, i: number) => {
          const isSelected = selected.has(String(i));
          return (
            <button
              key={i}
              type="button"
              onClick={() => {
                const next = new Set(selected);
                if (next.has(String(i))) next.delete(String(i));
                else next.add(String(i));
                setAnswer(Array.from(next).join(","));
              }}
              disabled={disabled}
              className={`flex items-center gap-3 p-3 rounded-xl text-left border transition-all ${
                isSelected
                  ? "bg-primary/10 border-primary text-primary"
                  : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
              }`}
            >
              <div className="flex items-center gap-2 shrink-0">
                <span className="w-5 h-5 rounded flex items-center justify-center text-[10px] font-bold border">
                  {isSelected ? "✓" : i + 1}
                </span>
                <span className="text-sm text-text">{opt}</span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ============================================================================
// 3. Numerical entry - With unit support
// ============================================================================
function NumericalEntryRenderer({
  answer,
  setAnswer,
  disabled,
}: {
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Enter numerical answer
      </div>
      <input
        type="text"
        value={answer}
        onChange={(e) => setAnswer(e.target.value.replace(/[^0-9.\-]/g, ""))}
        disabled={disabled}
        className="w-full px-3 py-2 rounded-xl border border-border bg-white text-text focus:border-primary focus:ring-1 focus:ring-primary text-sm font-mono"
        placeholder="0"
      />
    </div>
  );
}

// ============================================================================
// 4. Coding - Professional editor
// ============================================================================
function CodingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const starterCode = stringValue(question.starter_code);
  const language = stringValue(question.language, "python");

  return (
    <div className="space-y-3">
      <div className="flex items-center gap-2 mb-3">
        <span className="text-[10px] font-bold uppercase tracking-wider text-text-muted">
          Write your solution
        </span>
        <select
          value={language}
          onChange={() => {}}
          disabled
          className="text-xs font-mono text-text-muted bg-white px-2 py-1 rounded border border-border"
        >
          <option value="python">Python</option>
          <option value="cpp">C++</option>
          <option value="java">Java</option>
          <option value="c">C</option>
        </select>
      </div>
      <textarea
        value={answer || starterCode}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[300px] px-3 py-2 rounded-xl border border-border bg-white font-mono text-sm text-text focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Write your code here..."
      />
    </div>
  );
}

// ============================================================================
// 5. Output prediction - Code + output prediction
// ============================================================================
function OutputPredictionRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const code = stringValue(question.code_snippet);

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Predict the output
      </div>
      <div className="rounded-xl border border-border bg-white p-3 font-mono text-xs text-text-secondary overflow-x-auto">
        {code}
      </div>
      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[120px] px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="What will this code output?"
      />
      <div className="text-[10px] text-text-muted">
        Example format:{" "}
        <span className="font-mono text-text">42</span>{" "}
        or{" "}
        <span className="font-mono text-text">Hello, World!</span>
      </div>
    </div>
  );
}

// ============================================================================
// 6. Debugging - Line-by-line code with line selection
// ============================================================================
function DebuggingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const buggyCode = stringValue(question.buggy_code);
  const lines = buggyCode.split("\n");

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Find the buggy line
      </div>
      <div className="rounded-xl border border-border bg-white p-3 overflow-x-auto">
        <table className="w-full text-[10px] font-mono border-collapse">
          <tbody>
            {lines.map((line, i) => (
              <tr key={i} className="border-b border-border/50">
                <td className="w-8 pr-2 text-text-muted">
                  {i + 1}
                </td>
                <td>
                  <button
                    type="button"
                    onClick={() => setAnswer(String(i))}
                    disabled={disabled}
                    className={`flex items-center gap-2 px-3 py-1 text-left rounded text-sm transition-all ${
                      answer === String(i)
                        ? "bg-primary/10 border-l-4 border-primary text-primary"
                        : "border-l-2 border-transparent text-text-secondary hover:bg-surfaceHover"
                    }`}
                  >
                    {line}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ============================================================================
// 7. Parsons problem - Drag-and-drop code blocks
// ============================================================================
function ParsonsRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const blocks = stringList(question.code_blocks);
  const selected = indexList(answer);

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Arrange code blocks in correct order
      </div>
      <div className="space-y-2">
        {blocks.map((block: string, i: number) => {
          const isSelected = selected.includes(i);
          const position = selected.indexOf(i);
          return (
            <button
              key={i}
              type="button"
              onClick={() => {
                const next = [...selected];
                const idx = next.indexOf(i);
                if (idx >= 0) next.splice(idx, 1);
                else next.push(i);
                setAnswer(JSON.stringify(next));
              }}
              disabled={disabled}
              className={`flex items-start gap-3 p-3 rounded-xl text-left border transition-all ${
                isSelected
                  ? `bg-primary/10 border-primary text-primary`
                  : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
              }`}
            >
              <div className="flex items-center gap-2 shrink-0">
                <span className="w-5 h-5 rounded flex items-center justify-center text-[10px] font-bold border">
                  {position >= 0 ? position + 1 : "?"}
                </span>
                <span className="text-xs font-mono text-text">{block}</span>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}

// ============================================================================
// 8. Algorithm tracing - Step-by-step visualization
// ============================================================================
function AlgorithmTracingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const traceSteps = Array.isArray(question.trace_steps) ? question.trace_steps : [];

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Trace the algorithm step by step
      </div>
      <div className="space-y-2">
        {traceSteps.map((step: any, i: number) => (
          <div key={i} className="flex items-start gap-3 p-3 rounded-xl border border-border bg-white">
            <div className="flex items-center gap-2 shrink-0">
              <span className="w-5 h-5 rounded-full border flex items-center justify-center text-[10px] font-bold">
                {i + 1}
              </span>
            </div>
            <div className="flex-1">
              <div className="text-xs font-mono text-text-secondary mb-1">
                {step.description || `Step ${i + 1}`}
              </div>
              <div className="text-sm text-text">{step.code || ""}</div>
            </div>
          </div>
        ))}
      </div>
      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[120px] px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Write your trace output..."
      />
    </div>
  );
}

// ============================================================================
// 9. SQL renderer - Query editor with schema
// ============================================================================
function SQLRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const schema = stringValue(question.schema);
  const starterQuery = stringValue(question.starter_query, "SELECT * FROM ");

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Write your SQL query
      </div>
      {schema && (
        <div className="rounded-xl border border-border bg-white p-3 font-mono text-xs text-text-secondary overflow-x-auto mb-3">
          {schema}
        </div>
      )}
      <textarea
        value={answer || starterQuery}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[200px] px-3 py-2 rounded-xl border border-border bg-white font-mono text-sm text-text focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Write your SQL query..."
      />
    </div>
  );
}

// ============================================================================
// 10. SQL result prediction - Predict result table
// ============================================================================
function SQLResultRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const query = stringValue(question.query);
  const tableData = Array.isArray(question.table_data) ? question.table_data.filter(row => row && typeof row === "object" && !Array.isArray(row)) : [];

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Predict the query result
      </div>
      <div className="rounded-xl border border-border bg-white p-3 font-mono text-xs text-text-secondary overflow-x-auto mb-3">
        {query}
      </div>
      {tableData.length > 0 && (
        <div className="overflow-x-auto mb-3">
          <table className="w-full text-[10px] border-collapse font-mono">
            <thead>
              <tr className="border-b border-border bg-surface/30">
                {Object.keys(tableData[0]).map((col) => (
                  <th key={col} className="px-2 py-1 text-left text-text-muted font-medium">
                    {col}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {tableData.map((row: any, i: number) => (
                <tr key={i} className="border-b border-border/50">
                  {Object.values(row).map((val: any, j: number) => (
                    <td key={j} className="px-2 py-1 text-text">
                      {val}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[120px] px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Predict the result table..."
      />
    </div>
  );
}

// ============================================================================
// 11. Constraint construction - Build arrangements
// ============================================================================
function ConstraintRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const entities = stringList(question.entities);
  const constraints = stringList(question.constraints);

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Construct the solution satisfying all constraints
      </div>
      <div className="space-y-2">
        {constraints.map((c: string, i: number) => (
          <div key={i} className="flex items-start gap-2 p-2 rounded-lg border border-border bg-white text-xs text-text-secondary">
            <span className="shrink-0 text-primary">•</span>
            <span className="flex-1">{c}</span>
          </div>
        ))}
      </div>
      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[150px] px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Describe your construction..."
      />
    </div>
  );
}

// ============================================================================
// 12. Sentence construction - Word tiles
// ============================================================================
function SentenceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}) {
  const words = stringList(question.words);
  const currentWords = answer ? answer.split(" ") : [];

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Construct a correct sentence
      </div>
      <div className="flex flex-wrap gap-2">
        {words.map((word: string, i: number) => {
          const alreadyUsed = currentWords.includes(word);
          return (
            <button
              key={i}
              type="button"
              onClick={() => {
                if (alreadyUsed) {
                  setAnswer(answer.split(" ").filter((w) => w !== word).join(" "));
                } else {
                  setAnswer(answer ? answer + " " + word : word);
                }
              }}
              disabled={disabled}
              className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
                alreadyUsed
                  ? "bg-primary/10 border-primary text-primary"
                  : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
              }`}
            >
              {word}
            </button>
          );
        })}
      </div>
      <textarea
        value={answer}
        onChange={(e) => setAnswer(e.target.value)}
        disabled={disabled}
        className="w-full min-h-[100px] px-3 py-2 rounded-xl border border-border bg-white text-text font-mono text-sm focus:border-primary focus:ring-1 focus:ring-primary"
        placeholder="Write your sentence..."
      />
    </div>
  );
}

// ============================================================================
// Renderer map
// ============================================================================
const RENDERER_MAP: Record<string, React.FC<any>> = {
  single_choice: SingleChoiceRenderer,
  multiple_choice: MultipleChoiceRenderer,
  numerical_entry: NumericalEntryRenderer,
  coding: CodingRenderer,
  output_prediction: OutputPredictionRenderer,
  debugging: DebuggingRenderer,
  parsons: ParsonsRenderer,
  algorithm_trace: AlgorithmTracingRenderer,
  sql: SQLRenderer,
  sql_result: SQLResultRenderer,
  constraint: ConstraintRenderer,
  sentence: SentenceRenderer,
};

export function QuestionRenderer({
  question,
  answer,
  setAnswer,
  disabled = false,
}: QuestionRendererProps) {
  const type = stringValue(question.type, "single_choice");
  const Renderer = RENDERER_MAP[type] || (type === "code" ? CodingRenderer : type === "single" || type === "mcq" || type === "aptitude" ? SingleChoiceRenderer : null);
  if (!Renderer) return <p role="alert">This question format is not supported by this practice view.</p>;

  return (
    <Renderer
      question={question}
      answer={answer}
      setAnswer={setAnswer}
      disabled={disabled}
    />
  );
}

// ============================================================================
// Hint display component
// ============================================================================
export function QuestionHint({
  question,
  level = 1,
  onHint,
}: {
  question: QuestionDetail;
  level?: number;
  onHint?: () => void;
}) {
  const [currentHint, setCurrentHint] = useState(0);
  const hints = stringList(question.hints);

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2 mb-2">
        <button
          onClick={() => {
            onHint?.();
            setCurrentHint((prev) => Math.min(prev + 1, hints.length));
          }}
          disabled={currentHint >= hints.length}
          className="flex items-center gap-2 px-3 py-1.5 rounded-lg border border-primary/30 bg-primary/5 text-primary text-xs font-medium"
        >
          <span className="text-xs">{currentHint + 1}</span>
          <span>Get Hint</span>
        </button>
        <span className="text-[10px] text-text-muted">
          {currentHint}/{hints.length}
        </span>
      </div>
      {currentHint > 0 && currentHint <= hints.length && (
        <div className="rounded-lg border border-border bg-surface/30 p-3 text-xs text-text-secondary">
          {hints[currentHint - 1]}
        </div>
      )}
    </div>
  );
}

export default QuestionRenderer;