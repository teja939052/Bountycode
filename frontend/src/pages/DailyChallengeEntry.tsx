import {Link, Navigate} from "react-router-dom";
import {useDailyChallenge} from "../hooks/useQuestions";

export default function DailyChallengeEntry() {
  const {data, isLoading} = useDailyChallenge();
  if (isLoading) return <main className="mx-auto max-w-3xl px-4 py-10" aria-busy="true"><p role="status">Loading today&apos;s selected challenge…</p></main>;
  const questionId = data?.problem?.id;
  if (typeof questionId === "string" && questionId.length > 0) return <Navigate to={`/solve/${encodeURIComponent(questionId)}`} replace />;
  return <main className="mx-auto max-w-3xl px-4 py-10">
    <h1 className="text-2xl font-semibold text-[#17231c]">Daily challenge unavailable</h1>
    <p className="mt-2 text-sm text-slate-600">The selected challenge could not be loaded. Return to the question bank and try again.</p>
    <Link className="mt-5 inline-flex rounded-lg border border-emerald-800 px-4 py-2 font-semibold text-emerald-900" to="/question-bank">Back to question bank</Link>
  </main>;
}
