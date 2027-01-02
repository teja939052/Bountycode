// @vitest-environment node
import {describe,it,expect} from "vitest";
import {readFileSync} from "node:fs";
import {rolloutActivities,rolloutActivityModels} from "./rolloutActivityRegistry";
import {initialValues,updateControl} from "./contracts";

const source=JSON.parse(readFileSync(new URL("../../../../../backend/app/data/intake/cresnel_v1/rollout_activity_bindings_v1.json",import.meta.url),"utf8"));
const expectedDefaults:Record<string,string[]>={
 quant:["96","242","360","200","100","2","6","0.25","5","6","15","25","30","160","A","24","4","27","30","26","6","2","6","36","2"],
 reasoning:["0","5","South","counterexample","yes","disjoint","P","valid","14","valid","valid","valid","counterexample","consistent","counterexample"],
 sql:["A","0","A","1","1","1","3","4","invalid"],
 dbms:["4","3","accepted","neither","dirty read","both"],
 os:["cycle","no circular wait","2","703","wait","1","accessible through name","metadata","1","HE"],
 cn:["reuse cache","retrieve","continue","renewed","deny"],
 oop:["rejected","rejected","woof","woof","combustion start","Total: 42","counterexample","contract violated","rejected","close invoked"],
 verbal:["agrees","agrees","coherent","coherent","fits","fits","fits","fits","fits","fits"],
 hr:["fits","fits","fits","fits","fits","fits"]
};
describe("source-bound rollout labs",()=>{
 it("maps every one of the 96 exact backend model IDs into the shared runtime",()=>{
  expect(rolloutActivities).toHaveLength(96);
  expect(Object.keys(rolloutActivityModels).sort()).toEqual(Object.values(source.bindings).map((x:any)=>x.model_id).sort());
 });
 it("checks independent expected default output for every concept",()=>{
  for(const [domain,expected] of Object.entries(expectedDefaults)){
   const models=rolloutActivities.filter(d=>d.id.startsWith("rollout-"+domain+"-"));
   expect(models.length,domain).toBe(expected.length);
   models.forEach((d,i)=>expect(d.trace(initialValues(d)).at(-1)?.output,d.id).toBe(expected[i]));
  }
 });
 it("checks deterministic bounded frames at control edges and combinations",()=>{
  for(const d of rolloutActivities){
   const defaults=initialValues(d);
   const variants=[defaults,...d.controls.flatMap(c=>[updateControl(d,defaults,c.key,c.min),updateControl(d,defaults,c.key,c.max)]),
    Object.fromEntries(d.controls.map(c=>[c.key,c.min])),Object.fromEntries(d.controls.map(c=>[c.key,c.max]))];
   for(const values of variants){
    const frames=d.trace(values);
    expect(frames.length,d.id).toBeGreaterThanOrEqual(2);
    expect(frames.length,d.id).toBeLessThan(100);
    expect(frames,d.id).toEqual(d.trace(values));
    expect(frames.at(-1)?.output,d.id).toBeTruthy();
    for(const frame of frames){
     expect(frame.title&&frame.narration&&frame.cells.length,d.id).toBeTruthy();
     expect(JSON.stringify(frame),d.id).not.toMatch(/NaN|Infinity|undefined/);
    }
   }
   // At least one control alters the trace.
   expect(variants.some(v=>JSON.stringify(d.trace(v))!==JSON.stringify(d.trace(defaults))),d.id).toBe(true);
  }
 });
});
