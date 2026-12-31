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
it("binds quick results to the right origin, window and run, and strips grading claims",async()=>{
  vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
  const run = runBrowserCode("java","source","27",undefined,undefined,undefined,undefined,undefined,true);
  const frame=document.querySelector("iframe")!;
  expect(frame.src).toBe(origin+"/bountyforge/quick/");
  const source=frame.contentWindow!;
  const post=vi.spyOn(source,"postMessage").mockImplementation(()=>{});
  const send=(type:string,data={},sender=origin,owner:Window=source)=>window.dispatchEvent(new MessageEvent("message",{
    source:owner,origin:sender,data:{protocol:"bountyforge-quick-v1",type,...data},
  }));
  send("ready",{},"https://wrong.example");
  send("ready",{},origin,window);
  expect(post).not.toHaveBeenCalled();
  send("ready");
  const request=post.mock.calls[0][0];
  expect(request).toMatchObject({type:"run",language:"java",code:"source",stdin:"27"});
  const result={success:true,stdout:"28",stderr:"",exit_code:0,execution_time:0.001,verified:true,xp:999};
  send("complete",{id:"old",result:{...result,stdout:"wrong"}});
  send("complete",{id:request.id,result});
  const observed=await run;
  expect(observed).toMatchObject({stdout:"28",engine:"quick",verified:false});
  expect(observed).not.toHaveProperty("xp");
});
it("does not start the full compiler after quick mode was cancelled",async()=>{
  vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
  const controller=new AbortController();
  const run=runBrowserCode("c","code","",controller.signal,undefined,undefined,undefined,undefined,true);
  controller.abort();
  await expect(run).rejects.toThrow("cancelled");
  expect(document.querySelector("iframe")).toBeNull();
});
it("forwards the unmodified source and input to the full compiler on a quick miss",async()=>{
  vi.stubEnv("VITE_BOUNTYFORGE_QUICK","true");
  const code="print(sum(range(5)))";
  const run=runBrowserCode("python",code,"raw",undefined,undefined,undefined,undefined,undefined,true);
  const frame=document.querySelector("iframe")!;
  const src=frame.contentWindow!;
  const quick=vi.spyOn(src,"postMessage").mockImplementation(()=>{});
  const emit=(data:object)=>window.dispatchEvent(new MessageEvent("message",{origin,source:src,data}));
  const protocol="bountyforge-quick-v1";
  emit({protocol,type:"ready"});
  emit({protocol,type:"complete",id:quick.mock.calls[0][0].id,result:null});
  await vi.advanceTimersByTimeAsync(0);
  const full=document.querySelectorAll("iframe")[1].contentWindow!;
  const post=vi.spyOn(full,"postMessage").mockImplementation(()=>{});
  const send=(data:object)=>window.dispatchEvent(new MessageEvent("message",{origin,source:full,data:{protocol:"bountyforge-v1",...data}}));
  send({type:"ready"});
  const request=post.mock.calls[0][0];
  expect(request).toMatchObject({code,stdin:"raw",language:"python"});
  send({type:"result",id:request.id,result:{success:true,stdout:"10",stderr:"",exit_code:0,execution_time:1}});
  await expect(run).resolves.toMatchObject({stdout:"10",verified:false});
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
it("adopts a language-matched preloaded runtime bridge", async () => {
  const seeded = document.createElement("iframe");
  seeded.dataset.bfRuntime = "java";
  seeded.src = origin + "/ristretto/bountyforge/";
  document.body.appendChild(seeded);
  vi.stubEnv("VITE_BROWSER_JAVA_SPLIT_WORKERS", "true");
  vi.stubEnv("VITE_BROWSER_JAVA_PREWARM", "true");
  const warm = prepareBrowserRuntime("java");
  await Promise.resolve();
  expect(document.querySelectorAll("iframe")).toHaveLength(1);
  const post = vi.spyOn(seeded.contentWindow!, "postMessage").mockImplementation(() => {});
  window.dispatchEvent(new MessageEvent("message", {origin, source:seeded.contentWindow, data:{protocol:"bountyforge-v1",type:"ready",javaSplitWorkers:true}}));
  const request = post.mock.calls.find(([message]) => message.type === "prefetch")?.[0];
  expect(request).toMatchObject({type:"prefetch",language:"java"});
  window.dispatchEvent(new MessageEvent("message", {origin, source:seeded.contentWindow, data:{protocol:"bountyforge-v1",type:"prefetch-ready",id:request.id}}));
  await expect(warm).resolves.toBeUndefined();
});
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
