import {describe,it,expect} from "vitest";
import {aggregateResult,setResult,rankResult,sqlAnd,sqlOr,sqlNot,joinResult,sqlOperationBindings,sqlOperationLabs} from "./sqlOperationLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
describe("Reusable SQL operation labs",()=>{
 it("binds 24 exact authored lessons to distinct models",()=>{
  expect(Object.keys(sqlOperationBindings)).toHaveLength(24);
  expect(new Set(sqlOperationLabs.map(d=>d.id)).size).toBe(24);
  for(const [slug,id] of Object.entries(sqlOperationBindings))expect(demoForLesson(slug)?.id).toBe(id);
 });
 it("traces default and bounded control combinations with a final output",()=>{
  for(const d of sqlOperationLabs){
   const walk=(i:number,v:Record<string,number>)=>{
    if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(0);expect(f[f.length-1]?.output).toBeDefined();return}
    const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x});
   };walk(0,initialValues(d));
  }
 });
 it("distinguishes empty inputs, NULL and zero",()=>{
  for(const input of [[],[null],[null,null]]){
   expect(aggregateResult("count-all",input)).toBe(input.length);
   expect(aggregateResult("count-value",input)).toBe(0);
   expect(aggregateResult("count-distinct",input)).toBe(0);
   for(const op of ["sum","average","minimum","maximum"] as const)expect(aggregateResult(op,input)).toBeNull();
   expect(aggregateResult("empty-fallback",input)).toBe(0);
  }
  expect(aggregateResult("count-value",[0,0,null])).toBe(2);
  expect(aggregateResult("count-distinct",[0,0,null])).toBe(1);
  expect(aggregateResult("average",[0,6,null])).toBe(3);
  expect(aggregateResult("sum",[0,null])).toBe(0);
  expect(aggregateResult("minimum",[4,0,null])).toBe(0);
  expect(aggregateResult("maximum",[4,0,null])).toBe(4);
 });
 it("preserves set-operation multiplicity and direction",()=>{
  expect(setResult("union",[1,1,2],[2,3])).toEqual([1,2,3]);
  expect(setResult("union-all",[1,1,2],[2,3])).toEqual([1,1,2,2,3]);
  expect(setResult("intersect",[1,1,2],[1,1,3])).toEqual([1]);
  expect(setResult("except",[1,1,2],[2,3])).toEqual([1]);
  expect(setResult("except",[2,3],[1,1,2])).toEqual([3]);
 });
 it("distinguishes rank, dense rank and row number",()=>{
  expect(rankResult("rank",[9,8,8,3])).toEqual([1,2,2,4]);
  expect(rankResult("dense-rank",[9,8,8,3])).toEqual([1,2,2,3]);
  expect(rankResult("row-number",[9,8,8,3])).toEqual([1,2,3,4]);
 });
 it("uses full three-valued truth tables",()=>{
  const v=["FALSE","TRUE","UNKNOWN"] as const;
  const and=[["FALSE","FALSE","FALSE"],["FALSE","TRUE","UNKNOWN"],["FALSE","UNKNOWN","UNKNOWN"]];
  const or=[["FALSE","TRUE","UNKNOWN"],["TRUE","TRUE","TRUE"],["UNKNOWN","TRUE","UNKNOWN"]];
  v.forEach((a,i)=>v.forEach((b,j)=>{expect(sqlAnd(a,b)).toBe(and[i][j]);expect(sqlOr(a,b)).toBe(or[i][j])}));
  expect(v.map(sqlNot)).toEqual(["TRUE","FALSE","UNKNOWN"]);
 });
 it("distinguishes ON, WHERE, multiplicity and anti joins",()=>{
  expect(joinResult("inner-multiplicity",1,5,2,3)).toEqual(["1:R1","1:R2"]);
  expect(joinResult("left",1,5,2,3)).toEqual(["1:R1","1:R2","2:NULL","3:NULL"]);
  expect(joinResult("on-filter",2,5,2,3)).toEqual(["1:R1","2:NULL","3:NULL"]);
  expect(joinResult("where-filter",2,5,2,3)).toEqual(["1:R1"]);
  expect(joinResult("anti",2,5,2,3)).toEqual(["3:NULL"]);
 });
});
