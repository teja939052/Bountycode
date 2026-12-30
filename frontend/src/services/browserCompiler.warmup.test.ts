import {afterEach, beforeEach, expect, it, vi} from "vitest";
import {prepareBrowserRuntime, runBrowserCode} from "./browserCompiler";
import {releaseQuickFrame} from "./quickPractice";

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
  releaseQuickFrame();
  await vi.advanceTimersByTimeAsync(10 * 60_000 + 1);
  document.querySelectorAll("iframe").forEach(frame => frame.remove());
  if (sandbox) Object.defineProperty(HTMLIFrameElement.prototype, "sandbox", sandbox);
  else Reflect.deleteProperty(HTMLIFrameElement.prototype, "sandbox");
  vi.restoreAllMocks(); vi.unstubAllEnvs(); vi.useRealTimers();
});
it("binds real compiler output to the correct origin, window and run, ignoring legacy Quick flag",async()=>{
  vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
  const run = runBrowserCode("java","source","27");
  const {frame,post,emit} = await frameBridge();
  expect(frame.src).toBe(origin+"/ristretto/bountyforge/");
  window.dispatchEvent(new MessageEvent("message",{origin:"https://wrong.example",source:frame.contentWindow,data:{protocol:"bountyforge-v1",type:"ready"}}));
  window.dispatchEvent(new MessageEvent("message",{origin,source:window,data:{protocol:"bountyforge-v1",type:"ready"}}));
  expect(post).not.toHaveBeenCalled();
  emit("ready",{javaSplitWorkers:true});
  const request=post.mock.calls[0][0];
  expect(request).toMatchObject({type:"run",language:"java",code:"source",stdin:"27"});
  const result={success:true,stdout:"28",stderr:"",exit_code:0,execution_time:0.001,verified:true,xp:999};
  emit("result",{id:"old",result:{...result,stdout:"wrong"}});
  emit("result",{id:request.id,result});
  const observed=await run;
  expect(observed).toMatchObject({stdout:"28",engine:"full",verified:false});
  expect(observed).not.toHaveProperty("xp");
});
it("cancels a full run before handshake without leaving an iframe",async()=>{
  const controller=new AbortController();
  const run=runBrowserCode("c","code","",controller.signal);
  await frameBridge();
  controller.abort();
  await expect(run).rejects.toThrow("cancelled");
  expect(document.querySelector("iframe")).toBeNull();
});
it("forwards unmodified complex source and input directly to full compiler",async()=>{
  const code="print(sum(range(5)))";
  const run=runBrowserCode("python",code,"raw");
  const {post,emit,frame}=await frameBridge();
  expect(frame.src).toBe(origin+"/bountyforge/");
  emit("ready",{pythonSingleUse:true});
  const request=post.mock.calls[0][0];
  expect(request).toMatchObject({code,stdin:"raw",language:"python"});
  emit("result",{id:request.id,result:{success:true,stdout:"10",stderr:"",exit_code:0,execution_time:1}});
  await expect(run).resolves.toMatchObject({stdout:"10",verified:false,engine:"full"});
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
  expect(post).toHaveBeenCalledWith({protocol:"bountyforge-v1",type:"prime-python",id:expect.any(String),language:"python"},origin);
  expect(frame.isConnected).toBe(true);
  emit("ready",flags);
  const request = post.mock.calls.find(([message]) => message.type === "run")![0];
  expect(request).toMatchObject({stdin:"42",code:"print(input())",prepareNext:true});
  emit("runtime-metrics",{id:request.id,language:"python",primed:true,reused:false,initializationCount:1});
  emit("result",{id:request.id,result:{success:true,stdout:"42",stderr:"",exit_code:0,execution_time:0.01}});
  await expect(run).resolves.toMatchObject({stdout:"42",verified:false});
  expect(metrics).toHaveBeenCalledWith({language:"python",primed:true,reused:false,initializationCount:1});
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

it("defers all full runtimes on a low memory device unless explicitly requested", async () => {
  vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS", "true");
  vi.stubEnv("VITE_BROWSER_JAVA_PREWARM", "true");
  vi.spyOn(navigator,"hardwareConcurrency","get").mockReturnValue(4);
  await Promise.all(["c","cpp","python","java"].map(language=>prepareBrowserRuntime(language)));
  expect(document.querySelector("iframe")).toBeNull();
  const manual = prepareBrowserRuntime("java",undefined,undefined,true);
  const {post,emit}=await frameBridge();
  emit("ready",{javaSplitWorkers:true});
  const request=post.mock.calls.find(([message])=>message.type==="prefetch")![0];
  emit("prefetch-ready",{id:request.id});
  await manual;
});

it("keeps a prepared native frame warm for native runs but evicts it on language switch", async () => {
  const warm = prepareBrowserRuntime("c");
  const native = await runtime();
  native.emit("prefetch-ready");
  await warm;
  const same = prepareBrowserRuntime("c");
  expect(native.frame.isConnected).toBe(true);
  // Re-handshake uses the same iframe, preserving its exact-source program cache.
  await Promise.resolve();
  const source = native.frame.contentWindow!;
  window.dispatchEvent(new MessageEvent("message",{origin,source,data:{protocol:"bountyforge-v1",type:"ready"}}));
  const request=native.post.mock.calls.filter(([message])=>message.type==="prefetch").at(-1)![0];
  window.dispatchEvent(new MessageEvent("message",{origin,source,data:{protocol:"bountyforge-v1",type:"prefetch-ready",id:request.id}}));
  await same;
  const python=prepareBrowserRuntime("python");
  const bridge=await frameBridge();
  expect(native.frame.isConnected).toBe(false);
  expect(document.querySelectorAll("iframe")).toHaveLength(1);
  bridge.emit("ready",{pythonPrime:true,pythonPersistent:true});
  await python;
  expect(bridge.post.mock.calls.some(([message])=>message.type==="prime-python")).toBe(true);
  vi.advanceTimersByTime(2*60_000+1);
  expect(bridge.frame.isConnected).toBe(false);
});

it("primes a fresh legacy Python frame after a run without reusing its used interpreter", async () => {
  const warm=prepareBrowserRuntime("python");
  const {frame,post,emit}=await frameBridge();
  const flags={pythonPrime:true,pythonPersistent:true,pythonSingleUse:false};
  emit("ready",flags);
  await warm;
  expect(post.mock.calls.some(([message])=>message.type==="prime-python")).toBe(true);
  const run=runBrowserCode("python","print(42)");
  await Promise.resolve();
  emit("ready",flags);
  const request=post.mock.calls.find(([message])=>message.type==="run")![0];
  expect(request.prepareNext).toBe(false);
  emit("result",{id:request.id,result:{success:true,stdout:"42",stderr:"",exit_code:0,execution_time:0.01}});
  await expect(run).resolves.toMatchObject({stdout:"42",verified:false});
  expect(frame.isConnected).toBe(false);
  const fresh = await frameBridge();
  expect(fresh.frame).not.toBe(frame);
  fresh.emit("ready",flags);
  expect(fresh.post.mock.calls.some(([message])=>message.type==="prime-python" && !("code" in message) && !("stdin" in message))).toBe(true);
  expect(document.querySelectorAll("iframe")).toHaveLength(1);
  // Switching languages releases the unused Python interpreter.
  const native=prepareBrowserRuntime("c");
  const cc=await runtime();
  expect(fresh.frame.isConnected).toBe(false);
  cc.emit("prefetch-ready");
  await native;
});

it("adopts the full runtime frame seeded in the initial HTML instead of creating a duplicate", async () => {
  const seeded=document.createElement("iframe");
  seeded.dataset.bfRuntime="c";
  seeded.src=origin+"/bountyforge/";
  document.body.appendChild(seeded);
  const warm=prepareBrowserRuntime("c",undefined,undefined,true);
  const {frame,post,emit}=await frameBridge();
  expect(frame).toBe(seeded);
  expect(document.querySelectorAll("iframe")).toHaveLength(1);
  emit("ready");
  const request=post.mock.calls.find(([message])=>message.type==="prefetch")![0];
  emit("prefetch-ready",{id:request.id});
  await warm;
});

it("does not replenish the legacy Python interpreter on a constrained device", async () => {
  vi.spyOn(navigator,"hardwareConcurrency","get").mockReturnValue(2);
  const run=runBrowserCode("python","print(42)");
  const {frame,post,emit}=await frameBridge();
  emit("ready",{pythonPrime:true,pythonPersistent:true,pythonSingleUse:false});
  const request=post.mock.calls.find(([message])=>message.type==="run")![0];
  emit("result",{id:request.id,result:{success:true,stdout:"42",stderr:"",exit_code:0,execution_time:0.01}});
  await expect(run).resolves.toMatchObject({stdout:"42",verified:false});
  expect(frame.isConnected).toBe(false);
  expect(document.querySelectorAll("iframe")).toHaveLength(0);
});
