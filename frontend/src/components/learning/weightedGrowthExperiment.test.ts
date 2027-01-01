import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";
import {weightedGrowthExperiments,weightedGrowthLessonId,weightedGrowthProfile} from "./weightedGrowthExperiment";

describe("source-bound weighted growth capability",()=>{
  it("declares the exact cohort ID on the existing validated teaching engine",()=>{
    expect(Object.keys(weightedGrowthExperiments)).toEqual(["kinetic.expansion01.quant.021.v1"]);
    expect(weightedGrowthLessonId).toBe("kinetic.expansion01.quant.021.v1");
    expect(validateTeachingCapability(weightedGrowthProfile,engineNames)).toEqual([]);
    expect(weightedGrowthProfile.engine).toBe("weighted");
    expect(weightedGrowthProfile.fields[0].initial).toBe("20:100,10:400");
    expect(weightedGrowthProfile.fields[0].help).toContain("predict the combined rate before checking");
  });

  it("matches the source example and distinguishes the unweighted trap",()=>{
    const result=runLab(weightedGrowthProfile.engine,{items:weightedGrowthProfile.fields[0].initial}).result;
    expect(result).toBe(12);
    expect((20+10)/2).toBe(15);
  });

  it.each([
    ["10:100,20:100",15],
    ["40:50,10:150",17.5],
    ["0:80,25:320",20],
    ["12:500",12],
  ])("computes baseline-weighted growth for %s",(items,expected)=>{
    const pairs=String(items).split(",").map(value=>value.split(":").map(Number));
    const independent=pairs.reduce((sum,[rate,base])=>sum+rate*base,0)/pairs.reduce((sum,[,base])=>sum+base,0);
    expect(runLab("weighted",{items}).result).toBeCloseTo(independent,10);
    expect(runLab("weighted",{items}).result).toBe(expected);
  });

  it("rejects empty and zero-total baseline data",()=>{
    expect(()=>runLab("weighted",{items:""})).toThrow(/Enter groups/);
    expect(()=>runLab("weighted",{items:"20:0"})).toThrow(/Weights must be positive/);
  });
});
