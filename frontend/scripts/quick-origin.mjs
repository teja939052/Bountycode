// Only these exact application hosts are authorized by this runtime's CSP.
export function quickOrigin(env) {
  if (env.CF_PAGES !== "1") return "";
  // Pair this preview with the immutable runtime whose allow-list explicitly
  // includes https://bc-fast-0172.bountycode.pages.dev.
  if (env.CF_PAGES_BRANCH === "bc-fast-0172") return "https://09ff3cb0.bountyforge-runtime.pages.dev";
  return env.CF_PAGES_BRANCH === "main" ? "https://c79447ba.bountyforge-runtime.pages.dev" : "";
}

export function fullRuntimeOrigin(env) {
  if (env.CF_PAGES !== "1") return "";
  const approved = {
    main: "https://main.bountyforge-runtime.pages.dev",
    "release/bountyforge-integration": "https://fd4c0920.bountyforge-runtime.pages.dev",
    "integration/bountyforge-production": "https://054b9bb6.bountyforge-runtime.pages.dev",
    "bc-fast-0172": "https://09ff3cb0.bountyforge-runtime.pages.dev",
  };
  return Object.hasOwn(approved, env.CF_PAGES_BRANCH) ? approved[env.CF_PAGES_BRANCH] : "";
}
