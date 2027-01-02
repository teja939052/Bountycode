import {afterEach,beforeEach,expect,it,vi} from "vitest";
import {scheduleCompilerBackgroundWarmup} from "./compilerBackgroundWarmup";
import {prepareBrowserRuntime,canBackgroundCompile} from "./browserCompiler";

vi.mock("./browserCompiler",()=>({
  browserCompilerEnabled:()=>true,
  canBackgroundCompile:vi.fn(()=>true),
  prepareBrowserRuntime:vi.fn(async()=>{}),
}));
let cleanup:(()=>void)|undefined;
beforeEach(()=>{
  vi.useFakeTimers();
  vi.mocked(canBackgroundCompile).mockReturnValue(true);
  vi.mocked(prepareBrowserRuntime).mockReset().mockResolvedValue(undefined);
  vi.spyOn(navigator,"hardwareConcurrency","get").mockReturnValue(8);
  vi.spyOn(document,"hidden","get").mockReturnValue(false);
  history.replaceState(null,"","/");
  document.body.innerHTML='<a href="/compiler/java/">Java</a><a href="/compiler/cpp/">C++</a><a href="https://elsewhere.example/compiler/java">Other</a><button>Other action</button>';
  cleanup=scheduleCompilerBackgroundWarmup();
});
afterEach(()=>{
  cleanup?.();document.body.innerHTML="";
  vi.restoreAllMocks();vi.clearAllMocks();vi.useRealTimers();
});
const intent=(index:number,type="pointerover")=>document.querySelectorAll("a")[index].dispatchEvent(new Event(type,{bubbles:true}));
it("does no heavy startup work; warm only the language selected before navigation",async()=>{
  await vi.advanceTimersByTimeAsync(1500);
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  intent(2);
  await vi.advanceTimersByTimeAsync(150);
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  intent(0);
  await vi.advanceTimersByTimeAsync(119);
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
  await vi.advanceTimersByTimeAsync(1);
  await vi.dynamicImportSettled();
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
  expect(prepareBrowserRuntime).toHaveBeenCalledWith("java",expect.any(AbortSignal));
  intent(0,"pointerdown");
  await vi.dynamicImportSettled();
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
  history.replaceState(null,"","/compiler/java/");
  intent(1,"pointerover");
  await vi.advanceTimersByTimeAsync(150);
  expect(prepareBrowserRuntime).toHaveBeenCalledTimes(1);
});
it("cancels obsolete speculative language without cancelling a selected foreground route",async()=>{
  vi.mocked(prepareBrowserRuntime).mockImplementation((_lang,signal)=>new Promise<void>(resolve=>signal?.addEventListener("abort",()=>resolve(),{once:true})));
  intent(0,"focusin");
  await vi.dynamicImportSettled();
  const first=vi.mocked(prepareBrowserRuntime).mock.calls[0][1];
  intent(1,"pointerdown");
  await vi.dynamicImportSettled();
  expect(first?.aborted).toBe(true);
  const second=vi.mocked(prepareBrowserRuntime).mock.calls[1][1];
  expect(second?.aborted).toBe(false);
  history.replaceState(null,"","/compiler/cpp/");
  document.querySelector("button")!.dispatchEvent(new Event("pointerdown",{bubbles:true}));
  expect(second?.aborted).toBe(false);
  vi.spyOn(document,"hidden","get").mockReturnValue(true);
  document.dispatchEvent(new Event("visibilitychange"));
  expect(second?.aborted).toBe(true);
});
it("honors the existing device and network eligibility guard",async()=>{
  vi.mocked(canBackgroundCompile).mockReturnValue(false);
  intent(0,"focusin");
  await vi.dynamicImportSettled();
  expect(prepareBrowserRuntime).not.toHaveBeenCalled();
});
