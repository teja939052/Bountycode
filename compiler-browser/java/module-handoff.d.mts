export function createModuleResolver(
  entries: [string, WebAssembly.Module][],
  compile: (name:string, bytes:Uint8Array<ArrayBuffer>)=>Promise<WebAssembly.Module>,
  observe?: (counts:{hits:number;misses:number})=>void
): (name:string,bytes:Uint8Array<ArrayBuffer>)=>Promise<WebAssembly.Module>;
