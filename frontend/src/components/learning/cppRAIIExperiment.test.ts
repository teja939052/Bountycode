import {describe,expect,it} from "vitest";
import {runCppObjectLifetime} from "../bc2/content_enrichment_v2/cppObjectLifetime.mjs";
import {cppRAIIExperiments,cppRAIILessonId,cppRAIIProfile} from "./cppRAIIExperiment";

const example=Object.fromEntries(cppRAIIProfile.fields.map(field=>[field.key,field.initial]));

describe("source-bound C++ RAII capability",()=>{
  it("maps only kinetic.cpp.017.v1 to the existing scoped lifetime engine",()=>{
    expect(Object.keys(cppRAIIExperiments)).toEqual(["kinetic.cpp.017.v1"]);
    expect(cppRAIILessonId).toBe("kinetic.cpp.017.v1");
    const result=runCppObjectLifetime(example);
    expect(result.result).toBe(1);
    expect(result.frames.map(frame=>frame.stage)).toEqual(["empty-scope","construct","destroy"]);
    expect(result.frames.at(-1).title).toBe("Destroy guard");
    expect(result.frames.at(-1).detail).toContain("normal scope exit");
    expect(result.frames.at(-1).detail).toContain("destructor releases its resource");
  });

  it("shows reverse teardown while preserving only fully constructed owners",()=>{
    const result=runCppObjectLifetime({mode:"scope",resources:"first,middle,last",exit:"exception"});
    expect(result.frames.filter(frame=>frame.stage==="destroy").map(frame=>frame.title)).toEqual([
      "Destroy last","Destroy middle","Destroy first",
    ]);
    expect(result.frames.at(-1).rows).toEqual([
      ["first","destructor ran","1"],
      ["middle","destructor ran","2"],
      ["last","destructor ran","3"],
    ]);
  });

  it("keeps unexpected scope exits closed and never claims resource I/O",()=>{
    expect(()=>runCppObjectLifetime({...example,exit:"longjmp"})).toThrow(/Choose normal scope exit/);
    expect(cppRAIIProfile.engine).toBe("cppObjectLifetime");
  });
});
