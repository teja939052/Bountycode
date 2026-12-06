import {describe,it,expect} from "vitest";
import {linearSearch} from "./linearSearch";
import {demoForLesson} from "./registry";
import {LANGUAGES,initialValues} from "./contracts";

describe("linear search teaching contract",()=>{
 it("maps the existing canonical searching lesson to the correct simulation",()=>{
  expect(demoForLesson("searching_basics")).toBe(linearSearch);
  expect(demoForLesson("unregistered-lesson")).toBeUndefined();
 });
 it("checks every supported input combination against the first-occurrence oracle",()=>{
  for(let length=0;length<=6;length++)for(let target=0;target<=15;target++)for(let first=0;first<=15;first++){
   const a=[first,4,9,7,3,7].slice(0,length);
   const expected=a.indexOf(target);
   const frames=linearSearch.trace({length,target,first});
   const last=frames[frames.length-1];
   expect(last.output).toBe(String(expected));
   expect(frames.filter(f=>f.title.startsWith("Comparison ")).length).toBe(expected<0?length:expected+1);
   expect(last.cells.filter(c=>c.status==="match")).toHaveLength(expected<0?0:1);
   expect(frames.slice(0,-1).every(f=>f.output===undefined)).toBe(true);
  }
 });
 it("authors all four language variants for empty and nonempty inputs",()=>{
  for(const language of LANGUAGES){
   expect(linearSearch.code!(initialValues(linearSearch),language)).toContain("result");
   expect(linearSearch.code!({length:0,target:7,first:12},language)).toContain("result");
  }
 });
});
