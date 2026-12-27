export const eliminationPrompts={
 sequence:{clue:"Write the observed differences, positions or transformation rule.",test:"Does this option follow every stated transition, not just the last one?"},
 relationship:{clue:"Identify the relationship or mapping between the given objects.",test:"Does this option preserve the direction and type of that relationship?"},
 constraint:{clue:"List the fixed constraints and relative positions.",test:"Which stated constraint does this option satisfy or violate?"},
 evidence:{clue:"Identify the explicit facts, claim and scope of the evidence.",test:"Is this option supported by the given evidence, or does it add an assumption?"},
 sufficiency:{clue:"State the exact unknown and which information is provided.",test:"Can two valid cases satisfy this information but give different answers?"},
 calculation:{clue:"State the coordinates, units, starting values or time convention.",test:"Check the numerical or directional result against your working."},
 deduction:{clue:"Write the premises without adding converse or existence assumptions.",test:"Must this conclusion hold in every permitted interpretation?"},
 grammar:{clue:"Identify the governing subject, verb, tense or grammatical construction.",test:"Which grammatical rule permits or excludes this completion?"},
 meaning:{clue:"Identify the relevant meaning, context and tone.",test:"Does the option fit the specific meaning here rather than just a related word?"},
 communication:{clue:"Identify the audience, purpose, required action and tone.",test:"Does the option communicate the requested information clearly and appropriately?"},
 coherence:{clue:"Identify the opening idea, references, transitions and logical order.",test:"Does the option connect ideas without breaking their dependencies?"}
} as const;
export type EliminationMode=keyof typeof eliminationPrompts;
export type Mark="undecided"|"keep"|"eliminate";
export type OptionNote={mark:Mark;reason:string};
export function initialOptionNotes(count:number):OptionNote[]{return Array.from({length:count},()=>({mark:"undecided",reason:""}))}
export function updateOptionNote(notes:OptionNote[],index:number,patch:Partial<OptionNote>):OptionNote[]{
 return notes.map((note,i)=>i===index?{...note,...patch}:note);
}
export function readyForChoice(clue:string,notes:OptionNote[]):boolean{
 return clue.trim().length>0&&notes.some(n=>n.mark==="keep")&&notes.some(n=>n.mark==="eliminate")&&notes.every(n=>n.mark==="undecided"||n.reason.trim().length>0);
}
export function reviewSelection(notes:OptionNote[],index:number|null,correct:boolean|null){
 if(index===null||index<0||index>=notes.length||correct===null)return null;
 const note=notes[index];
 return correct&&note.mark==="eliminate"?"The correct option was marked for elimination. Recheck the reason you used to reject it.":!correct&&note.mark==="keep"?"The retained option was incorrect. Compare its justification with the graded explanation.":!correct?"Review the evidence for your selected option against the graded explanation.":"Your selected option is correct. Review whether your justification supports it.";
}
export function eliminationAllowed(enabled:boolean,phase:string,type:string,count:number){return enabled&&phase==="learn"&&["practice","interactive","debug_choice","api_scenario"].includes(type)&&count>=2&&count<=12}
