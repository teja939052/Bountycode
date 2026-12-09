import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api from "../services/api";
import { changeSupabasePassword, isSupabaseAuth, signOutSupabase } from "../services/auth/supabaseClient";

export default function ResetPassword() {
  const [params] = useSearchParams();
  const [email, setEmail] = useState(params.get("email") || "");
  const token = params.get("token") || "";
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setError("");
    if (password.length < 8) { setError("Use at least 8 characters."); return; }
    if (password !== repeat) { setError("Passwords do not match."); return; }
    setBusy(true);
    try {
      if (isSupabaseAuth) {
        // Supabase's verified recovery token gives a temporary authenticated
        // session. Never send that token or the new password to FastAPI.
        await changeSupabasePassword(password);
        await signOutSupabase();
      } else {
        if (!token || !email) throw new Error("Invalid legacy password reset link.");
        await api.resetPassword(email, token, password);
      }
      setDone(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset password");
    } finally { setBusy(false); }
  }

  return <main className="min-h-screen flex items-center justify-center bg-[#f8fbf8] px-5 py-12">
    <section className="w-full max-w-md rounded-3xl border border-green-200 bg-white p-8 shadow-xl">
      <p className="text-xs uppercase tracking-widest font-bold text-green-700">BountyCode security</p>
      <h1 className="mt-3 text-3xl font-bold text-slate-900">Set a new password</h1>
      {done ? <>
        <p className="mt-4 text-green-800" role="status">Password updated successfully. Sign in with your new password.</p>
        <button className="mt-6 w-full rounded-xl bg-green-700 px-5 py-3 text-white" onClick={() => navigate("/login", { replace: true })}>Go to sign in</button>
      </> : <form className="mt-6 space-y-4" onSubmit={submit}>
        {!isSupabaseAuth && <label className="block text-sm font-semibold text-slate-700">Email
          <input type="email" required value={email} onChange={e => setEmail(e.target.value)} className="mt-2 w-full rounded-xl border p-3" />
        </label>}
        <label className="block text-sm font-semibold text-slate-700">New password
          <input autoComplete="new-password" type="password" minLength={8} required value={password} onChange={e => setPassword(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 focus:ring-2 focus:ring-green-500" />
        </label>
        <label className="block text-sm font-semibold text-slate-700">Confirm new password
          <input autoComplete="new-password" type="password" minLength={8} required value={repeat} onChange={e => setRepeat(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-300 p-3 focus:ring-2 focus:ring-green-500" />
        </label>
        {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
        <button type="submit" disabled={busy} className="w-full rounded-xl bg-green-700 p-3 font-semibold text-white hover:bg-green-800 disabled:opacity-60">{busy ? "Updating password…" : "Update password"}</button>
      </form>}
      <Link to="/forgot-password" className="mt-6 inline-block text-sm text-green-700 underline">Request a new recovery link</Link>
    </section>
  </main>;
}
