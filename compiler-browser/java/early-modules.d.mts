export function createEarlyModulePreparation(
  compile:(name:string,bytes:Uint8Array<ArrayBuffer>,sha256:string)=>Promise<WebAssembly.Module>,
  now?:()=>number
): {
  add(name:string,bytes:Uint8Array<ArrayBuffer>,sha256:string):void;
  finish():Promise<{entries:[string,WebAssembly.Module][];readyBeforeWait:number;failed:number;waitMs:number;elapsedMs:number}>;
};
