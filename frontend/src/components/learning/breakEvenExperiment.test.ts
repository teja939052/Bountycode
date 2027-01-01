import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {breakEvenExperiments,breakEvenLessonId,breakEvenProfile} from "./breakEvenExperiment";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";

const initial=Object.fromEntries(breakEvenProfile.fields.map(field=>[field.key,field.initial]));

describe("source-bound quantitative break-even capability",()=>{
  it("binds the exact source ID to the existing bounded break-even recipe",()=>{
    expect(Object.keys(breakEvenExperiments)).toEqual([breakEvenLessonId]);
    expect(breakEvenLessonId).toBe("kinetic.expansion01.quant.022.v1");
    expect(validateTeachingCapability(breakEvenProfile,engineNames)).toEqual([]);
  });

  it("uses the source worked example and compares two plans",()=>{
    const result=runLab("breakEven",initial);
    expect(result.result.plans.map(plan=>plan.breakEvenUnits)).toEqual([30,20]);
    expect(result.result.lowerBreakEvenPlan).toBe("Plan B");
    expect(result.frames.map(frame=>frame.stage)).toEqual(["contribution","break-even","break-even","comparison"]);
  });
});
