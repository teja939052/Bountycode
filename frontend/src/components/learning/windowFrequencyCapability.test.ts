import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {capabilityBinding,validateTeachingCapability} from "./teachingCapabilityRegistry";
import {fixedWindowBoundsLessonId,longestUniqueWindowLessonId,replacementBudgetWindowLessonId,windowAverageThresholdLessonId,windowMaximumLessonId,frequencyWindowLessonId,frequencyWindowTransferLessonId,atMostDistinctLessonId,exactDistinctLessonId,signedWindowLessonId,windowFrequencyExperiments} from "./windowFrequencyCapability";

describe("fixed frequency and signed-window teaching models",()=>{
 it("binds exact source lessons through registered teaching engines",()=>{
  for(const id of [fixedWindowBoundsLessonId,longestUniqueWindowLessonId,replacementBudgetWindowLessonId,windowAverageThresholdLessonId,windowMaximumLessonId,frequencyWindowLessonId,frequencyWindowTransferLessonId,atMostDistinctLessonId,exactDistinctLessonId,signedWindowLessonId]){
   const profile=windowFrequencyExperiments[id];
   expect(capabilityBinding(id)?.recipeId).toBe(profile.engine);
   expect(validateTeachingCapability(profile,engineNames)).toEqual([]);
  }
 });
 it("matches source examples and shows zero counts leaving the table",()=>{
  expect(runLab("frequencyWindow",{values:"1,1,2,3",k:"3"}).result).toEqual([2,3]);
  expect(runLab("frequencyWindow",{values:"2,2,2",k:"2"}).result).toEqual([1,1]);
  const run=runLab("frequencyWindow",{values:"1,2,3",k:"2"});
  const removed=run.frames.find(frame=>frame.title==="Remove outgoing");
  expect(removed?.rows).toEqual([[2,1]]);
  expect(removed?.cells.filter(cell=>cell.active).map(cell=>cell.label)).toEqual(["1"]);
 });
 it("matches a brute-force distinct-count oracle for all short bounded arrays",()=>{
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
   for(let k=1;k<=n;k++){
    const expected=Array.from({length:n-k+1},(_,i)=>new Set(a.slice(i,i+k)).size);
    expect(runLab("frequencyWindow",{values:a.join(","),k:String(k)}).result).toEqual(expected);
   }
  }
 });
 it("distinguishes the flawed shrinking rule from exhaustive signed search",()=>{
  expect(runLab("signedWindowComparison",{values:"5,-4",k:"2"}).result).toEqual([1,2]);
  expect(runLab("signedWindowComparison",{values:"2,1,3",k:"3"}).result).toEqual([2,2]);
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
   for(let limit=-1;limit<=2;limit++){
    let best=0;for(let i=0;i<n;i++)for(let j=i;j<n;j++)if(a.slice(i,j+1).reduce((x,y)=>x+y,0)<=limit)best=Math.max(best,j-i+1);
    expect(runLab("signedWindowComparison",{values:a.join(","),k:String(limit)}).result[1]).toBe(best);
   }
  }
 });
 it("rejects empty, invalid and oversized inputs",()=>{
  expect(()=>runLab("frequencyWindow",{values:"",k:"1"})).toThrow();
  expect(()=>runLab("frequencyWindow",{values:"1,2",k:"3"})).toThrow();
  expect(()=>runLab("frequencyWindow",{values:"1,2",k:"0"})).toThrow();
  expect(()=>runLab("signedWindowComparison",{values:"1,no",k:"0"})).toThrow();
  expect(()=>runLab("signedWindowComparison",{values:Array(33).fill(0).join(","),k:"0"})).toThrow();
 });
});

it("reuses fixed-frequency behavior for the source v5 cases and repeated outgoing/incoming keys",()=>{
 const profile=windowFrequencyExperiments[frequencyWindowTransferLessonId];
 const defaults=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
 expect(runLab(profile.engine,defaults).result).toEqual([2,3,3]);
 expect(runLab(profile.engine,{values:"4,4,4,5",k:"2"}).result).toEqual([1,1,2]);
 expect(runLab(profile.engine,{values:"1,2,1",k:"2"}).result).toEqual([2,2]);
});


describe("at-most and exact distinct subarrays",()=>{
 it("reproduces both source examples and the zero boundary",()=>{
  expect(runLab("atMostDistinct",{values:"1,2,1,3",k:"2"}).result).toBe(8);
  expect(runLab("exactDistinct",{values:"1,2,1,2,3",k:"2"}).result).toBe(7);
  expect(runLab("exactDistinct",{values:"1,1,2",k:"1"}).result).toBe(4);
  expect(runLab("atMostDistinct",{values:"1,2",k:"0"}).result).toBe(0);
  expect(runLab("exactDistinct",{values:"1,2",k:"0"}).result).toBe(0);
 });
 it("matches independent enumeration on short arrays including duplicate and negative values",()=>{
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
   for(let k=0;k<=4;k++){
    let atMost=0,exact=0;
    for(let left=0;left<n;left++)for(let right=left;right<n;right++){
     const size=new Set(a.slice(left,right+1)).size;
     if(size<=k)atMost++;
     if(size===k)exact++;
    }
    expect(runLab("atMostDistinct",{values:a.join(","),k:String(k)}).result).toBe(atMost);
    expect(runLab("exactDistinct",{values:a.join(","),k:String(k)}).result).toBe(exact);
   }
  }
 });
 it("exposes the active frequencies and exact-count subtraction",()=>{
  const run=runLab("exactDistinct",{values:"1,2,1",k:"1"});
  expect(run.frames.at(-1)?.rows).toEqual([["At most 1",3],["At most 0",0],["Exactly 1",3]]);
  expect(run.frames[0].rows).toEqual([[1,1]]);
  expect(()=>runLab("atMostDistinct",{values:"1,2",k:"-1"})).toThrow();
  expect(()=>runLab("exactDistinct",{values:"1,2",k:"33"})).toThrow();
 });
});


describe("fixed-window maximum deque",()=>{
 it("replays source examples and retains the newer equal candidate",()=>{
  const run=runLab("windowMax",{values:"2,2,1",k:"2"});
  expect(run.result).toEqual([2,2]);
  const removed=run.frames.find(frame=>frame.title==="Remove dominated candidate");
  expect(removed?.detail).toContain("newer index");
  expect(run.frames.filter(frame=>frame.title==="Insert index 1")[0].rows).toEqual([[1,2]]);
  expect(runLab("windowMax",{values:"2,1,4,3",k:"2"}).result).toEqual([2,4,4]);
 });
 it("matches brute-force maxima on short arrays for every valid width",()=>{
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
   for(let k=1;k<=n;k++){
    const expected=Array.from({length:n-k+1},(_,i)=>Math.max(...a.slice(i,i+k)));
    expect(runLab("windowMax",{values:a.join(","),k:String(k)}).result).toEqual(expected);
   }
  }
 });
 it("expires old indices and rejects invalid widths",()=>{
  const run=runLab("windowMax",{values:"3,2,1",k:"2"});
  expect(run.frames.some(frame=>frame.title==="Expire candidate"&&frame.detail.includes("Index 0"))).toBe(true);
  expect(()=>runLab("windowMax",{values:"1,2",k:"0"})).toThrow();
  expect(()=>runLab("windowMax",{values:"1,2",k:"3"})).toThrow();
 });
});


describe("exact average-threshold WINDOW model",()=>{
 it("matches source examples and equality at a fractional threshold",()=>{
  expect(runLab("windowAverageThreshold",{values:"2,2,2,2,5,5",k:"3",numerator:"3",denominator:"1"}).result).toBe(2);
  expect(runLab("windowAverageThreshold",{values:"1,2,3,4",k:"2",numerator:"3",denominator:"1"}).result).toBe(1);
  const exact=runLab("windowAverageThreshold",{values:"1,2,1",k:"2",numerator:"3",denominator:"2"});
  expect(exact.result).toBe(2);
  expect(exact.frames.at(-1)?.detail).toContain("Meets the threshold");
 });
 it("matches brute-force rational comparisons for signed short arrays",()=>{
  for(let n=1;n<=4;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x-1});
   for(let k=1;k<=n;k++)for(let p=-2;p<=2;p++)for(let q=1;q<=3;q++){
    const count=Array.from({length:n-k+1},(_,i)=>a.slice(i,i+k).reduce((x,y)=>x+y,0)).filter(sum=>q*sum>=p*k).length;
    expect(runLab("windowAverageThreshold",{values:a.join(","),k:String(k),numerator:String(p),denominator:String(q)}).result).toBe(count);
   }
  }
 });
 it("rejects nonpositive denominators and invalid windows",()=>{
  expect(()=>runLab("windowAverageThreshold",{values:"1,2",k:"2",numerator:"1",denominator:"0"})).toThrow();
  expect(()=>runLab("windowAverageThreshold",{values:"1,2",k:"3",numerator:"1",denominator:"1"})).toThrow();
 });
});


describe("no-repeat and replacement-budget WINDOW models",()=>{
 it("reproduces source examples and never moves left backwards",()=>{
  expect(runLab("longestUniqueWindow",{values:"1,2,1,3"}).result).toBe(3);
  expect(runLab("longestUniqueWindow",{values:"4,4,4"}).result).toBe(1);
  const repeat=runLab("longestUniqueWindow",{values:"1,2,2,1"});
  expect(repeat.result).toBe(2);
  expect(repeat.frames.at(-1)?.detail).toContain("Left moves from 2 to 2");
  expect(runLab("replacementBudgetWindow",{values:"0,1,0,2,0",k:"1"}).result).toBe(3);
  expect(runLab("replacementBudgetWindow",{values:"0,1,0,2,0",k:"2"}).result).toBe(5);
 });
 it("agrees with brute force for every short alphabet sequence",()=>{
  for(let n=1;n<=5;n++)for(let mask=0;mask<3**n;mask++){
   let m=mask;const a=Array.from({length:n},()=>{const x=m%3;m=Math.floor(m/3);return x});
   let unique=0;
   for(let i=0;i<n;i++)for(let j=i;j<n;j++)if(new Set(a.slice(i,j+1)).size===j-i+1)unique=Math.max(unique,j-i+1);
   expect(runLab("longestUniqueWindow",{values:a.join(",")}).result).toBe(unique);
   for(let k=0;k<=3;k++){
    let best=0;
    for(let i=0;i<n;i++)for(let j=i;j<n;j++){
     const segment=a.slice(i,j+1),counts=[0,0,0];segment.forEach(x=>counts[x]++);
     if(segment.length-Math.max(...counts)<=k)best=Math.max(best,segment.length);
    }
    expect(runLab("replacementBudgetWindow",{values:a.join(","),k:String(k)}).result).toBe(best);
   }
  }
 });
 it("rejects symbols outside the declared alphabet and invalid budgets",()=>{
  expect(()=>runLab("replacementBudgetWindow",{values:"0,3",k:"1"})).toThrow();
  expect(()=>runLab("replacementBudgetWindow",{values:"0,1",k:"-1"})).toThrow();
 });
});


describe("fixed-window half-open boundaries",()=>{
 it("matches the source example and lists all legal starts",()=>{
  const run=runLab("fixedWindowBounds",{n:"5",k:"3"});
  expect(run.result).toBe(3);
  expect(run.frames.at(-1)?.rows).toEqual([[0,3],[1,4],[2,5]]);
  expect(run.frames.at(-1)?.cells.filter(cell=>cell.active).map(cell=>cell.label)).toEqual(["2","3","4"]);
  expect(runLab("fixedWindowBounds",{n:"6",k:"4"}).result).toBe(3);
 });
 it("handles zero, oversized and whole-array windows explicitly",()=>{
  expect(runLab("fixedWindowBounds",{n:"0",k:"0"}).result).toBe(0);
  expect(runLab("fixedWindowBounds",{n:"2",k:"3"}).result).toBe(0);
  expect(runLab("fixedWindowBounds",{n:"5",k:"5"}).result).toBe(1);
  expect(()=>runLab("fixedWindowBounds",{n:"33",k:"1"})).toThrow();
 });
});
