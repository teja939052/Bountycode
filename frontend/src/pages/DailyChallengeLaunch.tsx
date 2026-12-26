import {Link} from "react-router-dom";
import {CalendarDays,Code2,BookOpen} from "lucide-react";

export default function DailyChallengeLaunch(){
 return <section className="mx-auto max-w-3xl space-y-6 p-4 text-slate-900 sm:p-8">
  <header className="rounded-3xl border border-slate-200 bg-white p-7">
   <CalendarDays className="text-emerald-800"/><h1 className="mt-3 text-3xl font-bold">Daily preparation</h1>
   <p className="mt-3 text-slate-600">Build a consistent study routine using the same personalized plan, practice sessions and recorded learning progress as your workspace.</p>
  </header>
  <Link to="/prepare?area=today" className="block rounded-2xl bg-emerald-800 p-6 text-white hover:bg-emerald-900"><BookOpen/><h2 className="mt-2 text-xl font-semibold">Open today’s plan</h2><p className="mt-1 text-sm text-emerald-100">Continue your next eligible learning activity.</p></Link>
  <Link to="/problem-of-the-day" className="block rounded-2xl border border-slate-200 bg-white p-6"><Code2 className="text-emerald-800"/><h2 className="mt-2 text-xl font-semibold">Daily coding practice</h2><p className="mt-1 text-sm text-slate-600">Practice a released problem when available.</p></Link>
  <p className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">The separate 30-day competition, enrollment and competitive rewards are not released yet. Your existing progress is unchanged.</p>
 </section>
}
