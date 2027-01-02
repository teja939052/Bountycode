import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";
import {fixedWindowExperiments,fixedWindowLessonId,fixedWindowProfile,rollingWindowLessonId,rollingWindowProfile} from "./fixedWindowCapability";

describe("source-bound fixed-window capability",()=>{
  it("binds the exact source outcome to the existing fixed-window engine",()=>{
    expect(Object.keys(fixedWindowExperiments).sort()).toEqual(["kinetic.dsa.009.v1","kinetic.dsa.pattern.sliding-window.02.v3"].sort());
    expect(fixedWindowLessonId).toBe("kinetic.dsa.009.v1");
    expect(validateTeachingCapability(fixedWindowProfile,engineNames)).toEqual([]);
  });

  it("matches the source's three-window example and preserves each transition",()=>{
    const run=runLab(fixedWindowProfile.engine,{values:"2,5,1,4",k:"2"});
    expect(run.result).toBe(7);
    expect(run.frames.find(frame=>frame.title==="Add index 2")?.detail).toContain("5 + (1) = 6");
    expect(run.frames.find(frame=>frame.title==="Add index 3")?.detail).toContain("1 + (4) = 5");
  });

  it.each([
    [[-5,-2,-7],1],
    [[1,8,2,4],3],
    [[0,0,0,0],2],
    [[9,-4,7,3],2],
  ] as const)("keeps the best fixed-length window for %j",(values,k)=>{
    const expected=Math.max(...Array.from({length:values.length-k+1},(_,start)=>values.slice(start,start+k).reduce((sum,value)=>sum+value,0)));
    expect(runLab("fixedWindow",{values:values.join(","),k:String(k)}).result).toBe(expected);
  });

  it("rejects empty values and invalid window lengths",()=>{
    expect(()=>runLab("fixedWindow",{values:"",k:"1"})).toThrow();
    expect(()=>runLab("fixedWindow",{values:"2,5",k:"0"})).toThrow(/whole numbers/);
    expect(()=>runLab("fixedWindow",{values:"2,5",k:"3"})).toThrow();
  });
});


describe("fixed-window average transfer",()=>{
  it.each([
    {values:"1,2,2",k:"2",best:4,range:"1..2",fraction:"4/2"},
    {values:"-5,-2,-5",k:"2",best:-7,range:"0..1",fraction:"-7/2"},
    {values:"2,4,3",k:"3",best:9,range:"0..2",fraction:"9/3"},
    {values:"1,2,2",k:"1",best:2,range:"1..1",fraction:"2/1"},
  ])("uses the earliest maximum-sum window and an exact fraction for $values, k=$k",({values,k,best,range,fraction})=>{
    const run=runLab("fixedWindow",{values,k});
    expect(run.result).toBe(best);
    const transfer=run.frames.at(-1);
    expect(transfer?.title).toBe("Transfer: maximum average");
    expect(transfer?.detail).toContain(range);
    expect(transfer?.detail).toContain(fraction);
    const active=transfer?.cells.filter(cell=>cell.active).map(cell=>cell.label);
    const start=Number(range.split("..")[0]);
    expect(active).toEqual(Array.from({length:Number(k)},(_,i)=>String(start+i)));
  });
  it("asks about the chosen window length rather than assuming two scores",()=>{
    expect(fixedWindowProfile.predictionLabel).toContain("chosen window length");
  });
});

it("reuses rolling sums for the exact source example and its negative-data transfer",()=>{
  expect(rollingWindowLessonId).toBe("kinetic.dsa.pattern.sliding-window.02.v3");
  expect(validateTeachingCapability(rollingWindowProfile,engineNames)).toEqual([]);
  const defaults=Object.fromEntries(rollingWindowProfile.fields.map(field=>[field.key,field.initial]));
  const run=runLab(rollingWindowProfile.engine,defaults);
  expect(run.result).toBe(13);
  expect(run.frames.at(-1)?.detail).toContain("1..3");
  const negative=runLab(rollingWindowProfile.engine,{values:"-5,-2,-8",k:"2"});
  expect(negative.result).toBe(-7);
  expect(negative.frames.at(-1)?.detail).toContain("0..1");
});
