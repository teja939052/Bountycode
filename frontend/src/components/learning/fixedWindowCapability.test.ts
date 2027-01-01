import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";
import {fixedWindowExperiments,fixedWindowLessonId,fixedWindowProfile} from "./fixedWindowCapability";

describe("source-bound fixed-window capability",()=>{
  it("binds the exact source outcome to the existing fixed-window engine",()=>{
    expect(Object.keys(fixedWindowExperiments)).toEqual(["kinetic.dsa.009.v1"]);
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
