import { describe, expect, it } from "vitest";

import {initialValues,updateControl} from "./contracts";
import {goldenLabs,goldenBindings} from "./goldenLabs";
import {demoForLesson} from "./registry";

const last=(id:string,v:Record<string,number>)=>goldenLabs.find(d=>d.id===id)!.trace(v).at(-1)?.output;
describe("Golden 20 visual contracts",()=>{
 it("binds every authored lesson to an actual registered model",()=>{
  expect(Object.keys(goldenBindings)).toHaveLength(20);
  for(const [slug,id] of Object.entries(goldenBindings))expect(demoForLesson(slug)?.id,slug).toBe(id);
  expect(demoForLesson("java-05-loops")?.id).toBe("golden-exclusive-loop");
   expect(demoForLesson("java-06-arrays")?.id).toBe("arrays");
 });
 it("has deterministic, bounded, nonempty snapshots under default and control boundaries",()=>{
  for(const d of goldenLabs){
   const values=initialValues(d);
   const cases=[values,...d.controls.flatMap(c=>[updateControl(d,values,c.key,c.min),updateControl(d,values,c.key,c.max)])];
   for(const v of cases){const frames=d.trace(v);expect(frames.length,d.id).toBeGreaterThan(0);expect(frames.length,d.id).toBeLessThan(100);expect(frames).toEqual(d.trace(v));expect(frames.at(-1)?.output,d.id).toBeDefined();}
  }
 });
 it("handles empty ranges, copies, aliasing, negative windows and duplicate joins",()=>{
  expect(last("golden-exclusive-loop",{start:7,stop:7,stride:1})).toBe("none");
  expect(last("golden-exclusive-loop",{start:2,stop:7,stride:2})).toBe("2,4,6");
  expect(last("golden-java-copy",{start:4,next:8,ref:0})).toBe("4");
  expect(last("golden-java-copy",{start:4,next:8,ref:1})).toBe("8");
  expect(last("golden-python-alias",{initial:1,replacement:9,copy:1})).toBe("1");
  expect(last("golden-python-alias",{initial:1,replacement:9,copy:0})).toBe("9");
  expect(last("golden-window",{a:-5,b:-2,d:-4,e:-3,k:2})).toBe("-6");
  expect(last("golden-inner-join",{matches:3,second:2})).toBe("5");
  expect(last("golden-inner-join",{matches:0,second:0})).toBe("0");
 });
 it("checks round robin, DNS cache and reasoning counterexamples",()=>{
  expect(last("golden-round-robin",{a:5,b:3,d:1,q:2})).toBe("C,B,A");
  expect(last("golden-round-robin",{a:5,b:3,d:1,q:3})).toBe("B,C,A");
  expect(last("golden-dns",{cached:1})).toBe("0");
  expect(last("golden-dns",{cached:0})).toBe("3");
  expect(last("golden-ratio",{units:50,a:2,b:3})).toBe("100");
  expect(last("golden-syllogism",{overlap:0})).toBe("no");
  expect(last("golden-syllogism",{overlap:1})).toBe("yes");
  expect(last("golden-vocabulary",{passage:2})).toBe("very clean");
 });
});
