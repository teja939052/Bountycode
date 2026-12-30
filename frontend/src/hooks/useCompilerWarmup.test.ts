import { act, cleanup, renderHook } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { browserCompilerEnabled, prepareBrowserRuntime } from "../services/browserCompiler";
import { useCompilerWarmup } from "./useCompilerWarmup";

vi.mock("../services/browserCompiler", () => ({
  browserCompilerEnabled: vi.fn((language: string) => ["c","cpp","python","java"].includes(language)),
  prepareBrowserRuntime: vi.fn(() => new Promise<void>(() => {})),
}));
beforeEach(() => {
  vi.spyOn(document, "hidden", "get").mockReturnValue(false);
  vi.spyOn(navigator, "onLine", "get").mockReturnValue(true);
});
afterEach(() => { cleanup(); vi.restoreAllMocks(); vi.clearAllMocks(); });

it("starts only the selected language immediately, cancels it on switch and exit", () => {
  const { rerender, unmount } = renderHook(({ language }) => useCompilerWarmup(language), {initialProps:{language:"c"}});
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
  expect(prepareBrowserRuntime).toHaveBeenCalledWith("c",expect.any(AbortSignal),undefined,true);
  const first = vi.mocked(prepareBrowserRuntime).mock.calls[0][1];
  rerender({language:"java"});
  expect(first?.aborted).toBe(true);
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(2);
  expect(prepareBrowserRuntime).toHaveBeenLastCalledWith("java",expect.any(AbortSignal),undefined,true);
  const next = vi.mocked(prepareBrowserRuntime).mock.calls[1][1];
  unmount();
  expect(next?.aborted).toBe(true);
});

it("resumes selected preparation on first online and visible event, only once", () => {
  const online = vi.spyOn(navigator,"onLine","get").mockReturnValue(false);
  const hidden = vi.spyOn(document,"hidden","get").mockReturnValue(true);
  renderHook(()=>useCompilerWarmup("python"));
  expect(browserCompilerEnabled).toHaveBeenCalledWith("python");
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  online.mockReturnValue(true);
  act(()=>window.dispatchEvent(new Event("online")));
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  hidden.mockReturnValue(false);
  act(()=>document.dispatchEvent(new Event("visibilitychange")));
  act(()=>window.dispatchEvent(new Event("online")));
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
});
