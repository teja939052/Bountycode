import {describe,it,expect} from "vitest";
import {coreCsStoryLabs,coreCsStoryBindings} from "./coreCsStoryLabs";
import {demoForLesson} from "./registry";
const oracle=(id:string,v:Record<string,number>):string=>{
 switch(id){
 case "corecs-select":return String(v.distinct?(v.third===70||v.third===85?2:3):3);
 case "corecs-foreign-key":return v.key===10||v.key===20?"Allowed":"Rejected";
 case "corecs-transaction":return String(v.start+v.commit*v.delta);
 case "corecs-fcfs":return String(v.a+v.b);
 case "corecs-paging":{let x=v.address,p=0;while(x>=2**v.bits){x-=2**v.bits;p++;}return p+","+x;}
 case "corecs-deadlock":return v.cycle?"Deadlock":"No deadlock";
 case "corecs-subnet":return String(256/2**(32-v.prefix));
 case "corecs-http":return ["Success","Redirection","Client error","Server error"][v.choice];
 case "corecs-route":return v.host>=128?"/25":"/24";
 case "corecs-unit-test":return String(v.min-1);
 case "corecs-ci":return String(v.build+v.test+v.pass*v.deploy);
 default:throw Error("Missing oracle");
 }
};
describe("Core CS story models",()=>{
 it("binds exact lesson IDs and expected default outputs",()=>{
  for(const [slug,id] of Object.entries(coreCsStoryBindings))expect(demoForLesson(slug)?.id).toBe(id);
  expect(coreCsStoryLabs.map(d=>d.trace(Object.fromEntries(d.controls.map(c=>[c.key,c.initial]))).at(-1)?.output)).toEqual(["3","Rejected","100","5","2,18","Deadlock","4","Client error","/25","4","9"]);
 });
 it("checks default and endpoint combinations against reference calculations",()=>{
  for(const d of coreCsStoryLabs){
   let cases:Record<string,number>[]=[{}];
   for(const c of d.controls)cases=cases.flatMap(v=>[...new Set([c.min,c.initial,c.max])].map(n=>({...v,[c.key]:n})));
   for(const v of cases){const before={...v};const frames=d.trace(v);expect(frames.at(-1)?.output,d.id).toBe(oracle(d.id,v));expect(frames).toEqual(d.trace(v));expect(frames.length).toBeLessThan(100);expect(v).toEqual(before);}
  }
 });
});
