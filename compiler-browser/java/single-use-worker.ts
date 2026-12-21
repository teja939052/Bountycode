/// <reference lib="webworker" />
import { createEngine } from "./engine";
import type { Request } from "./protocol";

const scope = self as unknown as DedicatedWorkerGlobalScope;
type Assets = Parameters<typeof createEngine>[0];
type Message = { prepare: true; assets: Assets } | { request: Request; assets?: Assets };
let engine: ReturnType<typeof createEngine> | undefined;
let consumed = false;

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
      engine = createEngine(data.assets, event => scope.postMessage(event));
    }
    const instance = await engine;
    if (preparing) {
      if (!consumed) scope.postMessage({ type: "executor-ready" });
      return;
    }
    if (data.request.action !== "run") throw Error("Only execution is supported");
    await instance.execute(data.request);
  } catch (error) {
    scope.postMessage({ id, type: "error", fatal: true,
      message: error instanceof Error ? error.message : String(error) });
  }
};
