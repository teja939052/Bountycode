import {describe,it,expect} from "vitest";
import {shippingRule,monotoneCapacity,connectivity} from "./ctReasoning";
import {demoForLesson} from "./registry";
import type {Demo} from "./contracts";
const final=(d:Demo,v:Record<string,number>)=>{const frames=d.trace(v);return frames[frames.length-1]};
describe("computational thinking reasoning laboratories",()=>{
 it("binds exact lesson identities",()=>{
  expect(demoForLesson("kinetic.ct.construct.06.v2")).toBe(shippingRule);
  expect(demoForLesson("kinetic.ct.recognize.06.v2")).toBe(monotoneCapacity);
  expect(demoForLesson("kinetic.ct.recognize.08.v2")).toBe(connectivity);
 });
 it("respects restricted-item precedence for every supported input",()=>{
  for(let member=0;member<=1;member++)for(let subtotal=0;subtotal<=1000;subtotal+=100)for(let restricted=0;restricted<=1;restricted++){
   const expected=restricted?"no":member?"yes":subtotal>=500?"yes":"no";
   expect(final(shippingRule,{member,subtotal,restricted}).output).toBe(expected);
  }
 });
 it("exhibits a single false-to-true boundary for all supported required totals",()=>{
  for(let required=0;required<=10;required++){
   const last=final(monotoneCapacity,{required});
   const truth=last.cells.map(c=>c.value);
   expect(truth.indexOf("TRUE")).toBe(required);
   expect(truth.slice(0,required).every(v=>v==="FALSE")).toBe(true);
   expect(truth.slice(required).every(v=>v==="TRUE")).toBe(true);
   expect(last.output).toBe(String(required));
  }
 });
 it("agrees with the independent chain-connectivity oracle for all edge subsets",()=>{
  for(let ab=0;ab<=1;ab++)for(let bc=0;bc<=1;bc++)for(let cd=0;cd<=1;cd++){
   const expected=!ab?"A":!bc?"A,B":!cd?"A,B,C":"A,B,C,D";
   expect(final(connectivity,{ab,bc,cd}).output).toBe(expected);
  }
 });
});
