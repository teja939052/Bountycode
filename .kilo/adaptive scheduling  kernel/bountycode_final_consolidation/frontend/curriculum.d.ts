export type CurriculumTransport = (path:string,body:Record<string,unknown>)=>Promise<unknown>;
export type CompilerTransport = (body:{code:string;language:string;stdin:string;timeout:number})=>Promise<unknown>;
export function mountCurriculum(root:HTMLElement, options?:{transport?:CurriculumTransport;compiler?:CompilerTransport;preview?:boolean}):()=>void;
