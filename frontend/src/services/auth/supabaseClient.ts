/**
 * Minimal, typed GoTrue REST client for BountyCode's Vite SPA.
 * Uses the hosted Supabase Auth endpoints directly, so adding Auth does not
 * require changing the existing npm dependency lockfile.
 *
 * No privileged key is ever accepted here. Only the publishable key belongs in
 * a browser bundle. All authorization is performed in FastAPI.
 */
export const isSupabaseAuth = import.meta.env.VITE_AUTH_PROVIDER === "supabase";
/** Google can use Supabase independently while existing password users migrate. */
export const isSupabaseGoogle = isSupabaseAuth || import.meta.env.VITE_GOOGLE_AUTH_PROVIDER === "supabase";
const base = (import.meta.env.VITE_SUPABASE_URL || "").replace(/\/$/, "");
const apiKey = import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY || "";
const storageKey = "bc:supabase-session:v1";
const verifierKey = "bc:supabase-pkce";
const authBase = `${base}/auth/v1`;

export interface SupabaseSession {
  access_token: string;
  refresh_token: string;
  expires_at: number;
  token_type?: string;
}

let cached: SupabaseSession | null = null;
let refreshPending: Promise<SupabaseSession | null> | null = null;

function assertConfigured() {
  if (!isSupabaseGoogle || !(base.startsWith("https://") || base.startsWith("http://localhost")) || !apiKey) {
    throw new Error("Supabase authentication configuration is missing");
  }
}

function readSession(): SupabaseSession | null {
  if (cached) return cached;
  try {
    const value = localStorage.getItem(storageKey);
    if (!value) return null;
    const session = JSON.parse(value) as SupabaseSession;
    if (!session.access_token || !session.refresh_token) return null;
    cached = session;
    return session;
  } catch { return null; }
}

function saveSession(value: Record<string, unknown> | null) {
  const access_token = typeof value?.access_token === "string" ? value.access_token : "";
  const refresh_token = typeof value?.refresh_token === "string" ? value.refresh_token : "";
  const expires_in = Number(value?.expires_in ?? 3600);
  const expiry = Number(value?.expires_at ?? (Math.floor(Date.now() / 1000) + expires_in));
  cached = access_token && refresh_token
    ? { access_token, refresh_token, expires_at: expiry, token_type: "bearer" }
    : null;
  try {
    if (cached) localStorage.setItem(storageKey, JSON.stringify(cached));
    else localStorage.removeItem(storageKey);
  } catch { /* private browsing may disallow persistence */ }
  window.dispatchEvent(new CustomEvent("bounty-auth-session"));
}

export function clearSupabaseSession() { saveSession(null); }

/** True only when a browser has an active Supabase session (not a legacy cookie). */
export function hasSupabaseSession() { return isSupabaseGoogle && readSession() !== null; }

function headers(accessToken?: string) {
  return {
    "Content-Type": "application/json",
    apikey: apiKey,
    ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
  };
}

async function authRequest(path: string, init: RequestInit = {}, token?: string) {
  assertConfigured();
  let response: Response;
  try {
    response = await fetch(`${authBase}${path}`, {
      ...init,
      headers: { ...headers(token), ...(init.headers as Record<string, string> || {}) },
      cache: "no-store",
    });
  } catch {
    throw new Error("Authentication service unavailable. Please retry.");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(body.msg || body.error_description || body.message || body.error || "Authentication failed");
  }
  return body;
}

export async function getSupabaseAccessToken(forceRefresh = false): Promise<string | null> {
  if (!isSupabaseGoogle) return null;
  const session = readSession();
  if (!session) return null;
  if (!forceRefresh && session.expires_at > Date.now() / 1000 + 60) return session.access_token;
  if (!refreshPending) {
    refreshPending = authRequest("/token?grant_type=refresh_token", {
      method: "POST",
      body: JSON.stringify({ refresh_token: session.refresh_token }),
    }).then(data => {
      saveSession(data);
      return cached;
    }).catch(error => {
      // An intermittent outage must not erase a still-valid access token.
      if (session.expires_at <= Date.now() / 1000) saveSession(null);
      throw error;
    }).finally(() => { refreshPending = null; });
  }
  return (await refreshPending)?.access_token || null;
}

export async function signInWithPassword(email: string, password: string): Promise<string> {
  const data = await authRequest("/token?grant_type=password", {
    method: "POST", body: JSON.stringify({ email, password }),
  });
  saveSession(data);
  return data.access_token;
}

export async function signUpWithPassword(email: string, password: string, name: string) {
  const redirectTo = encodeURIComponent(`${window.location.origin}/auth/callback`);
  const data = await authRequest(`/signup?redirect_to=${redirectTo}`, {
    method: "POST",
    body: JSON.stringify({ email, password, data: { full_name: name } }),
  });
  // Email confirmation: GoTrue returns a user without a session.
  if (data.access_token && data.refresh_token) {
    saveSession(data);
    return { hasSession: true };
  }
  if (data.session?.access_token) {
    saveSession(data.session);
    return { hasSession: true };
  }
  return { hasSession: false };
}

function base64Url(bytes: Uint8Array) {
  let text = "";
  for (let i = 0; i < bytes.length; i++) text += String.fromCharCode(bytes[i]);
  return btoa(text).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export async function beginGoogleLogin() {
  assertConfigured();
  const random = new Uint8Array(48);
  crypto.getRandomValues(random);
  const verifier = base64Url(random);
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier));
  const challenge = base64Url(new Uint8Array(digest));
  sessionStorage.setItem(verifierKey, verifier);
  window.location.assign(buildGoogleAuthorizeUrl(challenge));
}

/**
 * The Google Cloud authorized redirect URI is the *Supabase-owned* callback:
 * https://sybbglsolcaczclwtrao.supabase.co/auth/v1/callback
 *
 * This redirect_to parameter is different: it is the *app's* final return URL
 * after Supabase exchanges the Google code. Never point it at the Supabase
 * callback; doing so would bypass our SPA session exchange handler.
 */
export function buildGoogleAuthorizeUrl(challenge: string, origin = window.location.origin) {
  assertConfigured();
  const params = new URLSearchParams({
    provider: "google",
    redirect_to: `${origin}/auth/callback`,
    code_challenge: challenge,
    code_challenge_method: "s256",
  });
  return `${authBase}/authorize?${params.toString()}`;
}

export async function finishAuthRedirect(search: string, hash: string): Promise<{ recovery: boolean }> {
  assertConfigured();
  const query = new URLSearchParams(search);
  const fragment = new URLSearchParams(hash.replace(/^#/, ""));
  if (query.get("error") || fragment.get("error")) {
    throw new Error(query.get("error_description") || fragment.get("error_description") || "Authentication was cancelled");
  }
  const code = query.get("code");
  if (code) {
    const verifier = sessionStorage.getItem(verifierKey);
    if (!verifier) throw new Error("Sign-in expired. Please start Google login again.");
    const data = await authRequest("/token?grant_type=pkce", {
      method: "POST",
      body: JSON.stringify({ auth_code: code, code_verifier: verifier }),
    });
    sessionStorage.removeItem(verifierKey);
    saveSession(data);
    return { recovery: query.get("next") === "reset-password" || query.get("type") === "invite" };
  }
  if (fragment.get("access_token") && fragment.get("refresh_token")) {
    saveSession({
      access_token: fragment.get("access_token"),
      refresh_token: fragment.get("refresh_token"),
      expires_in: Number(fragment.get("expires_in") || 3600),
    });
    return { recovery: fragment.get("type") === "recovery" || fragment.get("type") === "invite" || query.get("next") === "reset-password" };
  }
  const tokenHash = query.get("token_hash");
  const type = query.get("type");
  if (tokenHash && (type === "recovery" || type === "signup" || type === "email" || type === "invite")) {
    const data = await authRequest("/verify", {
      method: "POST", body: JSON.stringify({ token_hash: tokenHash, type }),
    });
    saveSession(data);
    return { recovery: type === "recovery" || type === "invite" };
  }
  throw new Error("The sign-in link is incomplete or has expired.");
}

/** Resend confirmation for migrated unverified legacy users (GoTrue REST). */
export async function resendSignupConfirmation(email: string) {
  const redirect = encodeURIComponent(`${window.location.origin}/auth/callback`);
  await authRequest(`/resend?redirect_to=${redirect}`, {
    method: "POST",
    body: JSON.stringify({ email: email.trim(), type: "signup" }),
  });
}

export async function sendPasswordRecovery(email: string) {
  const redirectTo = encodeURIComponent(`${window.location.origin}/auth/callback?next=reset-password`);
  await authRequest(`/recover?redirect_to=${redirectTo}`, {
    method: "POST", body: JSON.stringify({ email }),
  });
}

export async function changeSupabasePassword(newPassword: string) {
  const token = await getSupabaseAccessToken();
  if (!token) throw new Error("Your recovery link has expired. Please request a new one.");
  await authRequest("/user", { method: "PUT", body: JSON.stringify({ password: newPassword }) }, token);
}

export async function signOutSupabase() {
  const token = await getSupabaseAccessToken().catch(() => null);
  if (token) {
    await authRequest("/logout", { method: "POST" }, token).catch(() => {});
  }
  saveSession(null);
}

export async function syncAppProfile(): Promise<{ user: import("../api/types").AuthUser; token: string }> {
  const token = await getSupabaseAccessToken();
  if (!token) throw new Error("Session expired");
  const response = await fetch(`${import.meta.env.VITE_API_URL || ""}/api/v1/auth/supabase/session`, {
    method: "POST", headers: { Authorization: `Bearer ${token}` },
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = typeof body.detail === "string" ? body.detail
      : typeof body.error?.message === "string" ? body.error.message
      : typeof body.message === "string" ? body.message : "Account setup failed";
    const error = new Error(message) as Error & { status?: number };
    error.status = response.status;
    throw error;
  }
  return { user: body.user, token };
}

export async function claimLegacyProfile(password: string): Promise<{ user: import("../api/types").AuthUser; token: string }> {
  const token = await getSupabaseAccessToken();
  if (!token) throw new Error("Session expired");
  const response = await fetch(`${import.meta.env.VITE_API_URL || ""}/api/v1/auth/supabase/claim`, {
    method: "POST", headers: { ...headers(token) },
    body: JSON.stringify({ password }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof body.detail === "string" ? body.detail
      : body.error?.message || "Could not link previous account");
  }
  return { user: body.user, token };
}

if (typeof window !== "undefined") {
  window.addEventListener("storage", event => {
    if (event.key !== storageKey) return;
    cached = null;
    window.dispatchEvent(new CustomEvent("bounty-auth-session"));
  });
}
