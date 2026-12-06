import {describe,it,expect} from "vitest";
import {stackQueue} from "./stackQueue";
import {recursion} from "./recursion";
import {hashing} from "./hashing";
import {demoForLesson} from "./registry";
import {LANGUAGES,initialValues} from "./contracts";
const output=(frames:ReturnType<typeof recursion.trace>)=>frames[frames.length-1].output;
describe("deterministic structure laboratories",()=>{
 it("binds only exact existing curriculum identities",()=>{
  expect(demoForLesson("stacks_queues")).toBe(stackQueue);
  expect(demoForLesson("recursion_basics")).toBe(recursion);
  expect(demoForLesson("hashing_basics")).toBe(hashing);
 });
 it("preserves FIFO or reverses LIFO for every supported size",()=>{
  for(let count=0;count<=5;count++)for(let fifo=0;fifo<=1;fifo++){
   const expected=Array.from({length:count},(_,i)=>fifo?i+1:count-i);
   expect(output(stackQueue.trace({count,fifo}))).toBe("["+expected.join(", ")+"]");
  }
 });
 it("computes factorial independently using an iterative oracle",()=>{
  for(let n=0;n<=7;n++){
   let expected=1;for(let k=1;k<=n;k++)expected*=k;
   expect(output(recursion.trace({n}))).toBe(String(expected));
  }
 });
 it("counts keys against a filtering oracle for all 175 combinations",()=>{
  for(let length=0;length<=6;length++)for(let first=0;first<=4;first++)for(let target=0;target<=4;target++){
   const expected=[first,1,2,4,1,2].slice(0,length).filter(v=>v===target).length;
   expect(output(hashing.trace({length,first,target}))).toBe(String(expected));
  }
 });
 it("includes four language examples in each lab",()=>{
  for(const lab of [stackQueue,recursion,hashing])for(const language of LANGUAGES)expect(lab.code!(initialValues(lab),language).trim().length).toBeGreaterThan(20);
 });
});
