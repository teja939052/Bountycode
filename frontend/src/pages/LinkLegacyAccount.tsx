import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import useAuthStore from "../store/authStore";
import { claimLegacyProfile, getSupabaseAccessToken, signOutSupabase } from "../services/auth/supabaseClient";
import { destinationAfterLogin } from "../utils/ownerRouting";

export default function LinkLegacyAccount() {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();
  const setAuth = useAuthStore(s => s.setAuth);
  useEffect(() => {
    void getSupabaseAccessToken().then(token => {
      if (!token) navigate("/login", { replace: true });
    }).catch(() => navigate("/login", { replace: true }));
  }, [navigate]);
  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { user, token } = await claimLegacyProfile(password);
      setAuth(user, token);
      navigate(destinationAfterLogin(user), { replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Account linking failed");
    } finally {
      setBusy(false);
    }
  }
  async function switchAccount() {
    await signOutSupabase();
    navigate("/login", { replace: true });
  }
  return <main className="min-h-screen bg-[#f8fbf8] p-6 flex items-center justify-center">
    <section className="w-full max-w-lg rounded-3xl bg-white border border-green-200 shadow-lg p-8">
      <p className="text-xs uppercase font-bold tracking-widest text-green-700">Keep your progress</p>
      <h1 className="text-3xl font-bold mt-3 text-slate-900">Link your previous account</h1>
      <p className="mt-3 text-slate-600">We found an existing BountyCode account under this verified email. Enter your <strong>previous BountyCode password</strong> once to keep your existing progress, plan and history.</p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <label className="block text-sm font-medium text-slate-800">Previous password
          <input type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} className="mt-2 w-full rounded-xl border border-slate-200 p-3 outline-none focus:ring-2 focus:ring-green-500" />
        </label>
        {error && <p role="alert" className="text-red-700 text-sm">{error}</p>}
        <button disabled={busy} className="w-full rounded-xl bg-green-700 hover:bg-green-800 p-3 text-white font-semibold disabled:opacity-50">{busy ? "Linking securely…" : "Restore my previous progress"}</button>
      </form>
      <p className="mt-5 text-sm text-slate-600">Forgot your old password? <Link to="/forgot-password" className="text-green-700 underline">You can reset your Supabase password</Link>, but recovering your old progress still requires support to verify legacy ownership.</p>
      <button type="button" onClick={() => void switchAccount()} className="mt-4 text-sm text-slate-500 underline">Use another account</button>
    </section>
  </main>;
}
