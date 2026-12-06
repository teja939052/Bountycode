import {describe,it,expect} from "vitest";
import {lessons,languages,restoreState} from "./journeyDemoModel";
describe("isolated journey demo",()=>{
 it("has five unique complete sample lessons and four language examples",()=>{
  expect(new Set(lessons.map(l=>l.id)).size).toBe(5);
  for(const l of lessons){expect(l.options[l.correct]).toBeTruthy();expect(l.frames.length).toBeGreaterThan(1);for(const lang of languages)for(const f of l.frames)expect(f.line).toBeLessThan(l.code[lang].split("\n").length)}
 });
 it("rejects invalid local progress and bounds restored trace positions",()=>{
  expect(restoreState({language:"bad",lesson:999}).lesson).toBe(0);
  expect(restoreState({language:"python",lesson:0,stage:3,frame:999,done:[]}).stage).toBe(2);
  expect(restoreState({language:"java",lesson:0,stage:1,frame:999,done:[0,0,99]}).done).toEqual([0]);
 });
});
