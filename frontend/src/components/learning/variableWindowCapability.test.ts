import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {capabilityBinding,validateTeachingCapability} from "./teachingCapabilityRegistry";
import {variableWindowLessonId,variableWindowProfile} from "./variableWindowCapability";

describe("nonnegative sum-bounded WINDOW capability",()=>{
 it("binds the exact source and reproduces both teaching examples",()=>{
  expect(capabilityBinding(variableWindowLessonId)?.recipeId).toBe("variableWindow");
  expect(validateTeachingCapability(variableWindowProfile,engineNames)).toEqual([]);
  expect(runLab("variableWindow",{values:"2,1,3,1,1",k:"5"}).result).toBe(3);
  expect(runLab("variableWindow",{values:"4,5",k:"3"}).result).toBe(0);
 });
 it("matches exhaustive enumeration including zeros and empty valid windows",()=>{
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let value=mask;const a=Array.from({length:n},()=>{const digit=value%3;value=Math.floor(value/3);return digit});
   for(let limit=0;limit<=4;limit++){
    let best=0;
    for(let start=0;start<n;start++)for(let end=start;end<n;end++){
     const sum=a.slice(start,end+1).reduce((x,y)=>x+y,0);
     if(sum<=limit)best=Math.max(best,end-start+1);
    }
    expect(runLab("variableWindow",{values:a.join(","),k:String(limit)}).result).toBe(best);
   }
  }
 });
 it("highlights every active value after expansion and each shrink",()=>{
  const run=runLab("variableWindow",{values:"1,1,3",k:"2"});
  const expand=run.frames.filter(frame=>frame.title==="Expand").at(-1);
  expect(expand?.cells.filter(cell=>cell.active).map(cell=>cell.label)).toEqual(["0","1","2"]);
  const shrinks=run.frames.filter(frame=>frame.title==="Shrink");
  expect(shrinks.map(frame=>frame.cells.filter(cell=>cell.active).map(cell=>cell.label))).toEqual([["1","2"],["2"],[]]);
  expect(shrinks.at(-1)?.detail).toContain("Left is now 3");
 });
 it("rejects negative values and negative limits instead of applying an invalid invariant",()=>{
  expect(()=>runLab("variableWindow",{values:"5,-4",k:"2"})).toThrow();
  expect(()=>runLab("variableWindow",{values:"0,1",k:"-1"})).toThrow();
 });
});
