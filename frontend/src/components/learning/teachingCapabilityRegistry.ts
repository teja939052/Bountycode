import type {PracticeFrame} from "../../services/api/releasedPractice";
import {backtrackingExperiments} from "./backtrackingExperiments";
import {sqlExperiments} from "./sqlExperiments";
import {representationExperiments} from "./representationExperiments";
import {oopExperiments} from "./oopExperiments";
import {dbmsExperiments} from "./dbmsExperiments";

/** Public semantic recipes composed by the existing notebook player. A recipe
 * declares what the learner can do; assessment and release policy stay server owned. */
export type TeachingCapabilityProfile={
  engine:string;title:string;predictionLabel?:string;resultLabel?:string;
  fields:{key:string;label:string;initial:string;help:string}[];
};
export type TeachingCapabilityBinding={
  lessonId:string;recipeId:string;version:1;domain:string;interaction:"predict-edit-replay";
  provenance:"bounded-computed-model";assessmentAuthority:"server-only";
};
const recipes:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  ...backtrackingExperiments,...sqlExperiments,...representationExperiments,
  ...oopExperiments,...dbmsExperiments,
});
const domains:Readonly<Record<string,string>>=Object.freeze({
  ...Object.fromEntries(Object.keys(backtrackingExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(sqlExperiments).map(id=>[id,"sql"])),
  ...Object.fromEntries(Object.keys(representationExperiments).map(id=>[id,"programming"])),
  ...Object.fromEntries(Object.keys(oopExperiments).map(id=>[id,"oop"])),
  ...Object.fromEntries(Object.keys(dbmsExperiments).map(id=>[id,"dbms"])),
});
export function capabilityProfile(lessonId:string){return recipes[lessonId];}
export function capabilityBinding(lessonId:string):TeachingCapabilityBinding|undefined {
  const profile=recipes[lessonId];
  if(!profile)return undefined;
  return {lessonId,recipeId:profile.engine,version:1,domain:domains[lessonId],interaction:"predict-edit-replay",provenance:"bounded-computed-model",assessmentAuthority:"server-only"};
}
export function capabilityProfiles(){return recipes;}
export function validateTeachingCapability(profile:TeachingCapabilityProfile,engines:readonly string[]):string[] {
  const errors:string[]=[];
  if(!profile.engine||!engines.includes(profile.engine))errors.push("unknown-engine");
  if(!profile.title.trim())errors.push("missing-title");
  if(!profile.fields.length)errors.push("missing-inputs");
  const keys=new Set<string>();
  for(const field of profile.fields){
    if(keys.has(field.key))errors.push("duplicate-input-key");
    keys.add(field.key);
    if(!field.label.trim()||!field.help.trim())errors.push("incomplete-input-definition");
  }
  return errors;
}
export function toTeachingFrames(frames:{title:string;detail:string;source_line?:number;visual?:PracticeFrame["visual"];cells:{label:string;value:string}[]}[]):PracticeFrame[] {
  return frames.map(frame=>({layout:"relation",caption:frame.title+". "+frame.detail,cells:frame.cells,source_line:frame.source_line,...(frame.visual?{visual:frame.visual}:{})}));
}
