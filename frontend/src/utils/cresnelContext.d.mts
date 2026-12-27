export type GuideFact={id:string;label:string;text:string};
export function contextFacts(step:unknown,feedback?:string,revealedHints?:string[]):GuideFact[];
export function answerDoubt(facts:GuideFact[],question:string,kind?:string):{status:string;message:string;fact_ids:string[];label?:string};
export function guideFocus(context:unknown,localFeedback?:boolean|null):{mode:string;text:string};
export function routeWindow(titles:string[],current:number):{index:number;total:number;progress:number;previous:string|null;current:string;next:string|null}|null;
export function routeMotion(previous:number,current:number,total:number):{direction:"still"|"forward"|"backward";animate:boolean};

export function practiceContextFacts(view:unknown):GuideFact[];
