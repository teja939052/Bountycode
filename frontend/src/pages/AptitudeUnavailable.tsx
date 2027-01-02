import {Link} from "react-router-dom";

export default function AptitudeUnavailable() {
  return <main className="mx-auto max-w-2xl px-5 py-16">
    <h1 className="text-3xl font-semibold text-slate-900">Aptitude tests are unavailable</h1>
    <p className="mt-4 text-slate-700">This test is being updated to use verified questions and server-graded attempts.</p>
    <p className="mt-3 text-slate-700">You can browse the available practice questions while that work is in progress.</p>
    <Link to="/prepare?area=practice" className="mt-6 inline-flex rounded-lg bg-emerald-800 px-4 py-3 font-semibold text-white">Browse practice</Link>
  </main>;
}
