import {describe,it,expect} from "vitest";
import {parameterBinding,functionStack,indexedWrite,shiftInsert,matrixOrder,operationGrowth} from "./beginnerCollections";
import {demoForLesson} from "./registry";
import {LANGUAGES,initialValues,type Demo} from "./contracts";
const final=(d:Demo,v:Record<string,number>)=>{const f=d.trace(v);return f[f.length-1]};
describe("beginner function and collection labs",()=>{
 it("binds each new interactive lesson",()=>{
  const pairs=[["functions.03",parameterBinding],["functions.07",functionStack],["collections.04",indexedWrite],["collections.07",shiftInsert],["collections.15",matrixOrder],["debugging.12",operationGrowth]] as const;
  for(const [id,lab] of pairs)expect(demoForLesson("kinetic.beginner."+id+".v1")).toBe(lab);
  expect(demoForLesson("kinetic.beginner.collections.08.v1")?.id).toBe("linear-search");
  expect(demoForLesson("kinetic.beginner.collections.20.v1")?.id).toBe("hashing");
 });
 it("binds positional arguments and propagates return values",()=>{
  for(let a=-5;a<=10;a++)for(let b=-5;b<=10;b++)for(let swap=0;swap<=1;swap++)expect(final(parameterBinding,{a,b,swap}).output).toBe(String(swap?b-a:a-b));
  for(let x=-5;x<=10;x++)expect(final(functionStack,{x}).output).toBe(String(2*x+1));
 });
 it("preserves the previously read scalar and writes the selected cell",()=>{
  for(let index=0;index<3;index++)for(let value=-5;value<=10;value++){
   const a=[5,8,2],old=a[index];a[index]=value;const last=final(indexedWrite,{index,value});
   expect(last.output).toBe(String(old));expect(last.cells.slice(0,3).map(c=>Number(c.value))).toEqual(a);
  }
 });
 it("inserts without destroying existing values",()=>{
  for(let index=0;index<=3;index++)for(let value=-5;value<=10;value++){
   const expected=[3,5,7];expected.splice(index,0,value);expect(final(shiftInsert,{index,value}).output).toBe(expected.join(","));
  }
 });
 it("visits the same grid in two different orders",()=>{
  for(let rows=1;rows<=3;rows++)for(let cols=1;cols<=4;cols++)for(let columnMajor=0;columnMajor<=1;columnMajor++){
   const expected=Array.from({length:rows*cols},(_,k)=>columnMajor?(k%rows)*cols+Math.floor(k/rows)+1:k+1);
   expect(final(matrixOrder,{rows,cols,columnMajor}).output).toBe(expected.join(","));
  }
 });
 it("counts unordered pairs",()=>{for(let n=0;n<=100;n++)expect(final(operationGrowth,{n}).output).toBe(String(n*(n-1)/2));});
 it("provides all four snippets for the five coding labs",()=>{
  for(const d of [parameterBinding,functionStack,indexedWrite,shiftInsert,matrixOrder])for(const l of LANGUAGES)expect(d.code!(initialValues(d),l).trim()).not.toBe("");
 });
});
