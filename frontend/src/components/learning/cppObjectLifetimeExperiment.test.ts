import {describe,expect,it} from "vitest";
import {runCppObjectLifetime} from "../bc2/content_enrichment_v2/cppObjectLifetime.mjs";
import {cppObjectLifetimeExperiments,cppReferenceLessonId,cppReferenceProfile} from "./cppObjectLifetimeExperiment";

const example=Object.fromEntries(cppReferenceProfile.fields.map(field=>[field.key,field.initial]));

describe("source-bound C++ object/reference/lifetime capability",()=>{
  it("keeps the exact references source identity and verified example",()=>{
    expect(Object.keys(cppObjectLifetimeExperiments)).toEqual(["kinetic.cpp.001.v1"]);
    expect(cppReferenceLessonId).toBe("kinetic.cpp.001.v1");
    const result=runCppObjectLifetime(example);
    expect(result.result).toBe(8);
    expect(result.frames.at(-1).rows).toEqual([
      ["x","8","Referred by r"],["y","8","Value object"],["r","—","Still aliases x"],
    ]);
  });

  it("matches independent alias mutation cases without rebinding",()=>{
    for(const [initial,source,expected] of [[3,8,8],[-4,11,11],[7,7,7],[900,-25,-25]]){
      const values={x:initial,y:source};
      const lvalueReference="x";
      values[lvalueReference]=values.y;
      expect(runCppObjectLifetime({...example,objects:`x:${initial},y:${source}`}).result).toBe(expected);
      expect(values.x).toBe(expected);
    }
  });

  it("models reverse destruction at scope exit and during ordinary exception unwinding",()=>{
    for(const exit of ["normal","exception"]){
      const result=runCppObjectLifetime({mode:"scope",resources:"guard,file,buffer",exit});
      expect(result.result).toBe(3);
      expect(result.frames.filter(frame=>frame.stage==="destroy").map(frame=>frame.title)).toEqual([
        "Destroy buffer","Destroy file","Destroy guard",
      ]);
      expect(result.frames.at(-1).detail).toContain(exit==="exception"?"ordinary exception unwinding":"normal scope exit");
    }
  });

  it("rejects invalid reference bindings, ambiguous objects and unsupported lifetime exits",()=>{
    expect(()=>runCppObjectLifetime({...example,objects:"x:3,x:8"})).toThrow(/unique name/);
    expect(()=>runCppObjectLifetime({...example,bind:"missing"})).toThrow(/listed object/);
    expect(()=>runCppObjectLifetime({...example,reference:"x"})).toThrow(/distinct valid name/);
    expect(()=>runCppObjectLifetime({mode:"scope",resources:"guard,guard",exit:"normal"})).toThrow(/unique name/);
    expect(()=>runCppObjectLifetime({mode:"scope",resources:"guard",exit:"longjmp"})).toThrow(/Choose normal scope exit/);
  });
});
