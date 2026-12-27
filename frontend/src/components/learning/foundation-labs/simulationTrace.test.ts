import {describe,it,expect} from "vitest";
import {buildTrace,sampleTrace,unlockedStep,ghostFor} from "./simulationTrace";
import {beginnerQuizLabs,reassign,direction} from "./beginnerQuizLabs";
import {initialValues,updateControl} from "./contracts";
describe("deterministic simulation architecture",()=>{
 it("generates identical snapshots for every bounded pilot case",()=>{
  for(const demo of beginnerQuizLabs){const defaults=initialValues(demo);for(const v of [defaults,...demo.controls.flatMap(c=>[updateControl(demo,defaults,c.key,c.min),updateControl(demo,defaults,c.key,c.max)])]){
   const trace=buildTrace(demo,v);expect(buildTrace(demo,v)).toEqual(trace);
   for(let i=0;i<trace.length;i++){expect(sampleTrace(trace,i,trace.length-1,false).current.step).toBe(i)}
  }}
 });
 it("never exposes uncommitted future states by seeking",()=>{
  const trace=buildTrace(reassign,initialValues(reassign));const cap=unlockedStep(trace,0,false);
  const sample=sampleTrace(trace,100,cap,true);expect(sample.current.step).toBe(0);expect(sample.prediction).toBeUndefined();expect(sample.after).toEqual(sample.before);
 });
 it("changes watchers only at the shared commit phase and supports reverse seek",()=>{
  const t=buildTrace(reassign,initialValues(reassign));
  expect(sampleTrace(t,.84,1,false).current.watch[0].value).toBe("4");
  expect(sampleTrace(t,.85,1,false).current.watch[0].value).toBe("6");
  expect(sampleTrace(t,0,1,false).current.watch[0].value).toBe("4");
  expect(sampleTrace(t,1,1,false).current.watch[0].value).toBe("6");
 });
 it("compares only committed wrong predictions; preserves explicit visual bindings",()=>{
  const t=buildTrace(direction,initialValues(direction)),q=t[1].frame.prediction;
  expect(ghostFor(q,"b",false)).toBeNull();expect(ghostFor(q,"a",true)).toBeNull();
  expect(ghostFor(q,"b",true)?.visual?.target).toBe("b");
 });
});
