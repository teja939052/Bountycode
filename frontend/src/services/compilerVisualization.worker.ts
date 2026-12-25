import { buildCompilerVisualTrace, type CompilerVisualRequest } from "./compilerVisualization";

self.onmessage = (event: MessageEvent<CompilerVisualRequest>) => {
  self.postMessage(buildCompilerVisualTrace(event.data));
};
