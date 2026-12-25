// Only these exact application hosts are authorized by this runtime's CSP.
export function quickOrigin(env) {
  return env.CF_PAGES === "1" && ["main","bc-fast-0172"].includes(env.CF_PAGES_BRANCH)
    ? "https://d1f351e7.bountyforge-runtime.pages.dev" : "";
}
