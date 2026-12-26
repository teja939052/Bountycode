// @vitest-environment jsdom
import { beforeEach, afterEach, describe, expect, it, vi } from "vitest";

const session = (expires_in = 3600) => ({
  access_token: "test-access",
  refresh_token: "test-refresh",
  expires_in,
});

describe("Supabase Auth REST client", () => {
  beforeEach(() => {
    vi.stubEnv("VITE_AUTH_PROVIDER", "supabase");
    vi.stubEnv("VITE_SUPABASE_URL", "https://test.supabase.co");
    vi.stubEnv("VITE_SUPABASE_PUBLISHABLE_KEY", "sb_publishable_test_only");
    vi.resetModules();
    localStorage.clear();
    sessionStorage.clear();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it("uses Supabase authorize endpoint but returns to BountyCode (not Google provider callback)", async () => {
    const client = await import("./supabaseClient");
    const url = new URL(client.buildGoogleAuthorizeUrl("test-pkce-challenge", "https://bountycode.pages.dev"));
    expect(url.origin).toBe("https://test.supabase.co");
    expect(url.pathname).toBe("/auth/v1/authorize");
    expect(url.searchParams.get("provider")).toBe("google");
    expect(url.searchParams.get("redirect_to")).toBe("https://bountycode.pages.dev/auth/callback");
    expect(url.searchParams.get("code_challenge")).toBe("test-pkce-challenge");
    expect(url.searchParams.get("code_challenge_method")).toBe("s256");
    expect(url.searchParams.get("redirect_to")).not.toContain("/auth/v1/callback");
  });

  it("supports Supabase Google while legacy passwords remain available", async () => {
    vi.stubEnv("VITE_AUTH_PROVIDER", "legacy");
    vi.stubEnv("VITE_GOOGLE_AUTH_PROVIDER", "supabase");
    vi.resetModules();
    const client = await import("./supabaseClient");
    expect(client.isSupabaseAuth).toBe(false);
    expect(client.isSupabaseGoogle).toBe(true);
    const oauth = new URL(client.buildGoogleAuthorizeUrl(
      "pkce-test-challenge", "https://bountycode.pages.dev"
    ));
    expect(oauth.origin).toBe("https://test.supabase.co");
    expect(oauth.searchParams.get("redirect_to")).toBe("https://bountycode.pages.dev/auth/callback");
    expect(await client.getSupabaseAccessToken()).toBe(null);
    expect(client.hasSupabaseSession()).toBe(false);
  });

  it("exchanges Google PKCE code in hybrid mode without a Render OAuth callback", async () => {
    vi.stubEnv("VITE_AUTH_PROVIDER", "legacy");
    vi.stubEnv("VITE_GOOGLE_AUTH_PROVIDER", "supabase");
    vi.resetModules();
    sessionStorage.setItem("bc:supabase-pkce", "test-verifier");
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true, json: async () => session(),
    });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    const result = await client.finishAuthRedirect("?code=test-code", "");
    expect(result.recovery).toBe(false);
    expect(fetchMock.mock.calls[0][0]).toBe(
      "https://test.supabase.co/auth/v1/token?grant_type=pkce"
    );
    expect(fetchMock.mock.calls[0][1].body).toContain("test-verifier");
    expect(client.hasSupabaseSession()).toBe(true);
    expect(await client.getSupabaseAccessToken()).toBe("test-access");
  });

  it("signs in directly with Supabase, without requesting Render login", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true, json: async () => session(),
    });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    const token = await client.signInWithPassword("student@example.edu", "StrongPass123!");
    expect(token).toBe("test-access");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe(
      "https://test.supabase.co/auth/v1/token?grant_type=password"
    );
    expect(await client.getSupabaseAccessToken()).toBe("test-access");
  });

  it("exchanges a Google One Tap credential and raw nonce via GoTrue, without premature auth notification", async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => session() });
    vi.stubGlobal("fetch", fetchMock);
    const notify = vi.spyOn(window, "dispatchEvent");
    const client = await import("./supabaseClient");
    await client.signInWithGoogleIdToken("google-id-token", "raw-nonce");
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe("https://test.supabase.co/auth/v1/token?grant_type=id_token");
    expect(JSON.parse(options.body)).toEqual({ provider: "google", id_token: "google-id-token", nonce: "raw-nonce" });
    expect(client.hasSupabaseSession()).toBe(true);
    expect(notify).not.toHaveBeenCalled();
  });

  it("rejects rejected Google credentials without creating a local session", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue({ ok: false, json: async () => ({ msg: "Invalid nonce" }) }));
    const client = await import("./supabaseClient");
    await expect(client.signInWithGoogleIdToken("token", "wrong-nonce")).rejects.toThrow("Invalid nonce");
    expect(client.hasSupabaseSession()).toBe(false);
  });

  it("does not save incomplete or aborted Google sessions", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => ({ access_token: "incomplete" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => session() });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await expect(client.signInWithGoogleIdToken("token", "nonce")).rejects.toThrow("did not return a session");
    const controller = new AbortController();
    controller.abort();
    await expect(client.signInWithGoogleIdToken("token", "nonce", controller.signal)).rejects.toThrow("cancelled");
    expect(client.hasSupabaseSession()).toBe(false);
  });

  it("deduplicates concurrent profile requests for the same session", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, status: 200, json: async () => ({ user: { id: "app-user" } }) });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithGoogleIdToken("credential", "nonce");
    const results = await Promise.all([client.syncAppProfile(), client.syncAppProfile()]);
    expect(results[0].user.id).toBe("app-user");
    expect(results[1]).toEqual(results[0]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("retries startup HTML but not an account linking conflict", async () => {
    vi.useFakeTimers();
    try {
      const fetchMock = vi.fn().mockResolvedValueOnce({ ok: true, json: async () => session() })
        .mockResolvedValueOnce(new Response("<html>Starting</html>", { status: 200, headers: { "Content-Type": "text/html" } }))
        .mockResolvedValueOnce(new Response(JSON.stringify({ detail: "LEGACY_CLAIM_REQUIRED" }), { status: 409 }));
      vi.stubGlobal("fetch", fetchMock);
      const client = await import("./supabaseClient");
      await client.signInWithGoogleIdToken("credential", "nonce");
      const expectation = expect(client.syncAppProfile()).rejects.toThrow("LEGACY_CLAIM_REQUIRED");
      await vi.advanceTimersByTimeAsync(1000);
      await expectation;
      expect(fetchMock).toHaveBeenCalledTimes(3);
      expect(client.hasSupabaseSession()).toBe(true);
    } finally { vi.useRealTimers(); }
  });

  it("keeps a single anonymous wake-up alive through the Google redirect", async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response("{}"));
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    client.prepareAuthBackend();
    client.prepareAuthBackend();
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(expect.stringMatching(/\/api\/v1\/health\/live$/),
      expect.objectContaining({keepalive:true, credentials:"omit", referrerPolicy:"no-referrer", redirect:"error"}));
  });

  it("handles the production FastAPI error envelope for new users", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ok:true,json:async()=>session()})
      .mockResolvedValueOnce(Response.json({success:false,error:{message:"ACCOUNT_SETUP_REQUIRED"}},{status:409}))
      .mockResolvedValueOnce(Response.json({user:{id:"new-user"}}));
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithGoogleIdToken("credential", "nonce");
    expect((await client.syncAppProfile(true)).user.id).toBe("new-user");
    expect(fetchMock.mock.calls.map(([,init])=>init.method)).toEqual(["POST","GET","POST"]);
  });

  it("never attempts account creation on an identity mismatch", async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({ok:true,json:async()=>session()})
      .mockResolvedValueOnce(Response.json({error:{message:"ACCOUNT_EMAIL_SYNC_REQUIRED"}},{status:409}));
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithGoogleIdToken("credential","nonce");
    await expect(client.syncAppProfile(true)).rejects.toThrow("ACCOUNT_EMAIL_SYNC_REQUIRED");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("requests a real recovery email through GoTrue", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true, json: async () => ({}),
    });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.sendPasswordRecovery("student@example.edu");
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toContain("/auth/v1/recover?redirect_to=");
    expect(options.method).toBe("POST");
    expect(options.body).toContain("student@example.edu");
  });

  it("refreshes expiring access tokens using Supabase, not legacy FastAPI", async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session(1) })
      .mockResolvedValueOnce({
        ok: true, json: async () => ({
          access_token: "renewed",
          refresh_token: "renewed-refresh",
          expires_in: 3600,
        }),
      });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("student@example.edu", "password");
    expect(await client.getSupabaseAccessToken()).toBe("renewed");
    expect(fetchMock.mock.calls[1][0]).toContain("grant_type=refresh_token");
  });

  it("requires verified recovery session before changing password", async () => {
    const client = await import("./supabaseClient");
    await expect(client.changeSupabasePassword("NewSecret123")).rejects.toThrow(
      "recovery link has expired"
    );
  });
  it("enrolls TOTP only through Supabase GoTrue, not through FastAPI", async () => {
    const id = "00000000-0000-4000-8000-000000000001";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, json: async () => ({
        id, type: "totp", totp: {
          qr_code: "data:image/svg+xml;base64,AAA",
          secret: "TEST_ONLY_SECRET",
        },
      }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ id: "challenge-id" }) })
      .mockResolvedValueOnce({ ok: true, json: async () => session() });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    const factor = await client.enrollTotpFactor();
    expect(factor.id).toBe(id);
    expect(factor.secret).toBe("TEST_ONLY_SECRET");
    await client.verifyTotpFactor(id, "123456");
    expect(fetchMock.mock.calls[1][0]).toBe("https://test.supabase.co/auth/v1/factors");
    expect(fetchMock.mock.calls[2][0]).toContain(`/auth/v1/factors/${id}/challenge`);
    expect(fetchMock.mock.calls[3][0]).toContain(`/auth/v1/factors/${id}/verify`);
    expect(fetchMock.mock.calls[3][1].body).toContain('"code":"123456"');
  });

  it("rejects invalid TOTP codes before contacting a provider", async () => {
    const client = await import("./supabaseClient");
    await expect(client.verifyTotpFactor(
      "00000000-0000-4000-8000-000000000001", "99"
    )).rejects.toThrow("six-digit");
  });


  it("converts real Supabase SVG markup to an image data URL without an external request", async () => {
    const client = await import("./supabaseClient");
    const svg = '<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192"><rect width="10" height="10"/></svg>';
    const dataUrl = client.totpQrImageUrl(svg);
    expect(dataUrl).toMatch(/^data:image\/svg\+xml;charset=utf-8,/);
    expect(decodeURIComponent(dataUrl!.split(",").slice(1).join(","))).toBe(svg);
    expect(client.totpQrImageUrl("data:image/svg+xml;base64,TEST")).toBe("data:image/svg+xml;base64,TEST");
    expect(client.totpQrImageUrl('<script>alert("x")</script>')).toBeNull();
    expect(client.totpQrImageUrl("not-svg")).toBeNull();
  });

  it("enrollment converts raw GoTrue SVG so the browser can render the QR", async () => {
    const id = "00000000-0000-4000-8000-000000000003";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, json: async () => ({
        id, type: "totp", totp: {
          qr_code: '<svg xmlns="http://www.w3.org/2000/svg"><rect/></svg>',
          secret: "EXAMPLE_ONLY_DO_NOT_USE",
        },
      }) });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    const factor = await client.enrollTotpFactor();
    expect(factor.id).toBe(id);
    expect(factor.qrCode).toMatch(/^data:image\/svg\+xml;charset=utf-8,/);
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("provides actionable guidance if Supabase rejects the code", async () => {
    const id = "00000000-0000-4000-8000-000000000001";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ id: "challenge" }) })
      .mockResolvedValueOnce({
        ok: false, status: 422,
        json: async () => ({ msg: "Authentication failed" }),
      });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    await expect(client.verifyTotpFactor(id, "123456")).rejects.toThrow("NEW BountyCode entry");
    expect(fetchMock.mock.calls[2][0]).toContain("/verify");
  });

  it("can revoke a failed pending enrollment before issuing a fresh setup key", async () => {
    const id = "00000000-0000-4000-8000-000000000001";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, json: async () => ({
        id: "00000000-0000-4000-8000-000000000099",
        factors: [{ id, factor_type: "totp", status: "unverified" }],
      }) })
      .mockResolvedValueOnce({ ok: true, json: async () => ({}) });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    await client.removeUnverifiedTotpFactor(id);
    expect(fetchMock.mock.calls[1][0]).toBe("https://test.supabase.co/auth/v1/user");
    expect(fetchMock.mock.calls[2][0]).toBe("https://test.supabase.co/auth/v1/factors/" + id);
    expect(fetchMock.mock.calls[2][1].method).toBe("DELETE");
  });


  it("retrieves current user's pending TOTP factors from /user, never GET /factors (405)", async () => {
    const id = "00000000-0000-4000-8000-000000000002";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({ ok: true, json: async () => ({
        id: "00000000-0000-4000-8000-000000000099",
        factors: [{ id, factor_type: "totp", status: "unverified" }],
      }) });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    const factors = await client.listTotpFactors();
    expect(factors).toHaveLength(1);
    expect(factors[0].status).toBe("unverified");
    expect(fetchMock.mock.calls[1][0]).toBe("https://test.supabase.co/auth/v1/user");
    expect(fetchMock.mock.calls.map(call => call[0])).not.toContain("https://test.supabase.co/auth/v1/factors");
  });


  it("distinguishes rejected Supabase MFA challenges from incorrect six-digit codes", async () => {
    const id = "00000000-0000-4000-8000-000000000001";
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({ ok: true, json: async () => session() })
      .mockResolvedValueOnce({
        ok: false, status: 401,
        json: async () => ({ msg: "Authentication failed" }),
      });
    vi.stubGlobal("fetch", fetchMock);
    const client = await import("./supabaseClient");
    await client.signInWithPassword("owner@example.edu", "not-a-real-password");
    await expect(client.verifyTotpFactor(id, "123456")).rejects.toThrow("Sign in again with Google");
    expect(fetchMock.mock.calls[1][0]).toContain("/challenge");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });


});

// Returning sessions must not need a second account-establishment call.
describe("fast verified profile restoration",()=>{
 it("uses GET and only falls back for an unlinked account",async()=>{
  vi.stubEnv("VITE_AUTH_PROVIDER","supabase");vi.stubEnv("VITE_SUPABASE_URL","https://test.supabase.co");vi.stubEnv("VITE_SUPABASE_PUBLISHABLE_KEY","test");vi.resetModules();localStorage.clear();
  const f=vi.fn().mockResolvedValueOnce({ok:true,json:async()=>session()}).mockResolvedValueOnce({ok:false,status:409,json:async()=>({detail:"ACCOUNT_SETUP_REQUIRED"})}).mockResolvedValueOnce({ok:true,status:200,json:async()=>({user:{id:"existing"}})});
  vi.stubGlobal("fetch",f);
  try{const c=await import("./supabaseClient");await c.signInWithPassword("test@example.com","pass");expect((await c.syncAppProfile(true)).user.id).toBe("existing");expect(f.mock.calls[1][1].method).toBe("GET");expect(f.mock.calls[2][1].method).toBe("POST");}finally{vi.unstubAllGlobals();vi.unstubAllEnvs();localStorage.clear();}
 });
});

describe("Supabase late refresh isolation",()=>{
 beforeEach(()=>{vi.stubEnv("VITE_AUTH_PROVIDER","supabase");vi.stubEnv("VITE_SUPABASE_URL","https://test.supabase.co");vi.stubEnv("VITE_SUPABASE_PUBLISHABLE_KEY","sb_publishable_test_only");vi.resetModules();localStorage.clear()});
 afterEach(()=>{vi.unstubAllGlobals();vi.unstubAllEnvs();vi.restoreAllMocks()});
 it("cannot resurrect a cleared session",async()=>{
  let finish!:(v:unknown)=>void;
  const fetchMock=vi.fn().mockResolvedValueOnce({ok:true,json:async()=>session()}).mockImplementationOnce(()=>new Promise(resolve=>{finish=resolve}));
  vi.stubGlobal("fetch",fetchMock);
  const c=await import("./supabaseClient");
  await c.signInWithPassword("student@example.edu","password");
  const pending=c.getSupabaseAccessToken(true);
  const checked=expect(pending).rejects.toThrow("Session changed");
  c.clearSupabaseSession();
  finish({ok:true,json:async()=>session()});
  await checked;
  expect(c.hasSupabaseSession()).toBe(false);
 });
 it("cannot replace a newer signed-in account",async()=>{
  let finish!:(v:unknown)=>void;
  const fetchMock=vi.fn().mockResolvedValueOnce({ok:true,json:async()=>session()}).mockImplementationOnce(()=>new Promise(resolve=>{finish=resolve})).mockResolvedValueOnce({ok:true,json:async()=>({...session(),access_token:"new-account"})});
  vi.stubGlobal("fetch",fetchMock);
  const c=await import("./supabaseClient");
  await c.signInWithPassword("first@example.edu","password");
  const pending=c.getSupabaseAccessToken(true);
  const checked=expect(pending).rejects.toThrow("Session changed");
  await c.signInWithPassword("second@example.edu","password");
  finish({ok:true,json:async()=>session()});
  await checked;
  expect(await c.getSupabaseAccessToken()).toBe("new-account");
 });
});
