// Formative browser-tab draft only. Never persists results, frames, scores or mastery.
import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

export type ExperimentCursor={index:number;speed:number};
export type ExperimentDraft={
  inputs:Record<string,string>;prediction:string;
  lastInputs:Record<string,string>|null;comparisonInputs:Record<string,string>|null;
  revealed:boolean;signature:string|null;cursor:ExperimentCursor;
};
const MAX_DRAFT=16384;
const speeds=[0.5,1,1.5,2];
export const defaultExperimentCursor:ExperimentCursor={index:0,speed:1.5};
export function experimentDraftKey(session:{session_id:string;student_id:string;lesson_id:string;version:string;revision:number;current_step_index:number}){
  return "bountycode.formative-draft.v1:"+JSON.stringify([session.student_id,session.session_id,session.lesson_id,session.version,session.current_step_index,session.revision]);
}
function profileIdentity(profile:TeachingCapabilityProfile){
  return JSON.stringify([profile.engine,profile.title,profile.predictionLabel,profile.resultLabel,profile.predictionProjection,profile.fields,...(profile.predictionFormat?[profile.predictionFormat]:[])]);
}
export function sameInputs(a:Record<string,string>,b:Record<string,string>,profile:TeachingCapabilityProfile){
  return profile.fields.every(field=>a[field.key]===b[field.key]);
}
function inputsFrom(value:unknown,profile:TeachingCapabilityProfile):Record<string,string>|null{
  if(!value||typeof value!=="object"||Array.isArray(value)||Object.keys(value).length!==profile.fields.length)return null;
  const record=value as Record<string,unknown>;
  const entries=profile.fields.map(field=>[field.key,Object.prototype.hasOwnProperty.call(record,field.key)?record[field.key]:undefined] as const);
  if(entries.some(([,v])=>typeof v!=="string"||v.length>256))return null;
  return Object.fromEntries(entries) as Record<string,string>;
}
function valueRecord(value:unknown):Record<string,unknown>|null{
  return value&&typeof value==="object"&&!Array.isArray(value)?value as Record<string,unknown>:null;
}
export function encodeExperimentDraft(profile:TeachingCapabilityProfile,draft:ExperimentDraft){
  const value=JSON.stringify({schema:1,profile:profileIdentity(profile),...draft});
  return value.length<=MAX_DRAFT?value:null;
}
export function decodeExperimentDraft(profile:TeachingCapabilityProfile,raw:string|null):ExperimentDraft|null{
  if(!raw||raw.length>MAX_DRAFT)return null;
  try{
    const data=valueRecord(JSON.parse(raw));
    if(!data||data.schema!==1||data.profile!==profileIdentity(profile))return null;
    const inputs=inputsFrom(data.inputs,profile);
    const lastInputs=data.lastInputs===null?null:inputsFrom(data.lastInputs,profile);
    const comparisonInputs=data.comparisonInputs===null?null:inputsFrom(data.comparisonInputs,profile);
    const cursor=valueRecord(data.cursor);
    if(!inputs||(data.lastInputs!==null&&!lastInputs)||(data.comparisonInputs!==null&&!comparisonInputs)||
      typeof data.prediction!=="string"||data.prediction.length>256||typeof data.revealed!=="boolean"||
      (data.revealed&&(!lastInputs||!sameInputs(inputs,lastInputs,profile)||!data.prediction.trim()))||
      (comparisonInputs&&!lastInputs)||
      (data.signature!==null&&(typeof data.signature!=="string"||!/^[-a-f0-9]{1,40}$/.test(data.signature)))||
      !cursor||typeof cursor.index!=="number"||!Number.isSafeInteger(cursor.index)||cursor.index<0||cursor.index>10000||
      typeof cursor.speed!=="number"||!speeds.includes(cursor.speed))return null;
    return {inputs,prediction:data.prediction,lastInputs,comparisonInputs,revealed:data.revealed,signature:data.signature as string|null,cursor:{index:cursor.index,speed:cursor.speed}};
  }catch{return null;}
}
// Non-authoritative stale-content guard, not a security digest. The complete
// bounded model is re-executed; only the index is carried over, never states.
export function experimentSignature(value:unknown){
  const json=JSON.stringify(value);let a=2166136261,b=5381;
  for(let i=0;i<json.length;i++){const c=json.charCodeAt(i);a=Math.imul(a^c,16777619);b=Math.imul(b,33)^c;}
  return (a>>>0).toString(16)+"-"+(b>>>0).toString(16)+"-"+json.length.toString(16);
}
export function readExperimentDraft(key:string|undefined,profile:TeachingCapabilityProfile){
  try{return key?decodeExperimentDraft(profile,sessionStorage.getItem(key)):null;}catch{return null;}
}
export function writeExperimentDraft(key:string|undefined,profile:TeachingCapabilityProfile,draft:ExperimentDraft){
  if(!key)return false;
  try{const raw=encodeExperimentDraft(profile,draft);if(!raw){sessionStorage.removeItem(key);return false;}sessionStorage.setItem(key,raw);return true;}catch{return false;}
}
