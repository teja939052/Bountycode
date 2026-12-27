import {matchesLearningBinding} from "./learningBindingIdentity";
export const transferModes={
 experiment:["Choose a changed input or small concrete example.","Predict the output or behavior before checking.","Explain the rule and trace relevant operations.","Record the observed result or state that you have not checked it.","Compare prediction with observation. Explain any discrepancy and an edge case."],
 system:["Choose a concrete resource, component or situation.","Predict observable behavior.","Explain component responsibilities and how information moves.","Record a safe demonstration or written walkthrough.","Explain which assumption matters and what happens if it changes."],
 interview:["State context and personal responsibility. Label hypothetical examples.","Draft the action and decision you would describe.","Explain your contribution, evidence and reasoning.","State the actual outcome if known; label hypothetical or unmeasured outcomes.","Identify unsupported claims, missing details or limitations and revise."],
 technical:["Restate the interview problem, contract and constraints.","Propose an answer or approach.","Explain the mechanism, tradeoff and edge case.","Check against a concrete example or independent calculation.","State a limitation and a concise improved explanation."],
 algorithm:["Choose a changed input or constraint and state the required result.","Predict the output before tracing.","Trace relevant states and invariant; justify decisions.","Compare with a manual baseline or independently run implementation.","Explain any mismatch and a boundary case that could invalidate the approach."],
 scenario:["Write a changed scenario and requirements.","Predict the outcome or choose an approach.","Apply the concept and justify the reasoning.","Record a concrete check or state why the result remains unverified.","Compare with the prediction and explain an edge case."]
} as const;
export type TransferMode=keyof typeof transferModes;
export type TransferDraft=[string,string,string,string,string];
export type CheckKind="manual"|"executed"|"hypothetical"|"unchecked";
export const blankTransfer=():TransferDraft=>["","","","",""];
export const predictionReady=(d:TransferDraft)=>d.slice(0,3).every(v=>v.trim().length>0);
export const reflectionReady=(d:TransferDraft,kind:CheckKind|null)=>predictionReady(d)&&kind!==null&&d.slice(3).every(v=>v.trim().length>0);
export function transferAllowed(enabled:boolean,phase:string,lesson:{id:string;version?:string;skill_id?:string},step:{step_type:string;step_id?:string;content?:string},binding:{version:string;skillId:string}|undefined):boolean{
 return enabled&&phase==="learn"&&matchesLearningBinding(lesson,binding)&&step.step_type==="explain"&&step.step_id===lesson.id+":transfer"&&typeof step.content==="string"&&!!step.content.trim();
}
