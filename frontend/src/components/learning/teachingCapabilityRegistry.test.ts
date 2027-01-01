import {expect,it} from "vitest";
import {engineNames} from "../bc2/content_enrichment_v2/engines.mjs";
import {capabilityBinding,capabilityProfiles,validateTeachingCapability,toTeachingFrames} from "./teachingCapabilityRegistry";
import {backtrackingExperiments} from "./backtrackingExperiments";
import {sqlExperiments} from "./sqlExperiments";
import {representationExperiments} from "./representationExperiments";
import {oopExperiments} from "./oopExperiments";
import {dbmsExperiments} from "./dbmsExperiments";

it("composes each exact domain profile through the existing registry with server-only assessment authority",()=>{
  const sets=[backtrackingExperiments,sqlExperiments,representationExperiments,oopExperiments,dbmsExperiments];
  const expected=Object.keys(Object.assign({},...sets)).sort();
  expect(Object.keys(capabilityProfiles()).sort()).toEqual(expected);
  for(const [lessonId,profile] of Object.entries(capabilityProfiles())){
    expect(validateTeachingCapability(profile,engineNames)).toEqual([]);
    expect(engineNames).toContain(profile.engine);
    expect(capabilityBinding(lessonId)).toMatchObject({lessonId,recipeId:profile.engine,version:1,interaction:"predict-edit-replay",provenance:"bounded-computed-model",assessmentAuthority:"server-only"});
    expect(new Set(profile.fields.map(field=>field.key)).size).toBe(profile.fields.length);
  }
});
it("rejects missing and ambiguous public capability definitions",()=>{
  expect(validateTeachingCapability({engine:"unregistered",title:" ",fields:[]},engineNames)).toEqual(["unknown-engine","missing-title","missing-inputs"]);
  expect(validateTeachingCapability({engine:"scan",title:"Scan",fields:[
    {key:"x",label:"X",initial:"1",help:"Value."},{key:"x",label:"Y",initial:"2",help:"Value."},
  ]},engineNames)).toEqual(["duplicate-input-key"]);
  expect(capabilityBinding("coding.classes")).toBeUndefined();
});
it("converts semantic snapshots once into the existing notebook frame contract",()=>{
  expect(toTeachingFrames([{title:"Update",detail:"A changes.",source_line:2,cells:[{label:"A",value:"1"}],visual:{kind:"network",nodes:[{id:"a",label:"A",x:0,y:0}],edges:[],directed:false}}])).toEqual([{
    layout:"relation",caption:"Update. A changes.",source_line:2,cells:[{label:"A",value:"1"}],
    visual:{kind:"network",nodes:[{id:"a",label:"A",x:0,y:0}],edges:[],directed:false},
  }]);
});
