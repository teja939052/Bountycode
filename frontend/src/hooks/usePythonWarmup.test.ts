import {act, cleanup, renderHook} from "@testing-library/react";
import {afterEach, expect, it, vi} from "vitest";
import {prepareBrowserRuntime} from "../services/browserCompiler";
import {usePythonWarmup} from "./usePythonWarmup";

vi.mock("../services/browserCompiler", () => ({
  browserCompilerEnabled: () => true,
  canBackgroundCompile: () => !document.hidden,
  prepareBrowserRuntime: vi.fn(async () => {}),
}));
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.clearAllMocks();
});

it("renews only on activity and can restart immediately after the tab becomes visible",async()=>{
  const now = vi.spyOn(performance,"now").mockReturnValue(0);
  const hidden = vi.spyOn(document,"hidden","get").mockReturnValue(false);
  const {rerender} = renderHook(({language,draft})=>usePythonWarmup(language,draft),
    {initialProps:{language:"python",draft:"x"}});
  await act(async()=>{});
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
  now.mockReturnValue(29999);
  rerender({language:"python",draft:"x="});
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
  now.mockReturnValue(30000);
  rerender({language:"python",draft:"x=1"});
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(2);
  hidden.mockReturnValue(true);
  document.dispatchEvent(new Event("visibilitychange"));
  rerender({language:"python",draft:"x=12"});
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(2);
  hidden.mockReturnValue(false);
  document.dispatchEvent(new Event("visibilitychange"));
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(3);
  rerender({language:"java",draft:"class Main {}"});
  document.dispatchEvent(new Event("visibilitychange"));
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(3);
});
