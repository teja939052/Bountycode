import {afterEach, beforeEach, expect, it, vi} from "vitest";
const mocks = vi.hoisted(() => ({prepare:vi.fn(),enabled:vi.fn(()=>true)}));
vi.mock("./browserCompiler",()=>({prepareBrowserRuntime:mocks.prepare,browserCompilerEnabled:mocks.enabled}));
beforeEach(()=>{vi.resetModules();vi.useFakeTimers();mocks.prepare.mockReset();mocks.enabled.mockClear();});
afterEach(()=>{vi.useRealTimers();vi.restoreAllMocks();});
it("retries an aborted preparation after the tab becomes visible before cleanup",async()=>{
  let hidden=false;
  vi.spyOn(document,"hidden","get").mockImplementation(()=>hidden);
  vi.stubGlobal("requestIdleCallback",undefined);
  mocks.prepare.mockImplementation((_language:string,signal:AbortSignal)=>new Promise((_resolve,reject)=>{
    signal.addEventListener("abort",()=>reject(new Error("cancelled")),{once:true});
  }));
  const {scheduleCompilerBackgroundWarmup}=await import("./compilerBackgroundWarmup");
  scheduleCompilerBackgroundWarmup();
  await vi.advanceTimersByTimeAsync(750);
  expect(mocks.prepare).toHaveBeenCalledTimes(4);
  hidden=true;document.dispatchEvent(new Event("visibilitychange"));
  hidden=false;document.dispatchEvent(new Event("visibilitychange"));
  await vi.advanceTimersByTimeAsync(3_000);
  expect(mocks.prepare).toHaveBeenCalledTimes(8);
});
