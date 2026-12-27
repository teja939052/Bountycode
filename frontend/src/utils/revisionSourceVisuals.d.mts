export type SourceVisual={kind:"list"|"equality"|"arrow"|"clauses";fragment:string;cells:{label:string;value:string}[]};
export function sourceSegments(text:string):string[];
export function sourceVisuals(text:string):SourceVisual[];
export function sourceChoice(options:{id:string;text:string}[],answerKey:string,answerText:string):{id:string;basis:"source_key"|"exact_source_text"}|null;
