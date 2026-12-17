import {requestWithRetry as request} from "./request";
import type {PracticeReview,PracticeVisuals} from "./releasedPractice";
export type TimedCompany={id:string;name:string;roles:string[];status:string};
export type TimedQuestion={id:string;version:string;question:string;options:string[];skill_id:string};
export type TimedResult={total:number;answered:number;correct:number;score:number;scope:string;mastery_credit:false;employer_certified:false};
export type SkillReview={skill_id:string;total:number;answered:number;correct:number;incorrect:number;unanswered:number};
export type TimedAvailability={company:string;role:string;language:string;total:number;covered_skills:number;mapped_skills:number;source_tagged:number;sizes:{count:number;minutes:number;available:boolean}[];skills:{skill_id:string;questions:number}[]};
export type TimedReviewItem={id:string;skill_id:string;outcome:"correct"|"incorrect"|"unanswered"};
export type TimedQuestionReview={question:TimedQuestion;review:PracticeReview;explanation:string;visuals?:PracticeVisuals;scope:string;mastery_credit:false};
export type TimedSession={session_id:string;company:string;role:string;language:string;ends_at:string;time_remaining_seconds:number;status:"in_progress"|"completed";answered_ids:string[];questions:TimedQuestion[];result?:TimedResult;skill_review?:SkillReview[];review_items?:TimedReviewItem[];focus_skill?:string;completion_reason?:string;message?:string;scope:string};
const base="/api/v1/company-mocks";
export const timedPracticeApi={
 companies:()=>request<{companies:TimedCompany[]}>(base+"/companies",{cache:"no-store"}),
 active:()=>request<TimedSession|{session_id:null}>(base+"/active",{cache:"no-store"},0),
 availability:(company:string,role:string,language:string)=>request<TimedAvailability>(base+"/"+encodeURIComponent(company)+"/availability?"+new URLSearchParams({role,language}),{cache:"no-store"},0),
 start:(company:string,role:string,language:string,count:number,skill_id="")=>request<TimedSession>(base+"/"+encodeURIComponent(company)+"/start",{method:"POST",body:JSON.stringify({role,language,count,skill_id}),cache:"no-store"},0),
 status:(id:string)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/status",{cache:"no-store"},0),
 answer:(id:string,q:TimedQuestion,option:number)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/answer",{method:"POST",body:JSON.stringify({question_id:q.id,version:q.version,option_id:option}),cache:"no-store"},0),
 review:(id:string,questionId:string)=>request<TimedQuestionReview>(base+"/"+encodeURIComponent(id)+"/review/"+encodeURIComponent(questionId),{cache:"no-store"},0),
 complete:(id:string)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/complete",{method:"POST",cache:"no-store"},0)
};
