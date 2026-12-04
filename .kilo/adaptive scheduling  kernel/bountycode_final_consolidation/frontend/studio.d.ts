export function mountStudio(root:HTMLElement,options?:{transport?:(path:string,body:Record<string,unknown>)=>Promise<unknown>;initialFamily?:string;embedded?:boolean}):()=>void;
