import {describe,it,expect} from "vitest";
import {placementStoryLabs,placementStoryBindings} from "./placementStoryLabs";
import {demoForLesson} from "./registry";
const oracle=(id:string,v:Record<string,number>):string=>{
 switch(id){
 case "placement-percent":return String(v.base*100*v.rate/100);
 case "placement-profit":return ((v.selling-200)*100/200)+"%";
 case "placement-compound":return String(v.principal*1000*(100+v.rate)**2/10000);
 case "placement-workers":return String(12/v.workers);
 case "placement-relative-speed":return v.distance+" hours";
 case "placement-probability":{let a=v.red,b=v.red+v.blue;for(let k=a;k>=1;k--)if(a%k===0&&b%k===0)return (a/k)+"/"+(b/k);throw Error("no divisor");}
 case "placement-gcd":{for(let k=Math.min(v.a,v.b);k>=1;k--)if(v.a%k===0&&v.b%k===0)return String(k);throw Error("no divisor");}
 case "placement-series":return String(v.start+4*v.diff);
 case "placement-direction":return (v.east-v.west)+" m";
 case "placement-agreement":return v.plural?"are":"is";
 default:throw Error("Missing oracle");
 }
};
describe("Placement story models",()=>{
 it("binds exact lesson IDs and expected default outputs",()=>{
  for(const [slug,id] of Object.entries(placementStoryBindings))expect(demoForLesson(slug)?.id).toBe(id);
  expect(placementStoryLabs.map(d=>d.trace(Object.fromEntries(d.controls.map(c=>[c.key,c.initial]))).at(-1)?.output)).toEqual(["30","25%","1210","4","2 hours","1/4","6","16","3 m","is"]);
 });
 it("replays the five aptitude mission transfer inputs",()=>{
  const cases = [
   ["aptitude.percentage.fundamentals.01", {rate:25}, "50"],
   ["aptitude.profit_loss.01", {selling:240}, "20%"],
   ["aptitude.compound_interest.01", {rate:20}, "1440"],
   ["aptitude.combined_work.01", {workers:4}, "3"],
   ["aptitude.relative_speed.01", {distance:3}, "3 hours"],
  ] as const;
  for(const [slug,patch,expected] of cases){
   const demo=demoForLesson(slug)!;
   const values={...Object.fromEntries(demo.controls.map(c=>[c.key,c.initial])),...patch};
   expect(demo.trace(values).at(-1)?.output,slug).toBe(expected);
  }
 });
 it("checks all default and endpoint combinations against reference calculations",()=>{
  for(const d of placementStoryLabs){
   let cases:Record<string,number>[]=[{}];
   for(const c of d.controls)cases=cases.flatMap(v=>[...new Set([c.min,c.initial,c.max])].map(n=>({...v,[c.key]:n})));
   for(const v of cases){const before={...v};const frames=d.trace(v);expect(frames.at(-1)?.output,d.id).toBe(oracle(d.id,v));expect(frames).toEqual(d.trace(v));expect(frames.length).toBeLessThan(100);expect(v).toEqual(before);}
  }
 });
});
