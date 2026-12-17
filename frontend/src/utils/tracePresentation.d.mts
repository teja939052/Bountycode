export type SourceStructure = {depth:number;endLine:number;parentLine:number|null;parentKind:string|null};
export type NormalizedTrace = {kind:"recorded"|"static"|"illustrative"|"queued"|"unavailable";source:string;steps:{line:number|null;action:string;explanation:string;cells:{label:string;value:string}[];structure?:SourceStructure}[];output:string|null;message:string;truncated?:boolean;diagnostic?:{line:number|null;message:string}};
export function normalizeTrace(raw:unknown,lineCount:number):NormalizedTrace;
