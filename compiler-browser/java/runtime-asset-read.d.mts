export function readVerifiedRuntimeAsset(options: {
  entry: {size:number;sha256:string};
  url: string;
  cachedResponse?: Response;
  fetchImpl?: typeof fetch;
  report?: (size:number)=>void;
  cacheBudgetMs?: number;
  idleMs?: number;
  totalMs?: number;
}): Promise<{bytes:Uint8Array<ArrayBuffer>;cached:boolean}>;
