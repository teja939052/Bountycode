import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {pythonGeneratorExperiments,pythonGeneratorLessonId,pythonGeneratorProfile} from "./pythonGeneratorExperiment";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";

const initial=Object.fromEntries(pythonGeneratorProfile.fields.map(field=>[field.key,field.initial]));

describe("source-bound Python generator capability",()=>{
  it("binds only the exact generator outcome to the existing shared teaching engine",()=>{
    expect(Object.keys(pythonGeneratorExperiments)).toEqual([pythonGeneratorLessonId]);
    expect(pythonGeneratorLessonId).toBe("kinetic.python.027.v1");
    expect(validateTeachingCapability(pythonGeneratorProfile,engineNames)).toEqual([]);
  });

  it("projects the authored 4, 7 yields and distinguishes an unrequested StopIteration",()=>{
    const trace=runLab("pythonGenerator",initial);
    expect(trace.result).toEqual({mode:"generator",requested:3,yielded:[4,7],stopIteration:true,retainedListItems:0});
    expect(trace.frames[0].detail).toContain("body has not run");
    expect(trace.frames.map(frame=>frame.title)).toEqual(["Call nums()","Request next 1","Request next 2","Request next 3","Inspect iteration"]);
    expect(trace.frames[2].rows).toEqual([[7,2,0,"suspended at yield"]]);
    expect(trace.frames[3].rows[0][0]).toBe("StopIteration");
  });

  it("keeps list materialization visible while preserving the same requested values",()=>{
    const trace=runLab("pythonGenerator",{...initial,mode:"list",requests:"1"});
    expect(trace.result).toEqual({mode:"list",requested:1,yielded:[4],stopIteration:false,retainedListItems:2});
    expect(trace.frames[0].rows).toEqual([["list ready",2,2]]);
    expect(trace.frames[1].rows).toEqual([[4,2,2,"reading list"]]);
  });

  it("supports empty iterators and rejects invalid or unbounded inputs",()=>{
    expect(runLab("pythonGenerator",{mode:"generator",values:"",requests:"1"}).result).toEqual({mode:"generator",requested:1,yielded:[],stopIteration:true,retainedListItems:0});
    expect(()=>runLab("pythonGenerator",{...initial,mode:"iterator"})).toThrow(/generator or list/);
    expect(()=>runLab("pythonGenerator",{...initial,requests:"65"})).toThrow(/0 to 64/);
    expect(()=>runLab("pythonGenerator",{...initial,values:Array.from({length:33},(_,i)=>i).join(",")})).toThrow(/at most 32/);
  });
});
