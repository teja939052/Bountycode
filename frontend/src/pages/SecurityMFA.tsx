import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  enrollTotpFactor, hasSupabaseSession, isSupabaseGoogle, listTotpFactors,
  removeUnverifiedTotpFactor, sessionMfaLevelForDisplay, verifyTotpFactor,
  type MfaFactor,
} from "../services/auth/supabaseClient";

/**
 * User-controlled TOTP enrollment. No factor secret is sent to BountyCode APIs.
 * The backend makes the actual authorization decision from a verified JWT.
 */
export default function SecurityMFA() {
  const [factors, setFactors] = useState<MfaFactor[]>([]);
  const [enrollment, setEnrollment] = useState<{id:string;qrCode:string;secret:string}|null>(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [level, setLevel] = useState(sessionMfaLevelForDisplay());

  const active = useMemo(
    () => factors.find(item => item.status === "verified"),
    [factors]
  );
  const pending = useMemo(
    () => factors.find(item => item.status === "unverified"),
    [factors]
  );
  const supported = isSupabaseGoogle && hasSupabaseSession();

  const refresh = useCallback(async () => {
    if (!supported) return;
    const found = await listTotpFactors();
    setFactors(found);
    setLevel(sessionMfaLevelForDisplay());
  }, [supported]);

  useEffect(() => {
    void refresh().catch(err => setError(err instanceof Error ? err.message : "Could not load security factors"));
  }, [refresh]);

  const enroll = async () => {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      // If setup was abandoned, clear only the unverified factor.
      if (pending) await removeUnverifiedTotpFactor(pending.id);
      setEnrollment(await enrollTotpFactor());
      setCode("");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authenticator setup failed");
    } finally {
      setBusy(false);
    }
  };

  const verify = async () => {
    const id = enrollment?.id || active?.id;
    if (!id) {
      setError("Enroll an authenticator first.");
      return;
    }
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await verifyTotpFactor(id, code);
      setCode("");
      setEnrollment(null);
      setLevel(sessionMfaLevelForDisplay());
      setMessage("Authenticator verified. This session now has stronger authentication.");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authenticator verification failed");
    } finally {
      setBusy(false);
    }
  };

  return <main className="min-h-screen bg-[#fafcfb] px-4 py-12 text-slate-900">
    <section className="mx-auto max-w-xl rounded-3xl border border-emerald-100 bg-white p-6 shadow-sm sm:p-9">
      <div className="text-xs font-bold uppercase tracking-[0.18em] text-emerald-700">Account protection</div>
      <h1 className="mt-3 text-3xl font-semibold">Authenticator verification</h1>
      <p className="mt-3 text-sm leading-relaxed text-slate-600">
        Protect your BountyCode account with a six-digit code from an authenticator app.
        For an administrator, this is an additional factor beyond signing in with Google.
      </p>
      {!supported ? <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-slate-700">
        This account is currently using a legacy password session. Sign in through
        Supabase Google authentication to enroll an authenticator.
        <div className="mt-4"><Link className="font-semibold text-emerald-800 underline" to="/login">Open sign-in</Link></div>
      </div> : <>
        <div className="mt-6 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-900">
          Session security: <strong>{level === "aal2" ? "Second factor verified" : "One factor verified"}</strong>.
        </div>
        {active && !enrollment ? <p className="mt-5 text-sm text-slate-600">
          Your authenticator is enrolled. Enter its current six-digit code to verify this session.
        </p> : null}
        {!active && !enrollment ? <>
          <p className="mt-5 text-sm text-slate-600">
            {pending ? "An enrollment was interrupted. Restart to display a new QR code." :
              "Use Google Authenticator, Microsoft Authenticator, or another TOTP-compatible app."}
          </p>
          <button type="button" onClick={()=>void enroll()} disabled={busy}
            className="mt-5 rounded-xl bg-emerald-700 px-5 py-3 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
            {busy ? "Preparing…" : pending ? "Restart enrollment" : "Enroll authenticator"}
          </button>
        </> : null}
        {enrollment ? <div className="mt-5 space-y-3">
          <p className="text-sm text-slate-600">Scan this QR code with your authenticator app.</p>
          {enrollment.qrCode.startsWith("data:image/svg+xml") ?
            <img src={enrollment.qrCode} alt="Authenticator enrollment QR code" className="h-48 w-48 rounded-xl border border-slate-200 p-2" /> :
            <p className="text-sm text-amber-700">QR image unavailable. Enter the secret manually.</p>}
          <p className="text-xs text-slate-500">Manual setup secret (keep private):</p>
          <code className="block select-all break-all rounded-xl bg-slate-100 p-3 text-sm">{enrollment.secret}</code>
        </div> : null}
        {(active || enrollment) && level !== "aal2" ? <div className="mt-6">
          <label htmlFor="totp-code" className="block text-sm font-medium text-slate-800">Six-digit authenticator code</label>
          <input id="totp-code" type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={6}
            value={code} onChange={e=>setCode(e.target.value.replace(/\D/g,"").slice(0,6))}
            placeholder="000000" className="mt-2 w-full rounded-xl border border-slate-300 px-4 py-3 text-xl tracking-[0.3em] outline-none focus:border-emerald-600" />
          <button type="button" onClick={()=>void verify()} disabled={busy || code.length!==6}
            className="mt-3 w-full rounded-xl bg-emerald-700 px-5 py-3 font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
            {busy ? "Verifying…" : "Verify authenticator"}
          </button>
        </div> : null}
        {error ? <p role="alert" className="mt-4 text-sm text-red-700">{error}</p> : null}
        {message ? <p role="status" className="mt-4 text-sm font-medium text-emerald-700">{message}</p> : null}
      </>}
      <div className="mt-8 flex gap-5 border-t border-slate-100 pt-5 text-sm">
        <Link to="/admin" className="font-semibold text-emerald-800">Founder console</Link>
        <Link to="/dashboard" className="text-slate-500">Student dashboard</Link>
      </div>
    </section>
  </main>;
}
