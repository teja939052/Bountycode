export type BrowserObservation={success:boolean;stdout:string;stderr:string;compile_error?:string;exit_code:number;execution_time:number;output_truncated:boolean;source:"browser-practice";verified:false};
export const MAX_OUTPUT:number;
export function normalizeBrowserObservation(value:unknown):BrowserObservation;
export function normalizeRuntimePhase(value:unknown):"connecting"|"downloading"|"verifying"|"initializing"|"compiling"|"executing"|"completed"|"cancelled"|"failed"|null;
export function runtimeProfile(message:unknown,language:"c"|"cpp"|"python"|"java"):{language:"c"|"cpp"|"python"|"java";phases:Record<string,number>}|null;
export function runIdentity(language:string,code:string,stdin:string,cases?:unknown):string;
export function canCompareObservation(result:unknown):boolean;
export function diagnoseObservation(result:unknown,language:string,code:string):{kind:string;hint:string;line:number|null;source:"browser-practice";verified:false}|null;
