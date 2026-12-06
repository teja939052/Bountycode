import {describe,it,expect} from "vitest";
import {booleanGate,optionalWithdrawal,threshold} from "./beginnerDecisions";
import {demoForLesson} from "./registry";
import {LANGUAGES,initialValues,type Demo} from "./contracts";
const output=(lab:Demo,v:Record<string,number>)=>{const f=lab.trace(v);return f[f.length-1].output};
describe("beginner decision labs",()=>{
 it("binds exact curriculum identities",()=>{
  expect(demoForLesson("kinetic.beginner.expressions.07.v1")).toBe(booleanGate);
  expect(demoForLesson("kinetic.beginner.branching.01.v1")).toBe(optionalWithdrawal);
  expect(demoForLesson("kinetic.beginner.branching.07.v1")).toBe(threshold);
 });
 it("evaluates every Boolean input and operator",()=>{
  for(let a=0;a<=1;a++)for(let b=0;b<=1;b++)for(let or=0;or<=1;or++)expect(output(booleanGate,{a,b,or})).toBe(String(or?Math.max(a,b):a*b));
 });
 it("never subtracts on a failed guard",()=>{
  for(let balance=0;balance<=200;balance++)for(let fee=1;fee<=100;fee++)expect(output(optionalWithdrawal,{balance,fee})).toBe(String(balance>=fee?balance-fee:balance));
 });
 it("distinguishes inclusive from strict comparisons only at equality",()=>{
  for(let cutoff=1;cutoff<=99;cutoff++)for(let inclusive=0;inclusive<=1;inclusive++)expect(output(threshold,{cutoff,inclusive})).toBe(inclusive?"0,1,1":"0,0,1");
 });
 it("authors a nonempty snippet for each language",()=>{
  for(const lab of [booleanGate,optionalWithdrawal,threshold])for(const language of LANGUAGES)expect(lab.code!(initialValues(lab),language).trim()).not.toBe("");
 });
});
