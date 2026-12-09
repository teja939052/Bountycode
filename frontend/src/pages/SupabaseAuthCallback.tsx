import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useAuthStore from "../store/authStore";
import { finishAuthRedirect, syncAppProfile } from "../services/auth/supabaseClient";
import { destinationAfterLogin } from "../utils/ownerRouting";

export default function SupabaseAuthCallback() {
  const navigate = useNavigate();
  const setAuth = useAuthStore(s => s.setAuth);
  const running = useRef(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (running.current) return;
    running.current = true;
    void (async () => {
      try {
        const result = await finishAuthRedirect(window.location.search, window.location.hash);
        // Remove tokens and one-time codes from browser history immediately.
        window.history.replaceState(window.history.state, "", "/auth/callback");
        if (result.recovery) {
          navigate("/reset-password", { replace: true });
          return;
        }
        try {
          const { user, token } = await syncAppProfile();
          setAuth(user, token);
          navigate(destinationAfterLogin(user), { replace: true });
        } catch (err) {
          if ((err as Error).message === "LEGACY_CLAIM_REQUIRED") {
            navigate("/auth/link-account", { replace: true });
            return;
          }
          throw err;
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Sign-in failed. Please try again.");
      }
    })();
  }, [navigate, setAuth]);

  return <main className="min-h-screen bg-white flex items-center justify-center p-6">
    <section className="max-w-md w-full rounded-2xl border border-emerald-100 p-8 shadow-xl text-center">
      <h1 className="text-2xl font-bold text-slate-900">Signing in to BountyCode</h1>
      {error ? <>
        <p role="alert" className="mt-4 text-red-700">{error}</p>
        <Link className="mt-6 inline-block text-emerald-700 underline" to="/login">Back to sign in</Link>
      </> : <>
        <div aria-label="Connecting account" className="mx-auto mt-6 h-9 w-9 animate-spin rounded-full border-4 border-green-200 border-t-green-700" />
        <p className="mt-4 text-slate-600">Checking your secure session…</p>
      </>}
    </section>
  </main>;
}
