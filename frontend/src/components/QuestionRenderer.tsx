import { useState, useCallback, useMemo } from "react";
import { Card } from "@/components/design-system/Card";
import { Button } from "@/components/design-system/Button";
import { QuestionItem, QuestionDetail } from "@/services/api/types";

// Base renderer - single-choice MCQ
function SingleChoiceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const options = question.options || [];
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
            className={`flex items-start gap-3 p-3 rounded-xl text-left border transition-all ${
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

// Multiple-select MCQ renderer
function MultipleChoiceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const options = question.options || [];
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
              className={`flex items-start gap-3 p-3 rounded-xl text-left border transition-all ${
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

// Numerical entry renderer
function NumericalEntryRenderer({
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "answer" | "setAnswer" | "disabled">) {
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

// Coding renderer
function CodingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const starterCode = question.starter_code || "";
  const language = question.language || "python";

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

// Output prediction renderer
function OutputPredictionRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const code = question.code_snippet || "";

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
        Example format: <span className="font-mono text-text">42</span> or <span className="font-mono text-text">Hello, World!</span>
      </div>
    </div>
  );
}

// Debugging renderer
function DebuggingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const buggyCode = question.buggy_code || "";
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

// Parsons problem renderer
function ParsonsRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const blocks = question.code_blocks || [];
  const selected = answer ? JSON.parse(answer) : [];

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

// Algorithm tracing renderer
function AlgorithmTracingRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const traceSteps = question.trace_steps || [];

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

// SQL renderer
function SQLRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const schema = question.schema || "";
  const starterQuery = question.starter_query || "SELECT * FROM ";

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

// SQL result prediction renderer
function SQLResultRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const query = question.query || "";
  const tableData = question.table_data || [];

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

// Constraint construction renderer
function ConstraintRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const entities = question.entities || [];
  const constraints = question.constraints || [];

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

// Sentence construction renderer
function SentenceRenderer({
  question,
  answer,
  setAnswer,
  disabled,
}: Pick<QuestionRendererProps, "question" | "answer" | "setAnswer" | "disabled">) {
  const words = question.words || [];

  return (
    <div className="space-y-3">
      <div className="text-[10px] font-bold uppercase tracking-wider text-text-muted mb-1">
        Construct a correct sentence
      </div>
      <div className="flex flex-wrap gap-2">
        {words.map((word: string, i: number) => (
          <button
            key={i}
            type="button"
            onClick={() => setAnswer(answer ? answer + " " + word : word)}
            disabled={disabled}
            className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-all ${
              answer.split(" ").includes(word)
                ? "bg-primary/10 border-primary text-primary"
                : "border-border/50 bg-white text-text-secondary hover:border-primary/50"
            }`}
          >
            {word}
          </button>
        ))}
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

// Map of question type to renderer component
interface QuestionRendererProps {
  question: QuestionDetail;
  answer: string;
  setAnswer: (answer: string) => void;
  disabled?: boolean;
}

const RENDERER_MAP: Record<string, React.FC<QuestionRendererProps>> = {
  "single_choice": SingleChoiceRenderer,
  "multiple_choice": MultipleChoiceRenderer,
  "numerical_entry": NumericalEntryRenderer,
  "coding": CodingRenderer,
  "output_prediction": OutputPredictionRenderer,
  "debugging": DebuggingRenderer,
  "parsons": ParsonsRenderer,
  "algorithm_trace": AlgorithmTracingRenderer,
  "sql": SQLRenderer,
  "sql_result": SQLResultRenderer,
  "constraint": ConstraintRenderer,
  "sentence": SentenceRenderer,
};

export function QuestionRenderer({
  question,
  answer,
  setAnswer,
  disabled = false,
}: QuestionRendererProps) {
  const type = question.type || "single_choice";
  const Renderer = RENDERER_MAP[type] || SingleChoiceRenderer;

  return (
    <Renderer
      question={question}
      answer={answer}
      setAnswer={setAnswer}
      disabled={disabled}
    />
  );
}

// Hint display component
export function QuestionHint({
  question,
  level = 1,
  onHint,
}: {
  question: QuestionDetail;
  level?: number;
  onHint?: () => void;
}) {
  const [currentHint, setCurrentHint] = useState(level);
  const hints = question.hints || [];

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
          {currentHint + 1}/{hints.length}
        </span>
      </div>
      {currentHint < hints.length && (
        <div className="rounded-lg border border-border bg-surface/30 p-3 text-xs text-text-secondary">
          {hints[currentHint]}
        </div>
      )}
    </div>
  );
}

export default QuestionRenderer;