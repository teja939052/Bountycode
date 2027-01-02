import { useState } from "react";
import api from "../services/api";

export default function PercentagesAcademy() {
  const [step, setStep] = useState<"learn" | "trace" | "practice" | "test" | "result">("learn");
  const [attemptId, setAttemptId] = useState<string | null>(null);
  const [questions, setQuestions] = useState<any[]>([]);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [report, setReport] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const startTest = async () => {
    setError(null);
    try {
      const r = await (api as any).exam.start({ topic: "percentages", count: 5, duration_minutes: 10 });
      setAttemptId(r.attempt_id);
      setQuestions(r.questions);
      setStep("test");
    } catch {
      setError("This assessment is temporarily unavailable. No attempt was started.");
    }
  };
  const submit = async () => {
    if (!attemptId) return;
    setError(null);
    try {
      for (const q of questions) {
        if (answers[q.id]) {
          await (api as any).exam.answer({ attempt_id: attemptId, question_id: q.id, answer: answers[q.id] });
        }
      }
      const r = await (api as any).exam.complete(attemptId);
      setReport(r);
      setStep("result");
    } catch {
      setError("This assessment could not be submitted. No result was recorded.");
    }
  };
  return (
    <div className="max-w-3xl mx-auto p-6 space-y-6">
      {error && <div role="alert" className="rounded-xl border border-amber-300 bg-amber-50 p-4 text-amber-950">{error}</div>}
      <h1 className="text-2xl font-bold">Percentages Academy</h1>
      {step === "learn" && (
        <div className="space-y-4">
          <p>A percentage is a number expressed as a fraction of 100.</p>
          <pre className="bg-gray-900 text-green-300 p-3 rounded">x% of N = (x/100) × N</pre>
          <button className="btn-primary" onClick={() => setStep("trace")}>Next: Trace</button>
        </div>
      )}
      {step === "trace" && (
        <div className="space-y-4">
          <p>Predict: 20% of 150 = ?</p>
          <button className="btn-primary" onClick={() => setStep("practice")}>Next: Practice</button>
        </div>
      )}
      {step === "practice" && (
        <div className="space-y-4">
          <p>Practice: applied percentages.</p>
          <button className="btn-primary" onClick={startTest}>Start Test</button>
        </div>
      )}
      {step === "test" && (
        <div className="space-y-4">
          {questions.map((q) => (
            <div key={q.id} className="border p-3 rounded">
              <p>{q.question}</p>
              {Object.entries(q.options || {}).map(([k, v]) => (
                <label key={k} className="block">
                  <input type="radio" name={q.id} value={k}
                    checked={answers[q.id] === k}
                    onChange={() => setAnswers({ ...answers, [q.id]: k })} /> {k}. {String(v)}
                </label>
              ))}
            </div>
          ))}
          <button className="btn-primary" onClick={submit}>Submit</button>
        </div>
      )}
      {step === "result" && report && (
        <div className="space-y-4">
          <p>Score: {report.score}% ({report.correct}/{report.total})</p>
          <button className="btn-primary" onClick={() => setStep("learn")}>Restart</button>
        </div>
      )}
    </div>
  );
}
