export function clampCursor(position:number,length:number):number;
export function nextCursor(position:number,length:number,delta:number):number;
export function revealHints(hints:unknown,count:number):string[];
export function changedCells<T extends {label:string;value:string}>(before:T[],after:T[]):(T&{active:boolean})[];
export function validGuidedLab(lab:unknown):boolean;
export function diagnosticHints(kind:unknown):string[];
