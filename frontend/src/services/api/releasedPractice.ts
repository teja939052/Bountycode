import {requestWithRetry as request} from "./request";
import type {QuestionView,Result} from "../../components/learning/QuestionRenderer";
import type {TraceLab} from "../../components/learning/GuidedTraceLab";
import type {Frame} from "../../components/learning/foundation-labs/contracts";
export type PracticeFrame={layout:NonNullable<Frame["layout"]>;cells:Frame["cells"];caption:string;visual?:Frame["visual"]};
export type PracticeVisuals={neutral:PracticeFrame;hints:(PracticeFrame|null)[];solution?:TraceLab;neutral_sequence?:PracticeFrame[];hint_sequences?:(PracticeFrame[]|null)[];solution_sequence?:PracticeFrame[]};
export type PracticeReview={selected:{id:string;text:string};correct:{id:string;text:string};option_feedback?:string;walkthrough?:unknown;optimized_walkthrough?:unknown};
export type PracticeView={session_id:string;question:QuestionView;hints:string[];hints_remaining:number;result:Result|null;mode:"formative";verified_completion:false;visuals?:PracticeVisuals;review?:PracticeReview};
export const releasedPracticeApi={
 start:(questionId:string)=>request<PracticeView>("/api/v1/questions/practice/start",{method:"POST",body:JSON.stringify({question_id:questionId})},0),
 view:(sessionId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId),{cache:"no-store"}),
 answer:(sessionId:string,version:string,operationId:string,optionId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId)+"/answer",{method:"POST",body:JSON.stringify({operation_id:operationId,option_id:optionId,version})},0),
 hint:(sessionId:string,version:string,operationId:string)=>request<PracticeView>("/api/v1/questions/practice/"+encodeURIComponent(sessionId)+"/hint",{method:"POST",body:JSON.stringify({operation_id:operationId,version})},0)
};
