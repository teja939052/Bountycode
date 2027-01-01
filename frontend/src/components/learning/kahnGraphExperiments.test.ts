import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {kahnCycleLessonId,kahnGraphExperiments,kahnOrderProfile,kahnOrderingLessonId} from "./kahnGraphExperiments";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";

const initial=(profile:typeof kahnOrderProfile)=>Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));

describe("source-bound Kahn graph ordering capabilities",()=>{
  it("keeps the exact source IDs and uses the existing deterministic topological recipe",()=>{
    expect(Object.keys(kahnGraphExperiments)).toEqual([kahnOrderingLessonId,kahnCycleLessonId]);
    for(const profile of Object.values(kahnGraphExperiments)){
      expect(validateTeachingCapability(profile,engineNames)).toEqual([]);
    }
    const result=runLab(kahnOrderProfile.engine,initial(kahnOrderProfile));
    expect(result.result).toEqual([0,1,2,3]);
    expect(result.frames.some(frame=>frame.graph?.directed)).toBe(true);
    expect(result.frames.at(-1).detail).toContain("Zero-indegree queue");
  });

  it("keeps the authored acyclic example's order while exposing the cycle counterexample",()=>{
    const authored={n:"4",edges:"0:1,0:2,2:3"};
    expect(runLab("topo",authored).result).toEqual([0,1,2,3]);
    const cycle=runLab("topo",{n:"2",edges:"0:1,1:0"});
    expect(cycle.result).toBeNull();
    expect(cycle.frames.at(-1).title).toBe("Cycle detected");
    expect(cycle.frames.at(-1).detail).toContain("positive indegree");
  });

  it("rejects malformed directed edges and invalid vertex counts",()=>{
    expect(()=>runLab("topo",{n:"2",edges:"0:2"})).toThrow(/from/);
    expect(()=>runLab("topo",{n:"0",edges:""})).toThrow(/whole numbers/);
  });
});