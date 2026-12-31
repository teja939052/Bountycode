import {describe,expect,it} from "vitest";
import {binarySearch} from "./binarySearch";
import {LANGUAGES,initialValues} from "./contracts";

describe("binary search on a selected sorted prefix",()=>{
 const values=[3,7,12,18,24,31,39,46];
 it("returns the correct index for every selectable prefix and target",()=>{
  for(let size=0;size<=values.length;size++)for(let target=0;target<=50;target++){
   const frames=binarySearch.trace({size,target});
   expect(frames.at(-1)?.output,`size=${size}, target=${target}`).toBe(String(values.slice(0,size).indexOf(target)));
  }
 });
 it("shows an empty range and does not compare any element",()=>{
  const frames=binarySearch.trace({size:0,target:3});
  expect(frames[0]).toMatchObject({title:"Empty search range",cells:[]});
  expect(frames.some(frame=>frame.title.startsWith("Compare"))).toBe(false);
  expect(frames.at(-1)?.output).toBe("-1");
 });
 it("handles singleton found and absent cases",()=>{
  expect(binarySearch.trace({size:1,target:3}).at(-1)?.output).toBe("0");
  expect(binarySearch.trace({size:1,target:7}).at(-1)?.output).toBe("-1");
 });
 it("generates snippets using the same selected length for all languages",()=>{
  for(const language of LANGUAGES){
   const code=binarySearch.code!({size:0,target:3},language);
   expect(code).toContain(language==="python"?"n=0 #":"n=0,lo=0,hi=n-1");
  }
  expect(initialValues(binarySearch)).toEqual({target:31,size:8});
 });
});
