import { getSupabaseAccessToken, isSupabaseAuth, hasSupabaseSession } from "../auth/supabaseClient";
export const API_BASE = import.meta.env.VITE_API_URL || "";

let authToken: string | null = null;

export function setAuthToken(token: string | null) {
  authToken = token;
}

export function getAuthToken(): string | null {
  return authToken;
}

export interface ApiErrorBody {
  detail?: string;
  error_explanation?: string | null;
  [key: string]: unknown;
}

export interface ApiRequestOptions extends RequestInit {
  headers?: Record<string, string>;
  skipAuthRefresh?: boolean;
  /** Total request deadline, including retries; defaults to 20s for safe reads. */
  timeoutMs?: number;
}

const MEMORY_CACHE_TTL = 60000;
const MAX_CACHE_SIZE = 200;
const memoryCache = new Map<string, { data: unknown; timestamp: number }>();
const inFlight = new Map<string, Promise<unknown>>();
let refreshPromise: Promise<void> | null = null;

async function ensureAuth() {
  if (isSupabaseAuth || hasSupabaseSession()) {
    const token = await getSupabaseAccessToken(true);
    setAuthToken(token);
    if (!token) throw new Error("Session expired");
    return;
  }
  if (refreshPromise) return refreshPromise;
  refreshPromise = fetch(`${API_BASE}/api/v1/auth/refresh`, {
    method: "POST",
    credentials: "include",
  })
    .then(async (res) => {
      if (!res.ok) throw new Error("Session expired");
      const data = await res.json().catch(() => ({}));
      if ((data as { token?: string }).token) {
        setAuthToken((data as { token: string }).token);
      }
    })
    .finally(() => { refreshPromise = null; });
  return refreshPromise;
}

export function clearApiCache() {
  memoryCache.clear();
}

function pruneCache() {
  if (memoryCache.size <= MAX_CACHE_SIZE) return;
  const now = Date.now();
  for (const [key, entry] of memoryCache.entries()) {
    if (now - entry.timestamp > MEMORY_CACHE_TTL) {
      memoryCache.delete(key);
    }
  }
  if (memoryCache.size > MAX_CACHE_SIZE) {
    const entries = Array.from(memoryCache.entries());
    entries.sort((a, b) => a[1].timestamp - b[1].timestamp);
    const toRemove = entries.slice(0, memoryCache.size - MAX_CACHE_SIZE);
    for (const [key] of toRemove) {
      memoryCache.delete(key);
    }
  }
}

export type ApiError = Error & {
  error_explanation?: string | null;
  status?: number;
  body?: string;
};

/** Flatten a FastAPI `detail` value (string, validation-error array, object) into one line. */
function normalizeDetail(detail: unknown): string | null {
  if (typeof detail === "string" && detail.trim()) return detail.trim();
  if (Array.isArray(detail)) {
    const parts = detail
      .map((item) => {
        if (typeof item === "string") return item;
        if (item && typeof item === "object") {
          const rec = item as { msg?: unknown; message?: unknown; loc?: unknown };
          const msg = typeof rec.msg === "string" ? rec.msg : typeof rec.message === "string" ? rec.message : "";
          const loc = Array.isArray(rec.loc) ? rec.loc.filter((p) => p !== "body").join(".") : "";
          if (msg) return loc ? `${loc}: ${msg}` : msg;
        }
        return "";
      })
      .filter(Boolean);
    if (parts.length) return parts.join("; ");
  }
  if (detail && typeof detail === "object") {
    try {
      return JSON.stringify(detail);
    } catch {
      return null;
    }
  }
  return null;
}

function unreachableMessage(): string {
  return API_BASE
    ? `Cannot reach the API at ${API_BASE}. Check your connection and that the server is running.`
    : "Cannot reach the API server. In local dev, make sure the backend is running on port 8000.";
}

/**
 * Turn a failed HTTP response into an ApiError with a message that actually
 * describes the failure.
 *
 * Why: the previous code fell back to the literal string "Request failed"
 * whenever the body was not JSON (proxy errors, HTML error pages, empty 500s),
 * which hid the real cause. Keep `status` on the error so callers can branch.
 */
export async function httpError(response: Response): Promise<ApiError> {
  const raw = await response.text().catch(() => "");
  let body: ApiErrorBody = {};
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === "object") body = parsed as ApiErrorBody;
    } catch {
      // Not JSON: proxy/HTML/plain-text error page, handled below.
    }
  }

  const withMessage = body as { message?: unknown; error?: unknown };
  const envelope = withMessage.error;
  const envelopeObj =
    envelope && typeof envelope === "object" ? (envelope as { message?: unknown; details?: unknown }) : null;

  // Three error shapes exist in this API:
  //   1. FastAPI native:        { "detail": "Invalid email or password" }
  //   2. App middleware:        { "success": false, "error": { "code": 401, "message": "..." } }
  //   3. Validation:            { "detail": [{ "loc": [...], "msg": "..." }] }
  const serverMessage =
    normalizeDetail(body.detail) ||
    normalizeDetail(withMessage.message) ||
    normalizeDetail(envelopeObj?.message) ||
    (typeof envelope === "string" ? normalizeDetail(envelope) : null);

  const isHtml = /^\s*<(!doctype|html|head|body)/i.test(raw);
  const snippet = raw.trim().slice(0, 160);

  let message = serverMessage;
  if (!message) {
    if (isHtml) {
      message = `The server returned an HTML page instead of API data (HTTP ${response.status}). The /api request was not routed to the backend.`;
    } else if (response.status >= 500) {
      message =
        response.status === 502 || response.status === 504
          ? `The API proxy could not reach the backend (HTTP ${response.status}).`
          : `The API failed to handle the request (HTTP ${response.status}).`;
      if (!API_BASE) message += " Check that the backend is running on port 8000.";
    } else if (snippet) {
      message = snippet;
    } else {
      message = `Request failed (HTTP ${response.status}).`;
    }
  }

  const err = new Error(message) as ApiError;
  err.error_explanation = body.error_explanation || normalizeDetail(envelopeObj?.details) || null;
  err.status = response.status;
  err.body = raw.slice(0, 2000);
  return err;
}

export async function requestBlob(endpoint: string, options: ApiRequestOptions = {}) {
  if (isSupabaseAuth || hasSupabaseSession()) setAuthToken(await getSupabaseAccessToken());
  const headers: Record<string, string> = {
    ...(options.headers || {}),
  };

  if (getAuthToken()) headers.Authorization = `Bearer ${getAuthToken()}`;
  let response: Response;
  try {
    response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
      credentials: "include",
    });
  } catch {
    const err = new Error(unreachableMessage()) as ApiError;
    err.status = 0;
    throw err;
  }

  if (response.status === 401) {
    throw new Error("Session expired");
  }

  if (!response.ok) {
    throw await httpError(response);
  }

  return response.blob();
}

function cacheKey(endpoint: string, options: ApiRequestOptions) {
  return `${options.method || "GET"}:${endpoint}:${JSON.stringify(options.body || "")}`;
}

function sleep(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function isRetryable(status: number | undefined, error: unknown) {
  if (status !== undefined && (status >= 500 || status === 408)) return true;
  if (error && (error as Error).name === "TypeError") return true;
  if (error && (error as Error).name === "AbortError") return true;
  return false;
}

function isIdempotent(method?: string) {
  return (
    !method ||
    method === "GET" ||
    method === "HEAD" ||
    method === "OPTIONS" ||
    method === "PUT" ||
    method === "DELETE"
  );
}

export async function requestWithRetry<T = any>(
  endpoint: string,
  options: ApiRequestOptions = {},
  maxRetries = 3
): Promise<T> {
  const { timeoutMs, ...requestOptions } = options;
  const method = (options.method || "GET").toUpperCase();
  const deadline = timeoutMs ?? (["GET", "HEAD", "OPTIONS"].includes(method) ? 20_000 : undefined);
  if (deadline === undefined) return performRequest<T>(endpoint, requestOptions, maxRetries);
  const controller = new AbortController();
  const caller = options.signal;
  const cancel = () => controller.abort();
  if (caller?.aborted) cancel();
  else caller?.addEventListener("abort", cancel, { once: true });
  let timedOut = false;
  const timer = setTimeout(() => { timedOut = true; controller.abort(); }, deadline);
  let rejectAbort: (() => void) | undefined;
  const aborted = new Promise<never>((_resolve, reject) => {
    rejectAbort = () => reject(new DOMException("Request aborted", "AbortError"));
    if (controller.signal.aborted) rejectAbort();
    else controller.signal.addEventListener("abort", rejectAbort, { once: true });
  });
  try {
    return await Promise.race([
      aborted,
      performRequest<T>(endpoint, { ...requestOptions, signal: controller.signal }, maxRetries),
    ]);
  } catch (error) {
    if (timedOut && !caller?.aborted) {
      const err = new Error("The API is taking longer than expected. Your connection or the server may be starting; please retry.") as ApiError;
      err.status = 408;
      throw err;
    }
    throw error;
  } finally {
    clearTimeout(timer);
    if (rejectAbort) controller.signal.removeEventListener("abort", rejectAbort);
    caller?.removeEventListener("abort", cancel);
  }
}

async function performRequest<T>(
  endpoint: string,
  options: ApiRequestOptions,
  maxRetries: number
): Promise<T> {
  if (options.signal?.aborted) throw new DOMException("Request aborted", "AbortError");
  // Do not cache or share authenticated learner data across requests or accounts.
  if (isSupabaseAuth || hasSupabaseSession()) setAuthToken(await getSupabaseAccessToken());
  const method = (options.method || "GET").toUpperCase();
  const retrySafe = ["GET", "HEAD", "OPTIONS"].includes(method);
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  if (getAuthToken()) {
    headers.Authorization = `Bearer ${getAuthToken()}`;
  }

  const run = (async () => {
    let lastError: unknown;
    let refreshed = false;
    // A retry must never silently switch the identity of an in-flight request.
    let requestToken = getAuthToken();
    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      if (options.signal?.aborted) throw new DOMException("Request aborted", "AbortError");
      if (getAuthToken() !== requestToken) throw new Error("Session changed; retry the request.");
      if (requestToken) headers.Authorization = `Bearer ${requestToken}`;
      else delete headers.Authorization;
      try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
          ...options,
          headers,
          credentials: "include",
          cache: "no-store",
        });

        if (response.status === 401 && !refreshed && !options.skipAuthRefresh) {
          try {
            refreshed = true;
            await ensureAuth();
            requestToken = getAuthToken();
            attempt--;
            continue;
          } catch {
            throw new Error("Session expired");
          }
        }

        if (!response.ok) {
          const err = await httpError(response);

          if (attempt < maxRetries && retrySafe && isRetryable(response.status, err)) {
            const delay = Math.min(1000 * Math.pow(2, attempt), 5000);
            await sleep(delay);
            continue;
          }
          throw err;
        }

        const raw: T = await response.json();
        if (options.signal?.aborted) throw new DOMException("Request aborted", "AbortError");
        if (getAuthToken() !== requestToken) throw new Error("Session changed; retry the request.");
        if (raw && typeof raw === "object" && "success" in raw && raw.success === false) {
          const envelope = raw as { error?: { message?: unknown }; detail?: unknown };
          const err = new Error(normalizeDetail(envelope.error?.message) || normalizeDetail(envelope.detail) || "The API reported a failed operation.") as ApiError;
          err.status = response.status;
          throw err;
        }
        const data =
          raw &&
          typeof raw === "object" &&
          "success" in raw &&
          "data" in raw
            ? (raw as { success: boolean; data: T }).data
            : raw;
        return data;
      } catch (err) {
        lastError = err;
        if (options.signal?.aborted || (err as Error)?.name === "AbortError") throw err;
        if (attempt < maxRetries && retrySafe && isRetryable(undefined, err)) {
          const delay = Math.min(500 * Math.pow(2, attempt), 3000);
          await sleep(delay);
          continue;
        }
        // A TypeError/AbortError here means fetch never got a response at all
        // (DNS failure, refused connection, proxy down, offline). Surface that
        // instead of the browser's bare "Failed to fetch".
        const name = (err as Error)?.name;
        if (name === "TypeError" || name === "AbortError") {
          const wrapped = new Error(
            typeof navigator !== "undefined" && navigator.onLine === false
              ? "You appear to be offline. Reconnect and try again."
              : unreachableMessage()
          ) as ApiError;
          wrapped.status = 0;
          wrapped.error_explanation = null;
          throw wrapped;
        }
        throw err;
      }
    }

    throw lastError || new Error("Request failed after retries");
  })();

  return run as Promise<T>;
}
