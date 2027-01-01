import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {cIntegerPromotionsExperiments,cIntegerPromotionsLessonId,cIntegerPromotionsProfile} from "./cIntegerPromotionsExperiment";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";

describe("source-bound C integer-promotion capability",()=>{
  it("maps only the exact C outcome to the shared deterministic recipe",()=>{
    expect(Object.keys(cIntegerPromotionsExperiments)).toEqual(["kinetic.c.005.v1"]);
    expect(cIntegerPromotionsLessonId).toBe("kinetic.c.005.v1");
    expect(validateTeachingCapability(cIntegerPromotionsProfile,engineNames)).toEqual([]);
  });

  it("replays the authored 250 + 10 example as int 260 then unsigned-char 4",()=>{
    const trace=runLab(cIntegerPromotionsProfile.engine,Object.fromEntries(cIntegerPromotionsProfile.fields.map(field=>[field.key,field.initial])));
    expect(trace.result).toEqual({a:250,b:10,promotedType:"int",sum:260,destinationType:"unsigned char",stored:4});
    expect(trace.frames.map(frame=>frame.stage)).toEqual(["declaration","promotion","conversion"]);
  });
});
