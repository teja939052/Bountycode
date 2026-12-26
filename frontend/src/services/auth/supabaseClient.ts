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
let refreshPending: {epoch:number;promise:Promise<SupabaseSession | null>} | null = null;
let sessionEpoch=0;
export function getSupabaseSessionEpoch(){return sessionEpoch;}
function advanceSession(){sessionEpoch++;refreshPending=null;}
if(typeof window!=="undefined")window.addEventListener("storage",event=>{
  if(!isSupabaseGoogle||(event.key!==storageKey&&event.key!==null))return;
  cached=null;advanceSession();
  window.dispatchEvent(new CustomEvent("bounty-auth-session",{detail:{identityChanged:true,signedOut:!event.newValue}}));
});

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
    if (typeof session.access_token!=="string"||!session.access_token||typeof session.refresh_token!=="string"||!session.refresh_token||!Number.isFinite(session.expires_at)) return null;
    cached = session;
    return session;
  } catch { return null; }
}

function saveSession(value: Record<string, unknown> | null, notify = true, rotation = false) {
  if(!rotation)advanceSession();
  const access_token = typeof value?.access_token === "string" ? value.access_token : "";
  const refresh_token = typeof value?.refresh_token === "string" ? value.refresh_token : "";
  const expires_in = Number(value?.expires_in ?? 3600);
  const expiry = Number(value?.expires_at ?? (Math.floor(Date.now() / 1000) + expires_in));
  cached = access_token && refresh_token && Number.isFinite(expiry)
    ? { access_token, refresh_token, expires_at: expiry, token_type: "bearer" }
    : null;
  try {
    if (cached) localStorage.setItem(storageKey, JSON.stringify(cached));
    else localStorage.removeItem(storageKey);
  } catch { /* private browsing may disallow persistence */ }
  if (notify) window.dispatchEvent(new CustomEvent("bounty-auth-session",{detail:{identityChanged:!rotation,signedOut:!cached}}));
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
  const controller=new AbortController(),caller=init.signal;
  const cancel=()=>controller.abort();
  if(caller?.aborted)cancel();else caller?.addEventListener("abort",cancel,{once:true});
  const timer=setTimeout(cancel,20000);
  try{
    let response:Response;
    try{
      response=await fetch(`${authBase}${path}`,{...init,signal:controller.signal,
        headers:{...headers(token),...(init.headers as Record<string,string>||{})},cache:"no-store"});
    }catch{
      throw Error(caller?.aborted?"Authentication was cancelled":"Authentication service unavailable. Please retry.");
    }
    const body=await response.json().catch(()=>({}));
    if(!response.ok){
      const error=new Error(body.msg||body.error_description||body.message||body.error||"Authentication failed") as Error&{status?:number};
      error.status=response.status;throw error;
    }
    return body;
  }finally{clearTimeout(timer);caller?.removeEventListener("abort",cancel);}
}

export async function getSupabaseAccessToken(forceRefresh = false): Promise<string | null> {
  if (!isSupabaseGoogle) return null;
  const session = readSession();
  if (!session) return null;
  if (!forceRefresh && session.expires_at > Date.now() / 1000 + 60) return session.access_token;
  const epoch=sessionEpoch;
  if (refreshPending?.epoch!==epoch) {
    const promise=authRequest("/token?grant_type=refresh_token", {
      method:"POST", body:JSON.stringify({refresh_token:session.refresh_token}),
    }).then(data=>{
      if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
      if(typeof data.access_token!=="string"||!data.access_token||typeof data.refresh_token!=="string"||!data.refresh_token)
        throw Error("Invalid refreshed session");
      saveSession(data,true,true);
      return cached;
    }).catch(error=>{
      if(epoch===sessionEpoch&&session.expires_at<=Date.now()/1000&&
         (error as {status?:number})?.status===400)saveSession(null);
      throw error;
    }).finally(()=>{if(refreshPending?.promise===promise)refreshPending=null;});
    refreshPending={epoch,promise};
  }
  const result=await refreshPending.promise;
  if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
  return result?.access_token||null;
}

/** GIS returns a Google ID token; GoTrue verifies the signature, audience and nonce. */
export async function signInWithGoogleIdToken(idToken: string, nonce: string, signal?: AbortSignal): Promise<void> {
  if (!idToken || !nonce) throw new Error("Google sign-in is incomplete");
  const epoch=sessionEpoch;
  const data = await authRequest("/token?grant_type=id_token", {
    method: "POST", body: JSON.stringify({ provider: "google", id_token: idToken, nonce }), signal,
  });
  if (signal?.aborted) throw new Error("Google sign-in was cancelled");
  if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
  if (typeof data.access_token !== "string" || !data.access_token ||
      typeof data.refresh_token !== "string" || !data.refresh_token) {
    throw new Error("Google sign-in did not return a session");
  }
  // The caller synchronizes the application profile before publishing auth state.
  saveSession(data, false);
}

export async function signInWithPassword(email: string, password: string): Promise<string> {
  const epoch=sessionEpoch;
  const data = await authRequest("/token?grant_type=password", {
    method: "POST", body: JSON.stringify({ email, password }),
  });
  if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
  saveSession(data);
  return data.access_token;
}

export async function signUpWithPassword(email: string, password: string, name: string) {
  const epoch=sessionEpoch;
  const redirectTo = encodeURIComponent(`${window.location.origin}/auth/callback`);
  const data = await authRequest(`/signup?redirect_to=${redirectTo}`, {
    method: "POST",
    body: JSON.stringify({ email, password, data: { full_name: name } }),
  });
  if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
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

let lastWarmAttempt = -Infinity;
/** One request on real sign-in intent, never a periodic keepalive. */
export function prepareAuthBackend() {
  if (Date.now() - lastWarmAttempt < 30000) return;
  lastWarmAttempt = Date.now();
  void fetch(`${import.meta.env.VITE_API_URL || ""}/api/v1/health/live`, {
    headers: { Accept: "application/json" }, cache: "no-store",
    // Navigation to Google must not cancel the wake-up. Never forward a callback URL.
    redirect: "error", credentials: "omit", keepalive: true, referrerPolicy: "no-referrer",
  }).then(response => { void response.body?.cancel().catch(() => {}); }).catch(() => {});
}

export async function beginGoogleLogin() {
  assertConfigured();
  prepareAuthBackend();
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
  const epoch=sessionEpoch;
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
    if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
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
    if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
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
  const token=readSession()?.access_token;
  saveSession(null);
  if(token)await authRequest("/logout",{method:"POST"},token).catch(()=>{});
}

type SyncedProfile = { user: import("../api/types").AuthUser; token: string };
let profilePending: { token: string; promise: Promise<SyncedProfile> } | undefined;
const transientProfileStatuses = new Set([408, 425, 502, 503, 504]);

async function requestAppProfile(token: string, restore=false, deadline=Date.now()+75000): Promise<SyncedProfile> {
  let attempt = 0;
  while (Date.now() < deadline) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), Math.min(deadline - Date.now(), 20000));
    try {
      const response = await fetch(`${import.meta.env.VITE_API_URL || ""}/api/v1/auth/supabase/session`, {
        method: restore?"GET":"POST", headers: { Authorization: `Bearer ${token}`, Accept: "application/json" },
        cache: "no-store", redirect: "error", referrerPolicy: "no-referrer", signal: controller.signal,
      });
      const contentType = response.headers?.get("content-type") || "";
      if (!transientProfileStatuses.has(response.status) && !/text\/html|application\/xhtml\+xml/i.test(contentType)) {
        const body = await response.json().catch(() => ({}));
        if (!response.ok) {
          const message = typeof body.detail === "string" ? body.detail
            : typeof body.error?.message === "string" ? body.error.message
            : typeof body.message === "string" ? body.message : "Account setup failed";
          // FastAPI wraps HTTPException.detail in error.message in production.
          if(restore&&(response.status===404||response.status===405||(response.status===409&&message==="ACCOUNT_SETUP_REQUIRED"))){
            if(readSession()?.access_token!==token)throw Error("Session changed. Please sign in again.");
            return requestAppProfile(token,false,deadline);
          }
          const error = new Error(message) as Error & { status?: number };
          error.status = response.status;
          throw error;
        }
        if (!body.user || typeof body.user.id !== "string") throw new Error("Account setup returned an invalid profile");
        if (readSession()?.access_token !== token) throw new Error("Session changed. Please sign in again.");
        return { user: body.user, token };
      }
      void response.body?.cancel().catch(() => {});
    } catch (error) {
      if (!(error instanceof TypeError) && !(error instanceof Error && error.name === "AbortError")) throw error;
    } finally {
      clearTimeout(timeout);
    }
    if (readSession()?.access_token !== token) throw new Error("Session changed. Please sign in again.");
    const delay = Math.min(1000 * 2 ** Math.min(attempt++, 2), Math.max(0, deadline - Date.now()));
    if (delay <= 0) break;
    await new Promise<void>(resolve => setTimeout(resolve, delay));
  }
  throw new Error("BountyCode is taking longer than usual to start. Your sign-in is saved. Please retry.");
}

export async function syncAppProfile(restore=false): Promise<SyncedProfile> {
  const token = await getSupabaseAccessToken();
  if (!token) throw new Error("Session expired");
  if (profilePending?.token === token) return profilePending.promise;
  const promise = requestAppProfile(token,restore);
  profilePending = { token, promise };
  try { return await promise; }
  finally { if (profilePending?.promise === promise) profilePending = undefined; }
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

/** TOTP second factor for any Supabase-authenticated BountyCode account.
 *  This is deliberately a thin GoTrue client; FastAPI independently checks
 *  signed aal2 claims before granting privileged actions when enabled.
 */
export interface MfaFactor {
  id: string;
  factor_type?: string;
  type?: string;
  status: string;
  friendly_name?: string;
}

function validateFactorId(factorId: string) {
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(factorId))
    throw new Error("Invalid security factor");
}

async function mfaToken(): Promise<string> {
  const token = await getSupabaseAccessToken();
  if (!token) throw new Error("Sign in with Supabase or Google to manage MFA.");
  return token;
}

export async function listTotpFactors(): Promise<MfaFactor[]> {
  const token = await mfaToken();
  // GoTrue does NOT expose GET /factors (405). The signed-in user's
  // /auth/v1/user response contains their factors, including unfinished ones.
  // Do not use privileged /admin/users/{id}/factors or a service-role key.
  const user = await authRequest("/user", { method: "GET" }, token);
  if (typeof user.id !== "string") throw new Error("Could not verify your Supabase account");
  const factors: unknown[] = Array.isArray(user.factors) ? user.factors : [];
  return factors.filter((item): item is MfaFactor => {
    if (!item || typeof item !== "object") return false;
    const factor = item as Partial<MfaFactor>;
    return typeof factor.id === "string" && (factor.factor_type === "totp" || factor.type === "totp");
  });
}

/**
 * GoTrue returns TOTP QR images as SVG markup, not necessarily a data URL.
 * An img needs a src URL. Encoding the raw SVG as an image data URL keeps
 * the secret entirely within the browser (no QR generator / external API).
 *
 * Never inject GoTrue's SVG into DOM markup with innerHTML.
 */
export function totpQrImageUrl(qr: string): string | null {
  if (typeof qr !== "string" || qr.length > 200_000) return null;
  const value = qr.trim();
  if (/^data:image\/svg\+xml(?:;[^,]*)?,/i.test(value)) return value;
  if (!/^(?:<\?xml[^>]*>\s*)?<svg(?:\s|>)/i.test(value) ||
      !/<\/svg\s*>\s*$/i.test(value)) return null;
  return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(value);
}

/** Generic GoTrue verification messages aren't useful without next steps. */
function mfaVerificationError(error: unknown): Error {
  const detail = error instanceof Error ? error.message : "";
  if (/authentication failed|invalid (?:otp|totp|code)|invalid.*verification code|code.*(?:invalid|expired)/i.test(detail)) {
    return new Error(
      "That six-digit code was not accepted. Use the code from the NEW BountyCode entry in your authenticator, " +
      "check that your phone's date and time are automatic, and try the next code before it expires."
    );
  }
  return error instanceof Error ? error : new Error("Authenticator verification failed. Please try again.");
}

export async function enrollTotpFactor(): Promise<{ id: string; qrCode: string; secret: string }> {
  const token = await mfaToken();
  const data = await authRequest("/factors", {
    method: "POST", body: JSON.stringify({
      factor_type: "totp", friendly_name: "BountyCode authenticator",
    }),
  }, token);
  if (typeof data.id !== "string" || typeof data.totp?.qr_code !== "string" ||
      typeof data.totp?.secret !== "string")
    throw new Error("The authenticator enrollment response was incomplete.");
  validateFactorId(data.id);
  return {
    id: data.id, qrCode: totpQrImageUrl(data.totp.qr_code) || "",
    secret: data.totp.secret,
  };
}

export async function verifyTotpFactor(factorId: string, code: string): Promise<void> {
  const epoch=sessionEpoch;
  validateFactorId(factorId);
  if (!/^\d{6}$/.test(code.trim())) throw new Error("Enter the six-digit authenticator code.");
  const token = await mfaToken();
  let challenge: Record<string, unknown>;
  try {
    challenge = await authRequest(`/factors/${factorId}/challenge`, {
      method: "POST", body: JSON.stringify({}),
    }, token);
  } catch (error) {
    const detail = error instanceof Error ? error.message : "";
    if (/authentication failed|unauthoriz|invalid.*(?:session|token|jwt)/i.test(detail)) {
      throw new Error("Supabase could not start verification for this session. Sign in again with Google, then restart the authenticator setup if needed.");
    }
    throw error;
  }
  if (typeof challenge.id !== "string") throw new Error("MFA challenge could not be created");
  let verified: Record<string, unknown>;
  try {
    verified = await authRequest(`/factors/${factorId}/verify`, {
      method: "POST",
      body: JSON.stringify({ challenge_id: challenge.id, code: code.trim() }),
    }, token);
  } catch (error) {
    throw mfaVerificationError(error);
  }
  if (typeof verified.access_token !== "string" ||
      typeof verified.refresh_token !== "string")
    throw new Error("MFA succeeded but did not return a complete new session");
  if(epoch!==sessionEpoch)throw Error("Session changed. Please sign in again.");
  saveSession(verified);
}

export async function removeUnverifiedTotpFactor(factorId: string): Promise<void> {
  validateFactorId(factorId);
  const factors = await listTotpFactors();
  const factor = factors.find(item => item.id === factorId);
  if (!factor || factor.status !== "unverified")
    throw new Error("Only interrupted, unverified enrollments can be cleared here.");
  await authRequest(`/factors/${factorId}`, { method: "DELETE" }, await mfaToken());
}

export function sessionMfaLevelForDisplay(): "aal1" | "aal2" | null {
  // UI convenience ONLY. Never authorize with an unverified decoded JWT.
  const token = readSession()?.access_token;
  if (!token) return null;
  try {
    const payload = token.split(".")[1];
    if (!payload) return null;
    const json = JSON.parse(atob(payload.replace(/-/g, "+").replace(/_/g, "/")));
    return json.aal === "aal2" ? "aal2" : "aal1";
  } catch { return null; }
}

if (typeof window !== "undefined") {
  window.addEventListener("storage", event => {
    if (event.key !== storageKey) return;
    cached = null;
    window.dispatchEvent(new CustomEvent("bounty-auth-session"));
  });
}
