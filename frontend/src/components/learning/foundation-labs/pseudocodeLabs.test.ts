import {describe,it,expect} from "vitest";
import {assignmentOrder,outputOrder,bitMask,recursiveOutput} from "./pseudocodeLabs";
import {demoForLesson} from "./registry";
const last=(frames:ReturnType<typeof outputOrder.trace>)=>frames[frames.length-1];
describe("pseudocode execution laboratories",()=>{
 it("binds exact lesson identities",()=>{
  expect(demoForLesson("kinetic.pseudo.expressions.06.v2")).toBe(assignmentOrder);
  expect(demoForLesson("kinetic.pseudo.iteration.08.v2")).toBe(outputOrder);
 });
 it("preserves the stated sequential or simultaneous semantics",()=>{
  for(let a=-4;a<=9;a++)for(let b=-4;b<=9;b++)for(let parallel=0;parallel<=1;parallel++)
   expect(last(assignmentOrder.trace({a,b,parallel})).output).toBe(b+","+(parallel?a:b));
 });
 it("distinguishes output timing from final state, including zero iterations",()=>{
  for(let start=-3;start<=5;start++)for(let step=-2;step<=3;step++)for(let n=0;n<=5;n++)for(let after=0;after<=1;after++){
   const final=last(outputOrder.trace({start,step,n,after}));
   const expected=Array.from({length:n},(_,i)=>start+(i+after)*step).join(",")||"empty";
   expect(final.output).toBe(expected);
   expect(Number(final.cells[0].value)).toBe(start+n*step);
  }
 });
});

describe("bit masks and recursive output",()=>{
 it("binds exact authored lessons",()=>{
  expect(demoForLesson("kinetic.pseudo.bits.01.v2")).toBe(bitMask);
  expect(demoForLesson("kinetic.pseudo.calls.09.v2")).toBe(recursiveOutput);
 });
 it("checks all four-bit operands against native bitwise operations",()=>{
  for(let a=0;a<16;a++)for(let b=0;b<16;b++)for(let op=0;op<3;op++){
   expect(last(bitMask.trace({a,b,op})).output).toBe(String(op===0?(a&b):op===1?(a|b):(a^b)));
  }
 });
 it("checks descent and unwind output including the empty base case",()=>{
  for(let n=0;n<=6;n++)for(let after=0;after<=1;after++){
   const expected=Array.from({length:n},(_,i)=>after?i+1:n-i).join(",")||"empty";
   const f=recursiveOutput.trace({n,after});
   expect(last(f).output).toBe(expected);
   expect(f.filter(x=>x.title.startsWith("Enter f(")).length).toBe(n+1);
  }
 });
});
