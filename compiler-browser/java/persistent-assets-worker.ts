/// <reference lib="webworker" />
import { createEngine } from "./engine";
import type { Request } from "./protocol";

const scope = self as unknown as DedicatedWorkerGlobalScope;
type Assets = [string, Uint8Array<ArrayBuffer>][];

// The worker may retain immutable runtime bytes and compiled WebAssembly.Module
// objects. It never retains a Ristretto component, VM, filesystem, stdin, or
// student class state between requests.
let runtimeAssets: Assets | undefined;
const modules = new Map<string, Promise<WebAssembly.Module>>();
let active = false;

scope.onmessage = async ({ data }: MessageEvent<{ request: Request; assets?: Assets }>) => {
  const { request, assets } = data;
  if (request.action !== "run") {
    scope.postMessage({ id: request.id, type: "error", message: "Execution worker accepts run requests only", fatal: true });
    return;
  }
  if (active) {
    scope.postMessage({ id: request.id, type: "error", message: "A Java request is already running.", fatal: true });
    return;
  }
  active = true;
  try {
    if (!runtimeAssets) {
      if (!assets) throw new Error("Missing Java runtime assets. Restart the session.");
      runtimeAssets = assets;
    }
    scope.postMessage({ id: request.id, type: "phase", phase: "loading" });
    const engine = await createEngine(runtimeAssets, event => scope.postMessage(event), (name, bytes) => {
      let module = modules.get(name);
      if (!module) {
        module = WebAssembly.compile(bytes);
        modules.set(name, module);
      }
      return module;
    });
    await engine.execute(request);
    engine.dispose();
  } catch (error) {
    scope.postMessage({ id: request.id, type: "error", message: error instanceof Error ? error.message : String(error), fatal: true });
  } finally {
    active = false;
  }
};
