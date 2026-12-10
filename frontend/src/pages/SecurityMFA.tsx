import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import {
  enrollTotpFactor, hasSupabaseSession, isSupabaseGoogle, listTotpFactors,
  removeUnverifiedTotpFactor, sessionMfaLevelForDisplay, verifyTotpFactor,
  type MfaFactor,
} from "../services/auth/supabaseClient";

/**
 * Self-service TOTP enrollment using Supabase GoTrue.
 * Never submit a setup secret or a six-digit OTP to BountyCode's FastAPI.
 * Only signed AAL2 tokens may authorize privileged actions on the server.
 */
export default function SecurityMFA() {
  const [factors, setFactors] = useState<MfaFactor[]>([]);
  const [enrollment, setEnrollment] = useState<{ id: string; qrCode: string; secret: string } | null>(null);
  const [revealManualKey, setRevealManualKey] = useState(false);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [qrFailed, setQrFailed] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [level, setLevel] = useState(sessionMfaLevelForDisplay());

  const active = useMemo(() => factors.find(factor => factor.status === "verified"), [factors]);
  const pending = useMemo(() => factors.find(factor => factor.status === "unverified"), [factors]);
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

  async function restartEnrollment() {
    setBusy(true);
    setError("");
    setMessage("");
    setCode("");
    setRevealManualKey(false);
    setQrFailed(false);
    // Immediately hide the old setup secret, even if revocation fails.
    const oldFactorId = enrollment?.id || pending?.id;
    setEnrollment(null);
    try {
      if (active) throw new Error("An authenticator is already verified for this account.");
      // Never reuse a TOTP key that was disclosed or whose QR was inaccessible.
      if (oldFactorId) await removeUnverifiedTotpFactor(oldFactorId);
      const fresh = await enrollTotpFactor();
      setEnrollment(fresh);
      setMessage("A new setup key has been generated. Add this new entry to your authenticator app.");
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not restart authenticator enrollment");
      await refresh().catch(() => {});
    } finally {
      setBusy(false);
    }
  }

  async function verify() {
    const factorId = enrollment?.id || active?.id;
    if (!factorId) {
      setError("Start a new authenticator setup first.");
      return;
    }
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await verifyTotpFactor(factorId, code);
      setCode("");
      setEnrollment(null);
      setRevealManualKey(false);
      setLevel(sessionMfaLevelForDisplay());
      await refresh();
      setMessage("Authenticator verified. Your current Supabase session now has two-factor authentication.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code verification failed");
    } finally {
      setBusy(false);
    }
  }

  return <main className="min-h-screen bg-[#fafcfb] px-4 py-12 text-slate-900">
    <section className="mx-auto max-w-xl rounded-3xl border border-emerald-100 bg-white p-6 shadow-sm sm:p-9">
      <div className="text-xs font-bold uppercase tracking-[0.18em] text-emerald-700">Account protection</div>
      <h1 className="mt-3 text-3xl font-semibold">Authenticator verification</h1>
      <p className="mt-3 text-sm leading-relaxed text-slate-600">
        Add a second factor to your BountyCode account. You will need an authenticator app
        on your phone, such as Google Authenticator or Microsoft Authenticator.
      </p>

      {!supported ? <div className="mt-6 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-slate-700">
        Sign in using your Supabase Google account to set up an authenticator.
        <div className="mt-4"><Link className="font-semibold text-emerald-800 underline" to="/login">Sign in</Link></div>
      </div> : <>
        <div className="mt-6 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-900">
          Session security: <strong>{level === "aal2" ? "Two factors verified" : "One factor verified"}</strong>
        </div>

        {pending && !enrollment && !active ? <p role="note" className="mt-5 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          An unfinished setup exists. Its old setup key cannot be displayed again.
          Start over to revoke it and generate a fresh QR code.
        </p> : null}

        {!active && !enrollment ? <div className="mt-6">
          <p className="text-sm leading-relaxed text-slate-600">
            Begin by scanning a newly generated QR code in your authenticator app.
            If you previously shared a QR code or setup key, do not reuse it.
          </p>
          <button type="button" onClick={() => void restartEnrollment()} disabled={busy}
            className="mt-4 rounded-xl bg-emerald-700 px-5 py-3 text-sm font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
            {busy ? "Preparing…" : pending ? "Discard old setup and start fresh" : "Generate authenticator QR"}
          </button>
        </div> : null}

        {enrollment ? <div className="mt-6 space-y-4">
          <div>
            <h2 className="text-lg font-semibold">1. Add BountyCode to your authenticator</h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Open the authenticator app on your phone, choose <strong>Add account</strong>,
              and scan this QR. Keep the setup key and QR private.
            </p>
          </div>
          {enrollment.qrCode && !qrFailed ?
            <img src={enrollment.qrCode} alt="New BountyCode authenticator setup QR code"
              onError={() => setQrFailed(true)}
              className="mx-auto h-56 w-56 rounded-xl border border-slate-200 bg-white p-3" /> :
            <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-900">
              QR display failed. You can enter the new setup key manually or regenerate a QR.
            </p>}
          <div className="rounded-xl border border-slate-200 p-4">
            <button type="button" onClick={() => setRevealManualKey(visible => !visible)}
              aria-expanded={revealManualKey}
              className="text-sm font-semibold text-emerald-800 underline">
              {revealManualKey ? "Hide manual setup key" : "Cannot scan? Show manual setup key"}
            </button>
            {revealManualKey ? <>
              <p className="mt-3 text-xs text-slate-600">
                In the authenticator app choose <strong>Enter setup key</strong>,
                account name <strong>BountyCode</strong>, and type <strong>Time based</strong>.
                This long key is NOT the six-digit code to enter below.
              </p>
              <code className="mt-2 block select-all break-all rounded-xl bg-slate-100 p-3 text-sm">
                {enrollment.secret}
              </code>
            </> : null}
          </div>
          <button type="button" onClick={() => void restartEnrollment()} disabled={busy}
            className="rounded-xl border border-amber-300 px-4 py-2.5 text-sm font-semibold text-amber-900 hover:bg-amber-50 disabled:opacity-50">
            {busy ? "Restarting…" : "Discard this setup and generate another QR"}
          </button>
        </div> : null}

        {active && !enrollment ? <p className="mt-5 text-sm text-slate-600">
          An authenticator is already enrolled. If this session is not yet at two-factor security,
          enter the <strong>current six-digit code</strong> from your existing BountyCode
          authenticator entry.
        </p> : null}

        {(active || enrollment) && level !== "aal2" ? <div className="mt-7">
          <h2 className="text-lg font-semibold">{enrollment ? "2." : ""} Verify your six-digit code</h2>
          <p className="mt-2 text-sm leading-relaxed text-slate-600">
            Your phone's authenticator app generates a new six-digit number about every 30 seconds.
            Enter that number here. It is <strong>not</strong> your Google password or setup key.
          </p>
          <label htmlFor="totp-code" className="mt-4 block text-sm font-medium text-slate-800">
            Authenticator's current six-digit code
          </label>
          <input id="totp-code" type="text" inputMode="numeric" autoComplete="one-time-code" maxLength={6}
            value={code} onChange={e => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            placeholder="000000"
            className="mt-2 w-full rounded-xl border border-slate-300 px-4 py-3 text-xl tracking-[0.3em] outline-none focus:border-emerald-600" />
          <button type="button" onClick={() => void verify()} disabled={busy || code.length !== 6}
            className="mt-3 w-full rounded-xl bg-emerald-700 px-5 py-3 font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
            {busy ? "Verifying…" : "Verify six-digit code"}
          </button>
        </div> : null}

        {level === "aal2" ? <p className="mt-6 rounded-xl border border-emerald-100 p-4 text-sm text-emerald-800">
          Two-factor authentication is verified for this session.
        </p> : null}

        {error ? <p role="alert" className="mt-5 rounded-xl border border-red-100 bg-red-50 p-3 text-sm text-red-800">{error}</p> : null}
        {message ? <p role="status" className="mt-5 rounded-xl bg-emerald-50 p-3 text-sm font-medium text-emerald-700">{message}</p> : null}
      </>}
      <div className="mt-8 flex flex-wrap gap-5 border-t border-slate-100 pt-5 text-sm">
        <Link to="/admin" className="font-semibold text-emerald-800">Founder console</Link>
        <Link to="/dashboard" className="text-slate-500">Student dashboard</Link>
      </div>
    </section>
  </main>;
}
