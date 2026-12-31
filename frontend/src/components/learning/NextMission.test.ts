import {describe,expect,it} from "vitest";
import {resolveContinuation} from "./NextMission";
import type {DailyPlan,Mission} from "./PreparationWorkspace";
const mission:Mission={id:"next",title:"Binary search",domain:"dsa",kind:"lesson",content_id:"binary-search",version:"1",estimated_minutes:15,status:"planned",reason:[]};
const plan:DailyPlan={revision:1,date:"2026-12-09",budget_minutes:45,accounted_minutes:0,scheduled_minutes:15,unallocated_minutes:30,over_budget_minutes:0,next_action_id:"next",missions:[mission],targets:[]};
describe("fresh-plan continuation",()=>{
 it("uses only the server recommended mission",()=>expect(resolveContinuation(plan)?.destination).toBe("/lessons/binary-search"));
 it("does not loop back to the activity just finished",()=>expect(resolveContinuation(plan,"/lessons/binary-search")).toBeNull());
 it("does not loop to the same assessment when a reservation query is present",()=>expect(resolveContinuation({...plan,missions:[{...mission,kind:"assessment",skill_id:"java.loops",session_id:"reserved"}]},"/prepare/assessment/java.loops")).toBeNull());
 it("never substitutes a completed or different mission",()=>expect(resolveContinuation({...plan,missions:[{...mission,status:"completed"},{...mission,id:"other"}]})).toBeNull());
 it("does not invent unsupported destinations",()=>expect(resolveContinuation({...plan,missions:[{...mission,kind:"unknown"}]})).toBeNull());
 it("shows no next activity when the plan has none",()=>expect(resolveContinuation({...plan,next_action_id:null})).toBeNull());
});
