import { useEffect, useRef, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import useAuthStore from "../store/authStore";
import { finishAuthRedirect, hasSupabaseSession, prepareAuthBackend, syncAppProfile } from "../services/auth/supabaseClient";
import { destinationAfterLogin } from "../utils/ownerRouting";

export default function SupabaseAuthCallback() {
  const navigate = useNavigate();
  const location = useLocation();
  const setAuth = useAuthStore(s => s.setAuth);
  const running = useRef(false);
  const [error, setError] = useState("");
  const [verified, setVerified] = useState(false);
  const [slow, setSlow] = useState(false);
  const [retry, setRetry] = useState(0);
  const mounted = useRef(false);
  const exchanged = useRef(!location.search && !location.hash && hasSupabaseSession() &&
    (location.state?.oneTap === true || window.history.state?.bcProfilePending === true));

  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; };
  }, []);

  useEffect(() => {
    if (running.current) return;
    running.current = true;
    void (async () => {
      try {
        setError("");
        setSlow(false);
        if (!exchanged.current) {
          prepareAuthBackend();
          const result = await finishAuthRedirect(window.location.search, window.location.hash);
          if (!mounted.current) return;
          // Reload during a cold start resumes profile lookup without reusing a PKCE code.
          window.history.replaceState({...window.history.state, bcProfilePending: !result.recovery}, "", "/auth/callback");
          if (result.recovery) {
            navigate("/reset-password", { replace: true });
            return;
          }
          exchanged.current = true;
        }
        setVerified(true);
        try {
          const { user, token } = await syncAppProfile(true);
          if (!mounted.current) return;
          setAuth(user, token);
          navigate(destinationAfterLogin(user), { replace: true });
        } catch (err) {
          if (!mounted.current) return;
          if ((err as Error).message === "LEGACY_CLAIM_REQUIRED") {
            navigate("/auth/link-account", { replace: true });
            return;
          }
          throw err;
        }
      } catch (err) {
        if (mounted.current) setError(err instanceof Error ? err.message : "Sign-in failed. Please try again.");
      } finally { running.current = false; }
    })();
  }, [navigate, setAuth, retry]);

  useEffect(() => {
    if (!verified || error) return;
    const timer = setTimeout(() => setSlow(true), 3500);
    return () => clearTimeout(timer);
  }, [verified, error, retry]);

  return <main className="min-h-screen bg-white flex items-center justify-center p-6">
    <section className="max-w-md w-full rounded-2xl border border-emerald-100 p-8 shadow-xl text-center">
      <img src="/bountycode-knot.png" alt="" width={56} height={52} className="mx-auto mb-5"/>
      <h1 className="text-2xl font-bold text-slate-900">Signing in to BountyCode</h1>
      {verified && <p className="mt-3 text-sm font-medium text-emerald-800">Your sign-in is verified</p>}
      {error ? <>
        <p role="alert" className="mt-4 text-red-700">{error}</p>
        {verified && <button type="button" className="mt-5 block mx-auto rounded-lg bg-emerald-800 px-4 py-3 text-white" onClick={()=>setRetry(n=>n+1)}>Retry connecting</button>}
        <Link className="mt-6 inline-block text-emerald-700 underline" to="/login">Back to sign in</Link>
      </> : <>
        <div aria-label="Connecting account" className="mx-auto mt-6 h-9 w-9 animate-spin motion-reduce:animate-none rounded-full border-4 border-green-200 border-t-green-700" />
        <p role="status" className="mt-4 text-slate-600">{!verified ? "Checking your secure session…" : slow ? "Your sign-in is saved. We’ll keep trying to open your workspace. You can refresh this page without signing in again." : "Opening your learning workspace…"}</p>
        {slow && <Link className="mt-5 inline-block text-emerald-800 underline" to="/compiler" target="_blank" rel="noopener noreferrer">Open the compiler in a new tab while you wait</Link>}
      </>}
    </section>
  </main>;
}
