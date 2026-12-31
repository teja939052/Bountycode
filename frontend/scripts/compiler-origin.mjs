// Only explicitly approved app branches can use a runtime that trusts them.
export function compilerOriginForBuild(env) {
  if (env.VITE_BROWSER_COMPILER_FULL_ORIGIN) return env.VITE_BROWSER_COMPILER_FULL_ORIGIN;
  const origins = {
    main: "https://main.bountyforge-runtime.pages.dev",
    "release/bountyforge-integration": "https://fd4c0920.bountyforge-runtime.pages.dev",
    "integration/bountyforge-production": "https://054b9bb6.bountyforge-runtime.pages.dev",
  };
  return env.CF_PAGES === "1" ? origins[env.CF_PAGES_BRANCH] || "" : "";
}
