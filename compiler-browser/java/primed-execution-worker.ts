/// <reference lib="webworker" />
import { createEngine } from './engine';
import type { Request, Event } from './protocol';

const scope = self as unknown as DedicatedWorkerGlobalScope;
type Assets = [string, Uint8Array<ArrayBuffer>][];
let engine: Awaited<ReturnType<typeof createEngine>> | undefined;
let activeId: number | undefined;
let preparation: "none" | "pending" | "ready" | "consumed" | "failed" = "none";
let primeTerminal: Event | undefined;

function emit(event: Event) {
  // ID zero belongs only to the trusted preparation, never a student run.
  if (preparation === "pending") {
    if (event.id === 0 && (event.type === "done" || event.type === "error")) primeTerminal = event;
    return;
  }
  if (preparation === "none" || event.id !== 0) scope.postMessage(event);
}

scope.onmessage = async ({data}: MessageEvent<{
  prepareExecution?: boolean;
  request?: Request;
  assets?: Assets;
}>) => {
  if (data.prepareExecution === true) {
    if (preparation !== "none" || activeId !== undefined || engine) return;
    preparation = "pending";
    const started = performance.now();
    try {
      if (!data.assets || data.request) throw Error("Invalid empty JVM preparation");
      engine = await createEngine(data.assets, emit);
      // This internal runner action is not an action exposed to the upstream
      // playground or to the student. The worker constructs it itself.
      const request = {id:0, action:"prepare-execution", javaVersion:21,
        language:"java", className:"Main", source:"", stdin:""} as unknown as Request;
      const retained = await engine.execute(request);
      if (!retained || primeTerminal?.type !== "done" ||
          primeTerminal.fatal || primeTerminal.exitCode !== 0) throw Error("JVM preparation failed");
      preparation = "ready";
      primeTerminal = undefined;
      scope.postMessage({type:"prepare-ready", elapsedMs:performance.now()-started});
    } catch {
      preparation = "failed";
      engine = undefined;
      scope.postMessage({type:"prepare-failed"});
      scope.close();
    }
    return;
  }
  const {request,assets} = data;
  if (!request || !Number.isSafeInteger(request.id) || request.id < 0) return;
  if ((request as {action:string}).action === "prepare-execution") {
    scope.postMessage({id:request.id,type:"error",message:"Private Java preparation action",fatal:true});
    return;
  }
  if (activeId !== undefined || preparation === "pending" ||
      preparation === "failed" || preparation === "consumed") {
    if (activeId !== request.id) scope.postMessage({id:request.id,type:"error",message:"Java worker is not available.",fatal:true});
    return;
  }
  const prepared = preparation === "ready";
  if (prepared) {
    // Never process a second request in this guest, including compile/JShell.
    preparation = "consumed";
    if (request.id === 0 || request.action !== "run" || request.javaVersion !== 21 ||
        request.language !== "java" || request.className !== "Main" ||
        request.source !== "" || !request.classBytes?.length || assets) {
      scope.postMessage({id:request.id,type:"error",message:"Invalid prepared Java execution",fatal:true});
      scope.close();
      return;
    }
  }
  activeId = request.id;
  try {
    if (!engine) {
      if (!assets) throw Error("Missing Java runtime assets. Restart the session.");
      scope.postMessage({id:request.id,type:"phase",phase:"loading"});
      engine = await createEngine(assets, emit);
    }
    if (!(await engine.execute(request))) engine = undefined;
  } catch (error) {
    engine = undefined;
    scope.postMessage({id:request.id,type:"error",message:error instanceof Error ? error.message : String(error),fatal:true});
  } finally {
    activeId = undefined;
    if (prepared) { engine = undefined; scope.close(); }
  }
};
