import {describe,it,expect} from "vitest";
import {bubbleSort} from "./bubbleSort";
import {demoForLesson} from "./registry";
import {LANGUAGES} from "./contracts";
describe("sorting learning contract",()=>{
 it("maps the existing sorting lesson",()=>expect(demoForLesson("sorting_basics")).toBe(bubbleSort));
 it("agrees with an independent ascending-sort oracle across all 700 input combinations",()=>{
  for(let length=0;length<=6;length++)for(let first=0;first<=9;first++)for(let second=0;second<=9;second++){
   const a=[first,second,5,2,5,1].slice(0,length);
   const frames=bubbleSort.trace({first,second,length});
   const last=frames[frames.length-1];
   expect(last.output).toBe("["+a.slice().sort((x,y)=>x-y).join(", ")+"]");
   for(const frame of frames){
    expect(frame.cells.map(c=>Number(c.value)).sort((x,y)=>x-y)).toEqual(a.slice().sort((x,y)=>x-y));
   }
  }
 });
 it("has snippets in every supported language",()=>{
  for(const language of LANGUAGES)expect(bubbleSort.code!({first:8,second:3,length:0},language)).toContain("for");
 });
});
