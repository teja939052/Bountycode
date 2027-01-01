import {describe,expect,it} from "vitest";
import {dnsResolution} from "../bc2/content_enrichment_v2/dnsResolution.mjs";
import {dnsResolutionExperiments,dnsResolutionLessonId,dnsResolutionProfile} from "./dnsResolutionExperiment";

describe("source-bound DNS cache capability",()=>{
  it("declares the exact DNS lesson and address-resolution inputs",()=>{
    expect(Object.keys(dnsResolutionExperiments)).toEqual(["kinetic.cn.012.v1"]);
    expect(dnsResolutionLessonId).toBe("kinetic.cn.012.v1");
    expect(dnsResolutionProfile.engine).toBe("dnsResolution");
    expect(dnsResolutionProfile.fields.map(field=>field.key)).toEqual(["host","recordType","answer","ttl","elapsed","cache"]);
  });

  it("reproduces the source's unexpired cached A-record scenario",()=>{
    const input=Object.fromEntries(dnsResolutionProfile.fields.map(field=>[field.key,field.initial]));
    const run=dnsResolution(input);
    expect(run.result).toBe(0);
    expect(run.frames.find(frame=>frame.title==="Recursive resolver uses its cache")?.rows[0]).toEqual([
      "Recursive resolver","A 192.0.2.1 · 20s remaining",
    ]);
  });
});
