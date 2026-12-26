export type SourceStructure = {depth:number;endLine:number;parentLine:number|null;parentKind:string|null};
export type NormalizedTrace = {kind:"recorded"|"observed"|"static"|"illustrative"|"queued"|"unavailable";source:string;steps:{line:number|null;action:string;explanation:string;cells:{label:string;value:string}[];structure?:SourceStructure}[];output:string|null;message:string;truncated?:boolean;guestError?:string;guestStderr?:string;diagnostic?:{line:number|null;message:string}};
export function normalizeTrace(raw:unknown,lineCount:number):NormalizedTrace;
