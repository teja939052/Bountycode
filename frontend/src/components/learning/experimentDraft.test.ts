import {describe,expect,it} from "vitest";
import {decodeExperimentDraft,encodeExperimentDraft,experimentDraftKey,experimentSignature,type ExperimentDraft} from "./experimentDraft";
import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

const profile:TeachingCapabilityProfile={engine:"fixedWindow",title:"Rolling",fields:[{key:"a",initial:"0",label:"Values",help:"Edit"}]};
const draft:ExperimentDraft={inputs:{a:"1"},lastInputs:{a:"1"},comparisonInputs:null,prediction:"1",revealed:true,signature:experimentSignature([1,2]),cursor:{index:1,speed:2}};
describe("formative experiment draft boundary",()=>{
 it("stores only typed student drafts and composition identity",()=>{
  const raw=encodeExperimentDraft(profile,draft)!;
  expect(decodeExperimentDraft(profile,raw)).toEqual(draft);
  expect(JSON.parse(raw)).not.toHaveProperty("result");
  expect(JSON.parse(raw)).not.toHaveProperty("frames");
  expect(JSON.parse(raw)).not.toHaveProperty("score");
  expect(decodeExperimentDraft({...profile,title:"Changed"},raw)).toBeNull();
  expect(experimentSignature([1,2])).not.toEqual(experimentSignature([2,1]));
 });
 it("rejects invalid or stale data, out-of-contract input and reveal bypass",()=>{
  const raw=JSON.parse(encodeExperimentDraft(profile,draft)!);
  for(const invalid of [
   {...raw,inputs:{a:"x".repeat(257)}},{...raw,inputs:{a:"1",unknown:"private"}},{...raw,inputs:{a:"2"}},
   {...raw,prediction:" "},{...raw,lastInputs:null},{...raw,cursor:{index:-1,speed:1.5}},
   {...raw,cursor:{index:1,speed:5}},{...raw,schema:9},{...raw,signature:"invalid!"}
  ])expect(decodeExperimentDraft(profile,JSON.stringify(invalid))).toBeNull();
  expect(decodeExperimentDraft(profile,"not JSON")).toBeNull();
  expect(decodeExperimentDraft(profile," ".repeat(20000))).toBeNull();
 });
 it("keys the local draft to the authenticated session, version, step, and revision",()=>{
  const session={student_id:"a",session_id:"session",lesson_id:"lesson",version:"1",revision:0,current_step_index:0};
  for(const change of [{student_id:"b"},{session_id:"other"},{lesson_id:"other"},{version:"2"},{revision:1},{current_step_index:1}]){
   expect(experimentDraftKey({...session,...change})).not.toBe(experimentDraftKey(session));
  }
 });
});
