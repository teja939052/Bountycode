import type { ReactNode } from "react";
import { Link, Navigate } from "react-router-dom";
import useAuthStore from "../store/authStore";
import { isOwnerUser } from "../utils/ownerRouting";

export default function AdminGuard({ children }: { children: ReactNode }) {
  const { user, loading, loadUser } = useAuthStore();
  if (loading) return <div role="status" className="p-10 text-slate-500">Checking owner access…</div>;
  if (!user) return <Navigate to="/login" replace state={{ returnTo: "/admin" }} />;
  if (!isOwnerUser(user)) {
    // Never silently send an authenticated student to /dashboard: doing so
    // concealed an owner-configuration problem. Backend APIs still enforce
    // require_admin; no client-side state can grant server permissions.
    return <main className="min-h-[60vh] bg-white px-5 py-16 flex justify-center">
      <section className="max-w-xl w-full rounded-3xl border border-emerald-100 bg-white p-8 shadow-sm">
        <span className="text-xs font-semibold uppercase tracking-widest text-emerald-700">BountyCode founder console</span>
        <h1 className="mt-3 text-3xl font-bold text-slate-900">Owner access required</h1>
        <p className="mt-4 text-slate-600">You're signed in, but this account has not been granted founder access by the server. Use your designated owner account or check the owner configuration.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <button type="button" onClick={() => void loadUser()} className="rounded-xl bg-emerald-700 px-5 py-3 font-semibold text-white hover:bg-emerald-800">Recheck access</button>
          <Link to="/dashboard" className="rounded-xl border border-slate-200 px-5 py-3 font-medium text-slate-700">Student dashboard</Link>
        </div>
      </section>
    </main>;
  }
  return <>{children}</>;
}
