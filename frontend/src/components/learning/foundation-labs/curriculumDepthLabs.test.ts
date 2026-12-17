import {describe,it,expect} from "vitest";
import {curriculumDepthLabs,curriculumDepthBindings} from "./curriculumDepthLabs";
import type {Demo} from "./contracts";
function cases(d:Demo):Record<string,number>[]{
 return d.controls.reduce<Record<string,number>[]>((rows,c)=>rows.flatMap(row=>[...new Set([c.min,c.initial,c.max])].map(v=>({...row,[c.key]:v}))),[{}]);
}
function reference(id:string,v:Record<string,number>):string{
 switch(id){
  case "depth-dfs":{
   const edges=v.extra?[[0,1],[0,2],[1,3],[2,3]]:[[0,1],[0,2],[1,3]];
   const seen:number[]=[];
   function visit(n:number){if(seen.includes(n))return;seen.push(n);for(let j=0;j<4;j++)if(edges.some(([a,b])=>(a===n&&b===j)||(b===n&&a===j)))visit(j);}
   visit(v.start);return seen.map(n=>"ABCD"[n]).join(" ");
  }
  case "depth-queens":return Math.abs(v.first-v.trial)<=1?"Conflict":"Safe";
  case "depth-normalization":return "1";
  case "depth-indexes":{
   let a=[2,4,6,8,10,12,14],n=0;
   while(a.length){const m=Math.floor((a.length-1)/2),x=a[m];n++;if(x===v.target)break;a=x>v.target?a.slice(0,m):a.slice(m+1);}
   return String(n);
  }
  case "depth-averages":return String(Math.round((v.a+v.b+v.c+(v.extra?v.d:0))/(3+v.extra)*100)/100);
  case "depth-family-links":return v.reverse?"Grandchild":v.maternal?"Maternal grandmother":"Paternal grandmother";
  default:throw Error("Unknown model");
 }
}
describe("curriculum depth models",()=>{
 it("binds seven unique lesson IDs to the six new models and existing sorting model",()=>{
  expect(Object.keys(curriculumDepthBindings)).toHaveLength(7);
  expect(new Set(Object.values(curriculumDepthBindings)).size).toBe(7);
  expect(curriculumDepthLabs.map(d=>d.id).sort()).toEqual(Object.values(curriculumDepthBindings).filter(x=>x!=="bubble-sort").sort());
 });
 for(const d of curriculumDepthLabs)it(d.id+" matches reference and preserves independent snapshots",()=>{
  for(const v of cases(d)){
   const frames=d.trace(v);
   expect(frames.length).toBeGreaterThan(0);
   expect(frames[frames.length-1].output).toBe(reference(d.id,v));
   expect(d.trace(v)).toEqual(frames);
   for(const f of frames){
    expect(new Set(f.cells.map(c=>c.label)).size).toBe(f.cells.length);
    expect(f.cells.every(c=>typeof c.value==="string")).toBe(true);
   }
  }
 });
});
