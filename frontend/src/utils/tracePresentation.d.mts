export type NormalizedTrace = {kind:"recorded"|"static"|"illustrative"|"queued"|"unavailable";source:string;steps:{line:number|null;action:string;explanation:string;cells:{label:string;value:string}[]}[];output:string|null;message:string;truncated?:boolean;diagnostic?:{line:number|null;message:string}};
export function normalizeTrace(raw:unknown,lineCount:number):NormalizedTrace;
