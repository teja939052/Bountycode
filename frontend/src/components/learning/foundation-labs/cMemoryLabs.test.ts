import {describe,it,expect} from "vitest";
import {pointerWrite,doublePointer,reallocPath,queueWrap} from "./cMemoryLabs";
import {demoForLesson} from "./registry";
const last=(f:ReturnType<typeof pointerWrite.trace>)=>f[f.length-1];
describe("C-specific memory teaching",()=>{
 it("binds exact authored identities",()=>{
  expect(demoForLesson("kinetic.c.027.v2")).toBe(pointerWrite);
  expect(demoForLesson("kinetic.c.031.v2")).toBe(doublePointer);
  expect(demoForLesson("kinetic.c.041.v2")).toBe(reallocPath);
  expect(demoForLesson("kinetic.c.054.v2")).toBe(queueWrap);
  expect(demoForLesson("kinetic.c.arrays.04.v2")?.id).toBe("beginner-shift-insert");
 });
 it("modifies only the pointee",()=>{
  for(let a=-5;a<=10;a++)for(let b=-5;b<=10;b++)for(let target=0;target<2;target++)for(let delta=-3;delta<=5;delta++){
   const expected=[a,b];expected[target]+=delta;
   expect(last(pointerWrite.trace({a,b,target,delta})).output).toBe(expected.join(","));
  }
 });
 it("separates redirecting a pointer and writing its target",()=>{
  for(let x=-5;x<=10;x++)for(let y=-5;y<=10;y++)for(let redirect=0;redirect<2;redirect++)for(let value=-5;value<=10;value++){
   const expected=[x,y];expected[redirect]=value;
   expect(last(doublePointer.trace({x,y,redirect,value})).output).toBe(expected.join(","));
  }
 });
 it("models failure and both success outcomes without losing existing elements",()=>{
  for(let outcome=0;outcome<3;outcome++)for(let a=0;a<10;a++)for(let b=0;b<10;b++){
   const f=reallocPath.trace({outcome,a,b});
   expect(last(f).output).toBe(outcome===0?"A,2":outcome===1?"A,3":"B,3");
   if(outcome!==0)expect(f[1].cells.map(c=>c.value)).toEqual([outcome===1?"A":"B",String(a),String(b),"uninitialized"]);
   else expect(last(f).cells.map(c=>c.value)).toEqual(["NULL","A",String(a),String(b)]);
  }
 });
 it("preserves logical FIFO order at all physical starting indices",()=>{
  for(let head=0;head<3;head++)for(let a=0;a<10;a++)for(let b=0;b<10;b++){
   const f=last(queueWrap.trace({head,a,b}));
   expect(f.output).toBe([a,b].join(","));
   expect(f.cells.find(c=>c.label==="head")?.value).toBe(String((head+1)%3));
  }
 });
});
