import {afterEach, beforeEach, expect, it, vi} from "vitest";
import {prepareBrowserRuntime, runBrowserCode} from "./browserCompiler";

const origin = "https://warmup.example.net";
let sandbox: PropertyDescriptor | undefined;
beforeEach(() => {
  vi.useFakeTimers();
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN", origin);
  vi.spyOn(document, "visibilityState", "get").mockReturnValue("visible");
  vi.spyOn(navigator, "hardwareConcurrency", "get").mockReturnValue(8);
  sandbox = Object.getOwnPropertyDescriptor(HTMLIFrameElement.prototype, "sandbox");
  Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", {configurable:true, value:{add:vi.fn()}});
});
afterEach(async () => {
  await vi.advanceTimersByTimeAsync(10 * 60_000 + 1);
  document.querySelectorAll("iframe").forEach(frame => frame.remove());
  if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", sandbox);
  else Reflect.deleteProperty(HTMLIFrameElement.prototype, "sandbox");
  vi.restoreAllMocks(); vi.unstubAllEnvs(); vi.useRealTimers();
});
async function frameBridge() {
  await Promise.resolve();
  const frame = document.querySelector("iframe")!;
  expect(frame).not.toBeNull();
  const source = frame.contentWindow!;
  const post = vi.spyOn(source, "postMessage").mockImplementation(() => {});
  const emit = (type: string, extra = {}) => window.dispatchEvent(new MessageEvent("message", {
    origin, source, data:{protocol:"bountyforge-v1", type, ...extra},
  }));
  return {frame,post,emit};
}
async function runtime() {
  const {frame,post,emit} = await frameBridge();
  emit("ready");
  const request = post.mock.calls.find(([message]) => message.type === "prefetch")![0];
  return {frame, post, emit:(type:string, extra = {}) => emit(type, {id:request.id, ...extra})};
}
it("reports invalid host configuration asynchronously so optional preparation cannot crash the editor",async()=>{
  vi.stubEnv("VITE_BROWSER_COMPILER_ORIGIN","");
  await expect(prepareBrowserRuntime("python")).rejects.toThrow("not configured");
  expect(document.querySelector("iframe")).toBeNull();
});
it("primes Python without sending student data and hands the frame directly to Run", async () => {
  const warm = prepareBrowserRuntime("python");
  const metrics = vi.fn();
  const run = runBrowserCode("python","print(input())","42",undefined,undefined,undefined,metrics);
  const {frame,post,emit} = await frameBridge();
  const flags = {pythonPrime:true,pythonSingleUse:true};
  emit("ready",flags);
  await warm;
  expect(post).toHaveBeenCalledWith({protocol:"bountyforge-v1",type:"prime-python",id:expect.any(String),language:"python",reserve:false},origin);
  expect(frame.isConnected).toBe(true);
  emit("ready",flags);
  const request = post.mock.calls.find(([message]) => message.type === "run")![0];
  expect(request).toMatchObject({stdin:"42",code:"print(input())",prepareNext:true});
  emit("runtime-metrics",{id:request.id,language:"python",primed:true,reused:false,initializationCount:1});
  emit("result",{id:request.id,result:{success:true,stdout:"42",stderr:"",exit_code:0,execution_time:0.01}});
  await expect(run).resolves.toMatchObject({stdout:"42",verified:false});
  expect(metrics).toHaveBeenCalledWith({language:"python",primed:true,reused:false,initializationCount:1});
});
it.each([[4, false], [8, true]])("uses a reserve only with sufficient reported memory (%i GB)", async (memory, reserve) => {
  Object.defineProperty(navigator, "deviceMemory", {configurable:true, value:memory});
  try {
    const warm = prepareBrowserRuntime("python");
    const {post,emit} = await frameBridge();
    emit("ready",{pythonPrime:true,pythonSingleUse:true});
    await warm;
    expect(post.mock.calls.find(([message]) => message.type === "prime-python")?.[0].reserve).toBe(reserve);
  } finally { Reflect.deleteProperty(navigator, "deviceMemory"); }
});
it("allows an explicit compiler page to prewarm Python on a constrained device", async () => {
  const warm = prepareBrowserRuntime("python", undefined, undefined, true);
  const {frame,post,emit} = await frameBridge();
  emit("ready",{pythonPrime:true,pythonSingleUse:true});
  await warm;
  expect(frame.isConnected).toBe(true);
  expect(post.mock.calls.some(([message]) => message.type === "prime-python")).toBe(true);
});
it.each([{}, {pythonPrime:true}, {pythonSingleUse:true}])("skips incompatible Python bridges %j",async flags=>{
  const warm = prepareBrowserRuntime("python");
  const {post,emit} = await frameBridge();
  emit("ready",flags);
  await warm;
  expect(post.mock.calls.some(([message])=>message.type==="prime-python")).toBe(false);
});
it("skips hidden pages and rechecks visibility after the handshake",async()=>{
  const visibility = vi.spyOn(document,"visibilityState","get").mockReturnValue("hidden");
  await prepareBrowserRuntime("python");
  expect(document.querySelector("iframe")).toBeNull();
  visibility.mockReturnValue("visible");
  const warm = prepareBrowserRuntime("python");
  const {post,emit} = await frameBridge();
  visibility.mockReturnValue("hidden");
  emit("ready",{pythonPrime:true,pythonSingleUse:true});
  await warm;
  expect(post.mock.calls.some(([message])=>message.type==="prime-python")).toBe(false);
});
it("shares one prefetch and keeps the remaining caller alive after another cancels", async () => {
  const controller = new AbortController(), firstProgress = vi.fn(), secondProgress = vi.fn();
  const first = prepareBrowserRuntime("c", controller.signal, firstProgress);
  const rejected = expect(first).rejects.toThrow("cancelled");
  const second = prepareBrowserRuntime("c", undefined, secondProgress);
  const bridge = await runtime();
  bridge.emit("runtime-progress", {loaded:1,total:2});
  controller.abort();
  await rejected;
  expect(bridge.frame.isConnected).toBe(true);
  bridge.emit("runtime-progress", {loaded:2,total:2});
  bridge.emit("prefetch-ready");
  await second;
  expect(firstProgress).toHaveBeenCalledTimes(1);
  expect(secondProgress).toHaveBeenCalledTimes(2);
  expect(bridge.post.mock.calls.filter(([message]) => message.type === "prefetch")).toHaveLength(1);
});
it("starts fresh immediately after all callers cancel", async () => {
  const controller = new AbortController();
  const first = prepareBrowserRuntime("c", controller.signal);
  const rejected = expect(first).rejects.toThrow("cancelled");
  const old = await runtime();
  controller.abort();
  const retry = prepareBrowserRuntime("c");
  const fresh = await runtime();
  expect(fresh.frame).not.toBe(old.frame);
  expect(old.frame.isConnected).toBe(false);
  fresh.emit("prefetch-ready");
  await Promise.all([rejected, retry]);
});
it("propagates failure to all callers and allows a retry", async () => {
  const first = prepareBrowserRuntime("c"), second = prepareBrowserRuntime("c");
  const rejected = Promise.all([expect(first).rejects.toThrow("failed"), expect(second).rejects.toThrow("failed")]);
  (await runtime()).emit("prefetch-failed");
  await rejected;
  const retry = prepareBrowserRuntime("c");
  (await runtime()).emit("prefetch-ready");
  await retry;
});
it("isolates a throwing progress callback from other subscribers", async () => {
  const first = prepareBrowserRuntime("c", undefined, () => {throw Error("UI callback");});
  const rejected = expect(first).rejects.toThrow("UI callback");
  const progress = vi.fn(), second = prepareBrowserRuntime("c", undefined, progress);
  const bridge = await runtime();
  bridge.emit("runtime-progress", {loaded:1,total:2});
  bridge.emit("prefetch-ready");
  await Promise.all([rejected, second]);
  expect(progress).toHaveBeenCalledTimes(1);
});
