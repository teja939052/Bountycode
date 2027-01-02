import {requestWithRetry as request} from "./request";
import type {QuestionView,Result} from "../../components/learning/QuestionRenderer";
export type VisualGraphic =
 | {kind:"board";label:string;rows:string[][];active?:[number,number];path?:[number,number][];selected?:[number,number][]}
 | {kind:"table";label:string;headers:string[];rows:string[][];row_ids?:string[];stage?:string}
 | {kind:"indexed_array";label:string;items:string[];changed:number[]}
 | {kind:"network";nodes:{id:string;label:string;x:number;y:number;status?:"idle"|"active"|"checked"|"match"}[];edges:{from:string;to:string}[];directed:boolean}
 | {kind:"coordinates";x:number;y:number;extent:number}
 // Computed teaching-only analytical series. Not an observed benchmark or
 // authorization for the server to send private visual solution material.
 | {kind:"analytical_growth";label:string;unit:string;focus:number;series:{name:string;formula:string;points:{n:number;value:number}[]}[]}
 | {kind:"clock";hour:number;minute:number}
 | {kind:"proportion_bar";label:string;base:number;percent:number}
 | {kind:"number_line";label:string;min:number;max:number;points:{value:number;label:string;status?:"given"|"focus"|"comparison"}[]};
export type PracticeFrame={layout:"array"|"flow"|"relation"|"timeline"|"passage";cells:{label:string;value:string;active?:boolean}[];caption:string;source_line?:number;visual?:VisualGraphic;visuals?:VisualGraphic[]};
export type PracticeLab={version:"guided-trace-v1";title:string;goal:string;scenarios:{label:string;setup:string;steps:{state:{label:string;value:string}[];prompt:string;options:string[];correct_index:number;explanation:string;next_state:{label:string;value:string}[]}[]}[]};
export type PracticeVisuals={neutral:PracticeFrame;hints:(PracticeFrame|null)[];neutral_sequence?:PracticeFrame[];hint_sequences?:(PracticeFrame[]|null)[];solution_sequence?:PracticeFrame[];solution?:PracticeLab};
export type PracticeWalkthrough={version:"practice-walkthrough-v1";title:string;frames:PracticeFrame[];provenance:"authored_model";execution_verified:false;source?:{language:string;code:string};complexity?:{time:string;space:string;assumptions:string}|null;program?:{language:string;code:string;illustrative_output:string}};
export type PracticeReview={selected:{id:string;text:string};correct:{id:string;text:string};option_feedback?:string;walkthrough?:PracticeWalkthrough;optimized_walkthrough?:PracticeWalkthrough};
export type PracticeView={session_id:string;review?:PracticeReview;visuals?:PracticeVisuals;question:QuestionView;hints:string[];hints_remaining:number;result:Result|null;mode:"formative";verified_completion:false};
export const releasedPracticeApi={
 start:(questionId:string)=>request<PracticeView>("/api/v1/questions/practice/start",{method:"POST",body:JSON.stringify({question_id:questionId})},0),
 view:(sessionId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId),{cache:"no-store"}),
 answer:(sessionId:string,version:string,operationId:string,optionId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId)+"/answer",{method:"POST",body:JSON.stringify({operation_id:operationId,option_id:optionId,version})},0),
 hint:(sessionId:string,version:string,operationId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId)+"/hint",{method:"POST",body:JSON.stringify({operation_id:operationId,version})},0)
};
