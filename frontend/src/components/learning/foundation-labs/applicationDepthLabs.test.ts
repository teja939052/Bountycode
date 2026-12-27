import {describe,it,expect} from "vitest";
import {applicationDepthLabs,applicationDepthBindings} from "./applicationDepthLabs";
import type {Demo} from "./contracts";
function reference(id:string,v:Record<string,number>){
 switch(id){
  case "application-min-heap":return [v.a,v.b,v.c,v.d].sort((a,b)=>a-b).slice(0,2).join(", ");
  case "application-list-reversal":return Array.from({length:v.length},(_,i)=>v.start+v.length-1-i).join(" → ");
  case "application-dependent-loops":return String(v.n*(v.n+1)/2);
  case "application-having-count":return String([v.a,v.b,v.c].filter(x=>x>=v.threshold).length);
  case "application-null-comparison":return String([v.a,v.b].filter(x=>v.equals?x===v.target:x!==v.target).length);
  case "application-mixture":return String(Number(((v.a*v.x+v.b*v.y)/(v.a+v.b)).toFixed(2)))+"%";
  default:throw Error(id);
 }
}
function cases(d:Demo){return d.controls.reduce<Record<string,number>[]>((rows,c)=>rows.flatMap(row=>[...new Set([c.min,c.initial,c.max])].map(value=>({...row,[c.key]:value}))),[{}]);}
describe("application depth interactive labs",()=>{
 it("binds exactly six distinct authored lessons",()=>{expect(Object.keys(applicationDepthBindings)).toHaveLength(6);expect(new Set(Object.values(applicationDepthBindings)).size).toBe(6);expect(applicationDepthLabs.map(d=>d.id).sort()).toEqual(Object.values(applicationDepthBindings).sort());});
 for(const d of applicationDepthLabs)it(d.id+" matches reference with deterministic independent states",()=>{
  for(const v of cases(d)){
   const f=d.trace(v);expect(f.length).toBeGreaterThan(1);expect(f.length).toBeLessThanOrEqual(80);
   expect(f.at(-1)?.output).toBe(reference(d.id,v));expect(d.trace(v)).toEqual(f);
   for(const row of f){expect(row.cells.length).toBeGreaterThan(0);expect(new Set(row.cells.map(c=>c.label)).size).toBe(row.cells.length);expect(row.cells.every(c=>typeof c.value==="string"&&c.value.length>0)).toBe(true);}
   f[0].cells[0].value="mutated";expect(d.trace(v)[0].cells[0].value).not.toBe("mutated");
  }
 });
});
