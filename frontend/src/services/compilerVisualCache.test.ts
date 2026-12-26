import { describe, expect, it, vi } from "vitest";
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

  it("bounds the in-memory cache without crossing account scopes", async () => {
    vi.stubGlobal("indexedDB", undefined);
    try {
      clearVisualMemoryCache();
      const traces = Array.from({ length: 33 }, (_, index) => buildCompilerVisualTrace({ language: "python", source: `print(${index})` }));
      for (const trace of traces) await putCachedVisualTrace("guest-a", trace);
      expect(await getCachedVisualTrace("guest-a", "python", traces[0].codeHash)).toBeNull();
      expect(await getCachedVisualTrace("guest-a", "python", traces.at(-1)!.codeHash)).toEqual(traces.at(-1));
      expect(await getCachedVisualTrace("guest-b", "python", traces.at(-1)!.codeHash)).toBeNull();
    } finally {
      vi.unstubAllGlobals();
      clearVisualMemoryCache();
    }
  });
});
