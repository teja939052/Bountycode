import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";
import {translationUnitExperiments,translationUnitLessonId,translationUnitProfile} from "./translationUnitExperiment";

const example=Object.fromEntries(translationUnitProfile.fields.map(field=>[field.key,field.initial]));

describe("source-bound C translation-unit capability",()=>{
  it("uses the exact source ID and existing deterministic lab registry",()=>{
    expect(Object.keys(translationUnitExperiments)).toEqual(["kinetic.c.001.v1"]);
    expect(translationUnitLessonId).toBe("kinetic.c.001.v1");
    expect(validateTeachingCapability(translationUnitProfile,engineNames)).toEqual([]);
    expect(engineNames).toContain("translationUnits");
  });

  it("traces header declaration, separate object files, then successful symbol resolution",()=>{
    const result=runLab(translationUnitProfile.engine,example);
    expect(result.result).toBe("links successfully");
    expect(result.frames.map(frame=>frame.stage)).toEqual(["sources","preprocess","compile","link"]);
    expect(result.frames[1].rows).toEqual([["util.h","twice"]]);
    expect(result.frames[2].rows).toEqual([
      ["main.c","util.h declarations expanded","Object file produced"],
      ["util.c","Preprocessed independently","Object file produced"],
    ]);
    expect(result.frames[3].rows).toEqual([["twice","util.c","Definition"]]);
  });

  it("keeps declaration visibility distinct from whether a definition is linked",()=>{
    expect(runLab(translationUnitProfile.engine,{...example,declarations:""}).result).toBe("compile error");
    expect(runLab(translationUnitProfile.engine,{...example,definitions:""}).result).toBe("unresolved symbol");
  });
});
