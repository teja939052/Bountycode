import {requestWithRetry as request} from "./request";
export type TimedCompany={id:string;name:string;roles:string[];status:string};
export type TimedQuestion={id:string;version:string;question:string;options:string[];skill_id:string};
export type TimedResult={total:number;answered:number;correct:number;score:number;scope:string;mastery_credit:false;employer_certified:false};
export type TimedSession={session_id:string;company:string;role:string;language:string;ends_at:string;time_remaining_seconds:number;status:"in_progress"|"completed";answered_ids:string[];questions:TimedQuestion[];result?:TimedResult;message?:string;scope:string};
const base="/api/v1/company-mocks";
export const timedPracticeApi={
 companies:()=>request<{companies:TimedCompany[]}>(base+"/companies",{cache:"no-store"}),
 active:()=>request<TimedSession|{session_id:null}>(base+"/active",{cache:"no-store"},0),
 start:(company:string,role:string,language:string,count:number)=>request<TimedSession>(base+"/"+encodeURIComponent(company)+"/start",{method:"POST",body:JSON.stringify({role,language,count}),cache:"no-store"},0),
 status:(id:string)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/status",{cache:"no-store"},0),
 answer:(id:string,q:TimedQuestion,option:number)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/answer",{method:"POST",body:JSON.stringify({question_id:q.id,version:q.version,option_id:option}),cache:"no-store"},0),
 complete:(id:string)=>request<TimedSession>(base+"/"+encodeURIComponent(id)+"/complete",{method:"POST",cache:"no-store"},0)
};
