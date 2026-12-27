/// <reference lib="webworker" />
import { createEngine } from "./engine";
import type { Request } from "./protocol";

const scope = self as unknown as DedicatedWorkerGlobalScope;
type Assets = Parameters<typeof createEngine>[0];
type Modules = [string, WebAssembly.Module][];
type Message = { prepare: true; assets: Assets; modules?: Modules } | { request: Request; assets?: Assets };
let engine: ReturnType<typeof createEngine> | undefined;
let consumed = false;
const prepareJvm = false;

let moduleHits = 0;
async function initialize(assets: Assets, preparing: boolean, modules?: Modules) {
  let ready = false;
  const known = new Map(modules);
  const instance = await createEngine(assets, event => {
    // Zero belongs to the empty, internal preparation request only.
    if (prepareJvm && preparing && event.id === 0) {
      if (event.type === "done" && event.exitCode === 0) ready = true;
      return;
    }
    scope.postMessage(event);
  }, known.size ? async (name:string, bytes:Uint8Array<ArrayBuffer>) => {
    const module = known.get(name);
    if (!module) return WebAssembly.compile(bytes);
    moduleHits++;
    return module;
  } : undefined);
  if (prepareJvm && preparing) {
    const init: Request = {id:0, action:"prepare", language:"java", javaVersion:21,
      className:"Main", source:"", stdin:""};
    if (!await instance.execute(init) || !ready) throw Error("Pristine JVM preparation failed");
  }
  return instance;
}

// Only runtime bytes arrive during preparation. No student classes, input or
// requests enter the engine until the frame exclusively claims this worker.
scope.onmessage = async ({ data }: MessageEvent<Message>) => {
  const preparing = "prepare" in data;
  const id = preparing ? -1 : data.request.id;
  try {
    if (consumed || (preparing && engine)) throw Error("Executor already claimed");
    if (!preparing) consumed = true;
    if (!engine) {
      if (!data.assets) throw Error("Missing Java assets");
      engine = initialize(data.assets, preparing, preparing ? data.modules : undefined);
    }
    const instance = await engine;
    if (preparing) {
      if (!consumed) scope.postMessage({ type: "executor-ready" });
      return;
    }
    if (data.request.action !== "run") throw Error("Only execution is supported");
    if (moduleHits) scope.postMessage({id,type:"module-handoff-profile",hits:moduleHits,misses:0});
    await instance.execute(data.request);
  } catch (error) {
    scope.postMessage({ id, type: "error", fatal: true,
      message: error instanceof Error ? error.message : String(error) });
  }
};
