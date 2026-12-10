// @vitest-environment node
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";
import { onRequest } from "../../functions/api/[[path]].js";

const env = { API_URL: "https://bountycode-api.onrender.com" };

function req({ method="POST", origin, cookie, bearer, fetchSite }={}) {
  const headers = { "Content-Type": "application/json" };
  if (origin) headers["Origin"] = origin;
  if (cookie) headers["Cookie"] = cookie;
  if (bearer) headers["Authorization"] = "Bearer " + bearer;
  if (fetchSite) headers["Sec-Fetch-Site"] = fetchSite;
  return new Request("https://bountycode.pages.dev/api/v1/auth/supabase/session", {
    method, headers, ...(method==="GET" ? {} : { body: "{}" }),
  });
}

describe("Cloudflare Pages proxy CSRF boundary", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(
      new Response('{"ok":true}', { status: 200, headers: { "Content-Type":"application/json" } })
    ));
  });
  afterEach(() => { vi.unstubAllGlobals(); });

  it("rejects cross-origin cookie writes before reaching Render", async () => {
    const reply = await onRequest({
      request: req({origin:"https://attacker.example",cookie:"pp_token=existing"}),
      env,
    });
    expect(reply.status).toBe(403);
    expect(fetch).not.toHaveBeenCalled();
  });

  it("rejects browser cookie writes with no Origin", async () => {
    const reply = await onRequest({
      request: req({cookie:"pp_token=existing"}), env
    });
    expect(reply.status).toBe(403);
    expect(fetch).not.toHaveBeenCalled();
  });

  it("rejects cross-site Fetch Metadata even if Origin is missing", async () => {
    const reply = await onRequest({
      request: req({fetchSite:"cross-site"}), env
    });
    expect(reply.status).toBe(403);
  });

  it("permits same-origin browser writes", async () => {
    const reply = await onRequest({
      request: req({origin:"https://bountycode.pages.dev",cookie:"pp_token=existing"}),
      env,
    });
    expect(reply.status).toBe(200);
    expect(fetch).toHaveBeenCalledOnce();
  });

  it("permits credential-free signed provider webhook forwarding", async () => {
    const reply = await onRequest({ request: req(), env });
    expect(reply.status).toBe(200);
    expect(fetch).toHaveBeenCalledOnce();
  });

  it("permits bearer-only API calls without a browser Origin header", async () => {
    const reply = await onRequest({
      request: req({bearer:"signed-token",cookie:"legacy-ignored"}), env
    });
    expect(reply.status).toBe(200);
    expect(fetch).toHaveBeenCalledOnce();
  });

  it("rejects unconfigured or malformed upstream origins", async () => {
    const reply = await onRequest({
      request: req({origin:"https://bountycode.pages.dev"}),
      env: { API_URL: "http://internal.example/" },
    });
    expect(reply.status).toBe(503);
    expect(fetch).not.toHaveBeenCalled();
  });
});
