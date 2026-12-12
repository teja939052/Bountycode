import {describe,it,expect} from "vitest";
import {focusAt,ribbonOffset,tokenizeLine} from "./focusModel";
import {binarySearchTrace,SEARCH_VALUES,SEARCH_CODE,binarySearchQuiz} from "../learning/foundation-labs/binarySearchQuiz";
import {buildTrace,sampleTrace} from "../learning/foundation-labs/simulationTrace";
describe("code and focus primitives",()=>{
 it("seeks from full to dim and reverses deterministically",()=>{
  const a={activeIds:["x"],eliminatedIds:[]},b={activeIds:[],eliminatedIds:["x"]};
  expect(focusAt("x",a,b,0)).toBe(1);expect(focusAt("x",a,b,1)).toBeCloseTo(.28);
  const p=focusAt("x",a,b,.6);focusAt("x",a,b,1);expect(focusAt("x",a,b,.6)).toBe(p);
  expect(focusAt("x",a,{activeIds:["x"],eliminatedIds:["x"]},1)).toBe(1);
  expect(ribbonOffset(2,8,0)).toBe(30);expect(ribbonOffset(2,8,1)).toBe(210);
  expect(ribbonOffset(8,2,1)).toBe(30);
 });
 it("retains exact source text",()=>{for(const line of SEARCH_CODE)expect(tokenizeLine(line).map(t=>t.text).join("")).toBe(line)});
 it("does not confuse Python floor division with a comment",()=>{expect(tokenizeLine("mid = (low + high) // 2","Python").filter(t=>t.kind==="comment")).toEqual([]);expect(tokenizeLine("int x = 2; // note","C").at(-1)?.kind).toBe("comment")});
 it("matches independent linear search for every allowed target",()=>{
  for(let target=0;target<=40;target++){const f=binarySearchTrace(target);expect(f.at(-1)?.output).toBe(String(SEARCH_VALUES.indexOf(target)));const trace=buildTrace(binarySearchQuiz,{target});expect(trace.length).toBeLessThan(12);for(const s of trace){expect(s.frame.codeState?.activeLine).toBeGreaterThan(0);expect(s.frame.codeState?.activeLine).toBeLessThanOrEqual(SEARCH_CODE.length);expect(sampleTrace(trace,s.step,trace.length-1,false).current.step).toBe(s.step)}}
 });
 it("discards exactly indices zero to three in the target 23 example",()=>{const f=binarySearchTrace(23);expect(f[1].codeState?.badges?.mid).toBe("3");expect(f[2].focus?.eliminatedIds).toEqual(["[0]","[1]","[2]","[3]"]);expect(f.at(-1)?.output).toBe("5")});
});
