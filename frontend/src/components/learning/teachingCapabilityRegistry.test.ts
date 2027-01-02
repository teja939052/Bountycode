import {expect,it} from "vitest";
import {engineNames} from "../bc2/content_enrichment_v2/engines.mjs";
import {capabilityBinding,capabilityProfiles,validateTeachingCapability,toTeachingFrames} from "./teachingCapabilityRegistry";
import {backtrackingExperiments} from "./backtrackingExperiments";
import {dsaSearchExperiments} from "./dsaSearchExperiments";
import {dsaPrefixExperiments} from "./dsaPrefixExperiments";
import {sqlExperiments} from "./sqlExperiments";
import {sqlProjectionExperiments} from "./sqlProjectionExperiments";
import {osExperiments} from "./osExperiments";
import {cnExperiments} from "./cnExperiments";
import {gitSeExperiments} from "./gitSeExperiments";
import {interviewExperiments} from "./interviewExperiments";
import {representationExperiments} from "./representationExperiments";
import {oopExperiments} from "./oopExperiments";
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

it("composes each exact domain profile through the existing registry with server-only assessment authority",()=>{
  const sets=[backtrackingExperiments,dsaSearchExperiments,dsaPrefixExperiments,sqlExperiments,sqlProjectionExperiments,osExperiments,cnExperiments,gitSeExperiments,interviewExperiments,representationExperiments,oopExperiments,dbmsExperiments,weightedGrowthExperiments,translationUnitExperiments,successivePercentageExperiments,fixedWindowExperiments,variableWindowExperiments,windowFrequencyExperiments,cppObjectLifetimeExperiments,dnsResolutionExperiments,cppRAIIExperiments,dnsSiblingExperiments,kahnGraphExperiments,sqlGroupCountExperiments,pythonGeneratorExperiments,cIntegerPromotionsExperiments,breakEvenExperiments,pythonReferenceExperiments,javaReferenceExperiments,computationalThinkingExperiments,cStringExperiments,tcpAckExperiments,directionExperiments,agreementExperiments,constraintExperiments,dataSufficiencyExperiments,divisibilityExperiments,factorRelationExperiments,modularArithmeticExperiments,rationalQuantityExperiments,sequenceReasoningExperiments,syllogismExperiments,unitCostExperiments,verbalEvidenceExperiments];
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
it("preserves tabular rows and graph state as accessible visual projections",()=>{
  const frames=toTeachingFrames([{title:"Traverse",detail:"Visit node 1.",cells:[],
    headers:["Node","Parent"],rows:[[0,null],[1,0]],rowIds:["root","child"],stage:"Queue update",
    graph:{n:2,edges:[[0,1]],active:1,visited:[0,1]},coordinate:{x:-2,y:3},
  }],"Traversal state");
  expect(frames[0].visuals).toEqual([
    {kind:"table",label:"Traversal state",headers:["Node","Parent"],rows:[["0","NULL"],["1","0"]],row_ids:["root","child"],stage:"Queue update"},
    {kind:"network",directed:false,edges:[{from:"0",to:"1"}],nodes:[
      {id:"0",label:"0",x:180+130*Math.cos(-Math.PI/2),y:105+78*Math.sin(-Math.PI/2),status:"checked"},
      {id:"1",label:"1",x:180+130*Math.cos(Math.PI/2),y:105+78*Math.sin(Math.PI/2),status:"active"},
    ]},
    {kind:"coordinates",x:-2,y:3,extent:3},
  ]);
});

it("preserves directed topological edges rather than rendering an undirected graph",()=>{
 const [frame]=toTeachingFrames([{title:"Emit vertex",detail:"Advance the queue.",cells:[],graph:{n:2,edges:[[0,1]],active:0,visited:[0],directed:true}}]);
 expect(frame.visuals?.[0]).toMatchObject({kind:"network",directed:true,edges:[{from:"0",to:"1"}]});
});
