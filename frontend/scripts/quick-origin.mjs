// Only these exact application hosts are authorized by this runtime's CSP.
export function quickOrigin(env) {
  if (env.CF_PAGES !== "1") return "";
  // Pair this preview with the immutable runtime whose allow-list explicitly
  // includes https://bc-fast-0172.bountycode.pages.dev.
  if (env.CF_PAGES_BRANCH === "bc-fast-0172") return "https://09ff3cb0.bountyforge-runtime.pages.dev";
  return env.CF_PAGES_BRANCH === "main" ? "https://c79447ba.bountyforge-runtime.pages.dev" : "";
}
