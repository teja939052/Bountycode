import type {PredictionProjection} from "./modelPrediction";
import type {PracticeFrame} from "../../services/api/releasedPractice";
import {backtrackingExperiments} from "./backtrackingExperiments";
import {dsaSearchExperiments} from "./dsaSearchExperiments";
import {dsaPrefixExperiments} from "./dsaPrefixExperiments";
import {sqlExperiments} from "./sqlExperiments";
import {sqlProjectionExperiments} from "./sqlProjectionExperiments";
import {representationExperiments} from "./representationExperiments";
import {oopExperiments} from "./oopExperiments";
import {osExperiments} from "./osExperiments";
import {cnExperiments} from "./cnExperiments";
import {gitSeExperiments} from "./gitSeExperiments";
import {interviewExperiments} from "./interviewExperiments";
import {dbmsExperiments} from "./dbmsExperiments";
import {weightedGrowthExperiments} from "./weightedGrowthExperiment";
import {translationUnitExperiments} from "./translationUnitExperiment";
import {successivePercentageExperiments} from "./successivePercentageExperiment";
import {fixedWindowExperiments} from "./fixedWindowCapability";
import {variableWindowExperiments} from "./variableWindowCapability";
import {windowFrequencyExperiments} from "./windowFrequencyCapability";
import {cppObjectLifetimeExperiments} from "./cppObjectLifetimeExperiment";
import {dnsResolutionExperiments} from "./dnsResolutionExperiment";
import {cppRAIIExperiments} from "./cppRAIIExperiment";
import {dnsSiblingExperiments} from "./dnsSiblingExperiments";
import {kahnGraphExperiments} from "./kahnGraphExperiments";
import {sqlGroupCountExperiments} from "./sqlGroupCountExperiment";
import {pythonGeneratorExperiments} from "./pythonGeneratorExperiment";
import {cIntegerPromotionsExperiments} from "./cIntegerPromotionsExperiment";
import {breakEvenExperiments} from "./breakEvenExperiment";
import {pythonReferenceExperiments,javaReferenceExperiments,computationalThinkingExperiments,cStringExperiments,tcpAckExperiments,directionExperiments} from "./referenceSemanticsExperiments";
import {agreementExperiments} from "./agreementExperiments";
import {constraintExperiments} from "./constraintExperiments";
import {dataSufficiencyExperiments} from "./dataSufficiencyExperiments";
import {divisibilityExperiments} from "./divisibilityExperiments";
import {factorRelationExperiments} from "./factorRelationExperiments";
import {modularArithmeticExperiments} from "./modularArithmeticExperiments";
import {rationalQuantityExperiments} from "./rationalQuantityExperiments";
import {sequenceReasoningExperiments} from "./sequenceReasoningExperiments";
import {syllogismExperiments} from "./syllogismExperiments";
import {unitCostExperiments} from "./unitCostExperiment";
import {verbalEvidenceExperiments} from "./verbalEvidenceExperiments";

/** Public semantic recipes composed by the existing notebook player. A recipe
 * declares what the learner can do; assessment and release policy stay server owned. */
export type TeachingCapabilityProfile={
  engine:string;title:string;predictionLabel?:string;resultLabel?:string;predictionProjection?:PredictionProjection;
  fields:{key:string;label:string;initial:string;help:string}[];
};
export type TeachingCapabilityBinding={
  lessonId:string;recipeId:string;version:1;domain:string;interaction:"predict-edit-replay";
  provenance:"bounded-computed-model";assessmentAuthority:"server-only";
};
const recipes:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  ...backtrackingExperiments,...dsaSearchExperiments,...dsaPrefixExperiments,...sqlExperiments,...sqlProjectionExperiments,...representationExperiments,
  ...oopExperiments,...osExperiments,...cnExperiments,...gitSeExperiments,...interviewExperiments,...dbmsExperiments,...weightedGrowthExperiments,
  ...translationUnitExperiments,...successivePercentageExperiments,...fixedWindowExperiments,...variableWindowExperiments,...windowFrequencyExperiments,
  ...cppObjectLifetimeExperiments,...dnsResolutionExperiments,...cppRAIIExperiments,...dnsSiblingExperiments,...kahnGraphExperiments,...sqlGroupCountExperiments,...pythonGeneratorExperiments,...cIntegerPromotionsExperiments,...breakEvenExperiments,...pythonReferenceExperiments,...javaReferenceExperiments,...computationalThinkingExperiments,...cStringExperiments,...tcpAckExperiments,...directionExperiments,
...agreementExperiments,...constraintExperiments,...dataSufficiencyExperiments,...divisibilityExperiments,...factorRelationExperiments,...modularArithmeticExperiments,...rationalQuantityExperiments,...sequenceReasoningExperiments,...syllogismExperiments,...unitCostExperiments,...verbalEvidenceExperiments,
});
const domains:Readonly<Record<string,string>>=Object.freeze({
  ...Object.fromEntries(Object.keys(backtrackingExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(dsaSearchExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(dsaPrefixExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(sqlExperiments).map(id=>[id,"sql"])),
  ...Object.fromEntries(Object.keys(sqlProjectionExperiments).map(id=>[id,"sql"])),
  ...Object.fromEntries(Object.keys(representationExperiments).map(id=>[id,"programming"])),
  ...Object.fromEntries(Object.keys(oopExperiments).map(id=>[id,"oop"])),
  ...Object.fromEntries(Object.keys(osExperiments).map(id=>[id,"os"])),
  ...Object.fromEntries(Object.keys(cnExperiments).map(id=>[id,"cn"])),
  ...Object.fromEntries(Object.keys(gitSeExperiments).map(id=>[id,"git_se"])),
  ...Object.fromEntries(Object.keys(interviewExperiments).map(id=>[id,"interview"])),
  ...Object.fromEntries(Object.keys(dbmsExperiments).map(id=>[id,"dbms"])),
  ...Object.fromEntries(Object.keys(weightedGrowthExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(translationUnitExperiments).map(id=>[id,"c"])),
  ...Object.fromEntries(Object.keys(successivePercentageExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(fixedWindowExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(variableWindowExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(windowFrequencyExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(cppObjectLifetimeExperiments).map(id=>[id,"cpp"])),
  ...Object.fromEntries(Object.keys(dnsResolutionExperiments).map(id=>[id,"cn"])),
  ...Object.fromEntries(Object.keys(cppRAIIExperiments).map(id=>[id,"cpp"])),
  ...Object.fromEntries(Object.keys(dnsSiblingExperiments).map(id=>[id,"cn"])),
  ...Object.fromEntries(Object.keys(kahnGraphExperiments).map(id=>[id,"dsa"])),
  ...Object.fromEntries(Object.keys(sqlGroupCountExperiments).map(id=>[id,"sql"])),
  ...Object.fromEntries(Object.keys(pythonGeneratorExperiments).map(id=>[id,"python"])),
  ...Object.fromEntries(Object.keys(cIntegerPromotionsExperiments).map(id=>[id,"c"])),
  ...Object.fromEntries(Object.keys(breakEvenExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(pythonReferenceExperiments).map(id=>[id,"python"])),
  ...Object.fromEntries(Object.keys(javaReferenceExperiments).map(id=>[id,"java"])),
  ...Object.fromEntries(Object.keys(computationalThinkingExperiments).map(id=>[id,"ct"])),
  ...Object.fromEntries(Object.keys(cStringExperiments).map(id=>[id,"c"])),
  ...Object.fromEntries(Object.keys(tcpAckExperiments).map(id=>[id,"cn"])),
  ...Object.fromEntries(Object.keys(directionExperiments).map(id=>[id,"reasoning"])),
  ...Object.fromEntries(Object.keys(agreementExperiments).map(id=>[id,"verbal"])),
  ...Object.fromEntries(Object.keys(constraintExperiments).map(id=>[id,"reasoning"])),
  ...Object.fromEntries(Object.keys(dataSufficiencyExperiments).map(id=>[id,"reasoning"])),
  ...Object.fromEntries(Object.keys(divisibilityExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(factorRelationExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(modularArithmeticExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(rationalQuantityExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(sequenceReasoningExperiments).map(id=>[id,"reasoning"])),
  ...Object.fromEntries(Object.keys(syllogismExperiments).map(id=>[id,"reasoning"])),
  ...Object.fromEntries(Object.keys(unitCostExperiments).map(id=>[id,"quant"])),
  ...Object.fromEntries(Object.keys(verbalEvidenceExperiments).map(id=>[id,"verbal"])),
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
type TeachingSnapshot={
  title:string;detail:string;source_line?:number;visual?:PracticeFrame["visual"];
  cells:{label:string;value:string}[];headers?:string[];rows?:unknown[][];rowIds?:string[];stage?:string;
  graph?:{n:number;edges:[number,number][];active:number;visited:number[];directed?:boolean};coordinate?:{x:number;y:number};
};
function displayValue(value:unknown):string {
  if(value===null)return "NULL";
  if(value===undefined)return "—";
  if(typeof value==="string")return value;
  if(typeof value==="number"||typeof value==="boolean")return String(value);
  return JSON.stringify(value);
}
export function toTeachingFrames(frames:TeachingSnapshot[],label="Computed teaching state"):PracticeFrame[] {
  return frames.map(frame=>{
    const visuals:NonNullable<PracticeFrame["visuals"]>=[];
    if(frame.headers?.length&&frame.rows){
      visuals.push({kind:"table",label,headers:frame.headers,rows:frame.rows.map(row=>row.map(displayValue)),...(frame.rowIds?{row_ids:frame.rowIds}:{}),...(frame.stage?{stage:frame.stage}:{})});
    }
    if(frame.graph){
      const graph=frame.graph;
      visuals.push({kind:"network",directed:graph.directed===true,edges:graph.edges.map(([from,to])=>({from:String(from),to:String(to)})),nodes:Array.from({length:graph.n},(_,index)=>{
        const angle=-Math.PI/2+2*Math.PI*index/graph.n;
        const visited=graph.visited.includes(index);
        return {id:String(index),label:String(index),x:180+130*Math.cos(angle),y:105+78*Math.sin(angle),status:index===graph.active?"active":visited?"checked":"idle"};
      })});
    }
    if(frame.coordinate){
      const {x,y}=frame.coordinate;
      visuals.push({kind:"coordinates",x,y,extent:Math.max(1,Math.abs(x),Math.abs(y))});
    }
    return {layout:"relation",caption:frame.title+". "+frame.detail,cells:frame.cells,source_line:frame.source_line,
      ...(frame.visual?{visual:frame.visual}:{}),...(visuals.length?{visuals}:{})};
  });
}
