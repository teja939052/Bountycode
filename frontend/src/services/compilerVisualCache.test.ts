import { describe, expect, it } from "vitest";
import { buildCompilerVisualTrace } from "./compilerVisualization";
import { clearVisualMemoryCache, getCachedVisualTrace, putCachedVisualTrace, VISUAL_CACHE_SCHEMA } from "./compilerVisualCache";

describe("versioned visual artifact cache", () => {
  it("round-trips by scope, language and source hash without touching execution", async () => {
    clearVisualMemoryCache();
    const trace = buildCompilerVisualTrace({ language: "python", source: "print('ok')" });
    await putCachedVisualTrace("guest-a", trace);

    expect(VISUAL_CACHE_SCHEMA).toBe("bountyforge-visual-cache-v1");
    expect(await getCachedVisualTrace("guest-a", "python", trace.codeHash)).toEqual(trace);
    expect(await getCachedVisualTrace("guest-b", "python", trace.codeHash)).toBeNull();
  });
});
