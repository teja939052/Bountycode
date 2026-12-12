import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import useAuthStore from "../../store/authStore";
import {
  isSupabaseGoogle, hasSupabaseSession, signInWithGoogleIdToken,
  syncAppProfile, signOutSupabase,
} from "../../services/auth/supabaseClient";
import { destinationAfterLogin } from "../../utils/ownerRouting";

type GoogleIdentity = {
  initialize: (options: {
    client_id: string; nonce: string; auto_select: boolean;
    cancel_on_tap_outside: boolean; use_fedcm_for_prompt: boolean;
    callback: (response: { credential?: string }) => void;
  }) => void;
  prompt: () => void;
  cancel: () => void;
};

const clientId = (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();
const enabled = isSupabaseGoogle &&
  import.meta.env.VITE_GOOGLE_AUTH_ENABLED === "true" &&
  clientId.endsWith(".apps.googleusercontent.com");

function identity(): GoogleIdentity | undefined {
  return (window as Window & { google?: { accounts?: { id?: GoogleIdentity } } }).google?.accounts?.id;
}

let loadingScript: Promise<GoogleIdentity> | undefined;
function loadIdentity(): Promise<GoogleIdentity> {
  const existing = identity();
  if (existing) return Promise.resolve(existing);
  if (loadingScript) return loadingScript;
  loadingScript = new Promise<GoogleIdentity>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = "https://accounts.google.com/gsi/client";
    script.async = true;
    const fail = () => { window.clearTimeout(timeout); script.remove(); reject(new Error("Google sign-in unavailable")); };
    const timeout = window.setTimeout(fail, 10000);
    script.onload = () => {
      window.clearTimeout(timeout);
      const gis = identity();
      if (gis) resolve(gis);
      else fail();
    };
    script.onerror = fail;
    document.head.appendChild(script);
  }).catch(error => { loadingScript = undefined; throw error; });
  return loadingScript;
}

export default function GoogleOneTap() {
  const user = useAuthStore(s => s.user);
  const loading = useAuthStore(s => s.loading);
  const navigate = useNavigate();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (!enabled || loading || user || hasSupabaseSession() || !window.isSecureContext) return;
    let active = true, handled = false;
    let gis: GoogleIdentity | undefined;
    const abort = new AbortController();

    void (async () => {
      const bytes = crypto.getRandomValues(new Uint8Array(32));
      const nonce = Array.from(bytes, b => b.toString(16).padStart(2, "0")).join("");
      const hash = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(nonce));
      const hashedNonce = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("");
      gis = await loadIdentity();
      if (!active || useAuthStore.getState().user || hasSupabaseSession()) return;
      gis.initialize({
        client_id: clientId,
        nonce: hashedNonce,
        auto_select: false,
        cancel_on_tap_outside: true,
        use_fedcm_for_prompt: true,
        callback: ({ credential }) => {
          if (!active || handled || !credential || useAuthStore.getState().user || hasSupabaseSession()) return;
          handled = true;
          void (async () => {
            let exchanged = false;
            try {
              await signInWithGoogleIdToken(credential, nonce, abort.signal);
              exchanged = true;
              const result = await syncAppProfile();
              if (!active) {
                await signOutSupabase();
                return;
              }
              useAuthStore.getState().setAuth(result.user, result.token);
              navigate(destinationAfterLogin(result.user), { replace: true });
            } catch (error) {
              if (active && exchanged && error instanceof Error && error.message === "LEGACY_CLAIM_REQUIRED") {
                navigate("/auth/link-account", { replace: true });
                return;
              }
              if (exchanged) await signOutSupabase();
              if (active) setFailed(true);
            }
          })();
        },
      });
      gis.prompt();
    })().catch(() => { /* Normal sign-in remains available if Google is blocked. */ });

    return () => {
      active = false;
      abort.abort();
      if (!handled) gis?.cancel();
    };
  }, [loading, user, navigate]);

  return failed && !user ? (
    <div className="bs-bound" role="status">
      Google sign-in did not complete. <Link to="/login" style={{ textDecoration: "underline" }}>Try normal sign-in</Link>.
    </div>
  ) : null;
}
