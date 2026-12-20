/**
 * Frontend Sentry integration — optional, env-gated.
 *
 * Initializes @sentry/react only when VITE_SENTRY_DSN is set.
 * Never crashes the app if Sentry is unavailable.
 * Scrubs sensitive data before transmission.
 */

import type * as SentryTypes from "@sentry/react";
import {diagnosticCategory,safeLocation} from "../utils/diagnosticPrivacy.mjs";
let sdk:typeof import("@sentry/react")|undefined;
let initializing=false;

const dsn = import.meta.env.VITE_SENTRY_DSN;
const environment = import.meta.env.VITE_SENTRY_ENVIRONMENT || "development";


let installed = false;

const SENSITIVE_KEY_SUBSTRINGS = [
  "password",
  "token",
  "secret",
  "cookie",
  "auth",
  "jwt",
  "email",
  "session",
];

function isSensitiveKey(key: string): boolean {
  const kl = key.toLowerCase();
  return SENSITIVE_KEY_SUBSTRINGS.some((s) => kl.includes(s));
}

function scrubValue(value: unknown): unknown {
  if (value === null || value === undefined) return value;
  if (typeof value === "string") {
    if (isSensitiveKey("")) return "[REDACTED]";
    if (value.length > 2000) return value.slice(0, 2000) + "...[TRUNCATED]";
    return value;
  }
  if (Array.isArray(value)) return value.map(scrubValue);
  if (typeof value === "object") {
    const scrubbed: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(value)) {
      if (isSensitiveKey(k)) {
        scrubbed[k] = "[REDACTED]";
      } else {
        scrubbed[k] = scrubValue(v);
      }
    }
    return scrubbed;
  }
  return value;
}

export async function initSentry() {
  if (installed||initializing) return;
  if (!dsn) {
    // Sentry is optional — local development works without it
    return;
  }
  initializing=true;
  try {
    const Sentry=await import("@sentry/react");
    sdk=Sentry;
    Sentry.init({
      dsn,
      environment,
      tracesSampleRate:0,
      integrations: [],
      // Never send PII or sensitive data
      sendDefaultPii: false,
      // Scrub sensitive data before transmission
      beforeSend(event) {
        delete event.request;delete event.user;delete event.extra;delete event.breadcrumbs;
        delete event.contexts;delete event.tags;delete event.transaction;
        if(event.message)event.message=diagnosticCategory(event.message);
        for(const value of event.exception?.values??[]){
          value.value=diagnosticCategory(value.value);
          for(const frame of value.stacktrace?.frames??[]){
            delete frame.vars;delete frame.context_line;delete frame.pre_context;delete frame.post_context;
            if(frame.filename)frame.filename=safeLocation(frame.filename);
            if(frame.abs_path)frame.abs_path=safeLocation(frame.abs_path);
          }
        }
        return event;
      },
      beforeBreadcrumb(){return null;},
    });
    installed=true;
  } catch {
    sdk=undefined;
    // Sentry failures must never crash the app
  } finally { initializing=false; }
}

export function captureException(error: Error, context?: Record<string, unknown>) {
  if (!installed) return;
  try {
    if (context) {
      const scrubbed: Record<string, unknown> = {};
      for (const [key, value] of Object.entries(context)) {
        if (isSensitiveKey(key)) {
          scrubbed[key] = "[REDACTED]";
        } else {
          scrubbed[key] = scrubValue(value);
        }
      }
      sdk?.captureException(error, { extra: scrubbed });
    } else {
      sdk?.captureException(error);
    }
  } catch {}
}

export function captureMessage(message: string, level?: SentryTypes.SeverityLevel) {
  if (!installed) return;
  try {
    sdk?.captureMessage(message, level);
  } catch {}
}

export function setUser(user: { id?: string } | null) {
  if (!installed) return;
  try {
    if (user) {
      sdk?.setUser({ id: user.id }); // Only opaque ID, never email
    } else {
      sdk?.setUser(null);
    }
  } catch {}
}

export const sentry = { initSentry, captureException, captureMessage, setUser };
