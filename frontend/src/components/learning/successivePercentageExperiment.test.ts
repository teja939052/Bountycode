import {describe,expect,it} from "vitest";
import {engineNames,runLab} from "../bc2/content_enrichment_v2/engines.mjs";
import {validateTeachingCapability} from "./teachingCapabilityRegistry";
import {successivePercentageExperiments,successivePercentageLessonId,successivePercentageProfile} from "./successivePercentageExperiment";

describe("source-bound successive percentage capability",()=>{
  it("declares the exact lesson on the existing percentage engine",()=>{
    expect(Object.keys(successivePercentageExperiments)).toEqual(["kinetic.quant.007.v1"]);
    expect(successivePercentageLessonId).toBe("kinetic.quant.007.v1");
    expect(validateTeachingCapability(successivePercentageProfile,engineNames)).toEqual([]);
    expect(successivePercentageProfile.engine).toBe("percent");
  });

  it("matches the source example while rejecting simple percentage addition",()=>{
    const result=runLab("percent",{base:"100",rates:"20,-20"}).result;
    expect(result).toBe(96);
    expect(100*(1+(20-20)/100)).toBe(100);
  });

  it.each([
    [100,"20,-20",96],
    [100,"10,10",121],
    [250,"-10,20",270],
    [80,"0,-25,20",72],
  ])("matches independent multiplier composition from base %s and rates %s",(base,rates,expected)=>{
    const factors=String(rates).split(",").map(Number);
    const independent=Number((Number(base)*factors.reduce((amount,rate)=>amount*(1+rate/100),1)).toFixed(6));
    expect(runLab("percent",{base:String(base),rates:String(rates)}).result).toBeCloseTo(independent,10);
    expect(runLab("percent",{base:String(base),rates:String(rates)}).result).toBe(expected);
  });

  it("rejects an empty base, malformed rates and rates outside the engine range",()=>{
    expect(()=>runLab("percent",{base:"",rates:"20,-20"})).toThrow(/Enter a number/);
    expect(()=>runLab("percent",{base:"100",rates:"20,broken"})).toThrow(/whole numbers/);
    expect(()=>runLab("percent",{base:"100",rates:"20,1001"})).toThrow(/whole numbers/);
  });
});
