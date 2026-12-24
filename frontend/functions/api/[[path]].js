// Cloudflare Pages → Render API, preserving first-party HttpOnly cookies.
export async function onRequest({request, env}) {
  const incoming = new URL(request.url);
  let upstream;
  try {
    upstream = new URL(env.API_URL);
    if (upstream.protocol !== "https:" || upstream.username || upstream.password ||
        upstream.pathname !== "/" || upstream.search || upstream.hash ||
        upstream.origin === incoming.origin) throw new Error("invalid origin");
  } catch {
    return Response.json({detail:"Backend origin is not configured"}, {status:503,headers:{"Cache-Control":"no-store"}});
  }
  if (!incoming.pathname.startsWith("/api/")) return new Response("Not found",{status:404});
  const origin = request.headers.get("Origin");
  const stateChanging = !["GET", "HEAD", "OPTIONS"].includes(request.method);
  const fetchSite = request.headers.get("Sec-Fetch-Site");
  const hasBearer = /^Bearer\s+\S+$/i.test(request.headers.get("Authorization") || "");

  // Browser cookie sessions require an explicit same-origin request.
  // Missing Origin is acceptable for signed provider webhooks and bearer-only
  // API clients, but never for a cookie-authenticated state-changing request.
  if (stateChanging && (
      (origin && origin !== incoming.origin) ||
      fetchSite === "cross-site" ||
      (!origin && request.headers.has("Cookie") && !hasBearer)
  )) {
    return Response.json(
      {detail:"Cross-origin state-changing request refused"},
      {status:403,headers:{"Cache-Control":"no-store"}}
    );
  }
  upstream.pathname = incoming.pathname;
  upstream.search = incoming.search;
  const headers = new Headers(request.headers);
  for (const key of ["host","connection","content-length","x-forwarded-host","x-forwarded-proto","x-forwarded-for","forwarded"]) headers.delete(key);
  headers.set("X-Forwarded-Host",incoming.host);
  headers.set("X-Forwarded-Proto","https");
  const jsonOnly = /^\/api\/v1\/(auth\/(?:supabase\/(?:session|claim)|me|refresh|login|register)\/?$|health\/(?:live|ready|ping)\/?$)/.test(incoming.pathname);
  if (jsonOnly) headers.set("Accept", "application/json");
  const init = {method:request.method,headers,redirect:"manual"};
  // Keep stalled Render connections inside the browser's 20s attempt budget.
  // Only time out reads here. Account establishment and claims can write.
  const bootstrapRead = request.method === "GET" &&
    /^\/api\/v1\/(?:auth\/supabase\/session|health\/live)\/?$/.test(incoming.pathname);
  const controller = bootstrapRead ? new AbortController() : null;
  if (controller) init.signal = controller.signal;
  const timer = controller ? setTimeout(() => controller.abort(), 12000) : null;
  if (!["GET","HEAD"].includes(request.method)) {
    init.body = request.body;
    init.duplex = "half";
  }
  try {
    const response = await fetch(upstream.toString(),init);
    if (jsonOnly && (/text\/html|application\/xhtml\+xml/i.test(response.headers.get("content-type") || "") ||
        (response.status >= 300 && response.status < 400))) {
      void response.body?.cancel().catch(() => {});
      return Response.json({detail:"BountyCode service is starting",code:"BACKEND_STARTING"},
        {status:503,headers:{"Cache-Control":"no-store","Retry-After":"2"}});
    }
    const result = new Response(response.body,response);
    result.headers.set("Cache-Control","private, no-store");
    return result;
  } catch {
    if (controller?.signal.aborted) {
      return Response.json({detail:"Workspace connection timed out",code:"BACKEND_TIMEOUT"},
        {status:504,headers:{"Cache-Control":"no-store","Retry-After":"2"}});
    }
    return Response.json({detail:"Backend temporarily unreachable"},{status:502,headers:{"Cache-Control":"no-store"}});
  } finally {
    if (timer !== null) clearTimeout(timer);
  }
}
