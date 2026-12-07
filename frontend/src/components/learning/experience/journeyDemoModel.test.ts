import {describe,it,expect} from "vitest";
import {lessons,languages,restoreState} from "./journeyDemoModel";
describe("isolated journey demo",()=>{
 it("has eight unique complete sample lessons and four language examples",()=>{
  expect(new Set(lessons.map(l=>l.id)).size).toBe(8);
  for(const l of lessons){expect(l.options[l.correct]).toBeTruthy();expect(l.frames.length).toBeGreaterThan(1);for(const lang of languages)for(const f of l.frames)expect(f.line).toBeLessThan(l.code[lang].split("\n").length)}
 });
 it("rejects invalid local progress and bounds restored trace positions",()=>{
  expect(restoreState({language:"bad",lesson:999}).lesson).toBe(0);
  expect(restoreState({language:"python",lesson:0,stage:3,frame:999,done:[]}).stage).toBe(2);
  expect(restoreState({language:"java",lesson:0,stage:1,frame:999,done:[0,0,99]}).done).toEqual([0]);
 });
});

import {searchStep,compareBound,chapters} from "./JourneyDemoVisuals";
 describe("interactive demo rules",()=>{it("finds every target or reports absence",()=>{const values=[2,4,7,9,12,16,21,30,42];for(const target of [...values,10,-1,100]){let s={lo:0,hi:values.length-1,mid:-1,found:false,finished:false};let count=0;while(!s.finished&&count<10){s=searchStep(values,target,s.lo,s.hi);count++}expect(s.finished).toBe(true);expect(s.found).toBe(values.includes(target));if(s.found)expect(values[s.mid]).toBe(target);expect(count).toBeLessThanOrEqual(compareBound(values.length))}});it("keeps all chapters aligned and doubles comparison bound by one",()=>{expect(chapters.length).toBe(lessons.length);for(let n=1;n<12;n++)expect(compareBound(2**(n+1))).toBe(compareBound(2**n)+1)})});
