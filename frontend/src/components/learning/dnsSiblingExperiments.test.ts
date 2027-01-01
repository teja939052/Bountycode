import {describe,expect,it} from "vitest";
import {dnsResolution} from "../bc2/content_enrichment_v2/dnsResolution.mjs";
import {dnsSiblingExperiments} from "./dnsSiblingExperiments";

function run(id:keyof typeof dnsSiblingExperiments){
  const profile=dnsSiblingExperiments[id];
  const values=Object.fromEntries(profile.fields.map(field=>[field.key,field.initial]));
  return {profile,run:dnsResolution(values)};
}

describe("source-exact sibling DNS profiles",()=>{
  it("maps only the six verified DNS records to represented cache or address behavior",()=>{
    expect(Object.keys(dnsSiblingExperiments).sort()).toEqual([
      "kinetic.batch09.cn.001.v1","kinetic.cn.extension.042.v3","kinetic.cn.extension.043.v3",
      "kinetic.cn.extension.046.v3","kinetic.cn.extension.047.v3","kinetic.cn.extension.048.v3",
    ]);
    for(const profile of Object.values(dnsSiblingExperiments))expect(profile.engine).toBe("dnsResolution");
  });

  it("matches the batch09 cached-A example with exactly 20 seconds remaining",()=>{
    const {run:result}=run("kinetic.batch09.cn.001.v1");
    expect(result.result).toBe(0);
    expect(result.frames.find(frame=>frame.title==="Recursive resolver uses its cache")?.rows[0]).toEqual([
      "Recursive resolver","A 192.0.2.1 · 20s remaining",
    ]);
  });

  it.each([
    ["kinetic.cn.extension.042.v3","A","192.0.2.1"],
    ["kinetic.cn.extension.043.v3","AAAA","2001:db8::1"],
  ] as const)("projects the source %s %s address example",(id,type,address)=>{
    const {run:result}=run(id);
    expect(result.result).toBe(3);
    expect(result.frames.find(frame=>frame.title==="Ask the authoritative server")?.rows[0]).toEqual([
      "Authoritative DNS server",`${type} ${address} · TTL 60s`,
    ]);
  });

  it("shows that the source's 300-second TTL keeps the valid answer cached",()=>{
    const {run:result}=run("kinetic.cn.extension.046.v3");
    expect(result.result).toBe(0);
    expect(result.frames.find(frame=>frame.title==="Recursive resolver uses its cache")?.rows[0][1]).toBe("A 192.0.2.1 · 300s remaining");
  });

  it("traces recursive resolution and includes the zone's authoritative server",()=>{
    const recursive=run("kinetic.cn.extension.047.v3").run;
    expect(recursive.result).toBe(3);
    expect(recursive.frames.map(frame=>frame.title)).toContain("Ask a root server");
    expect(recursive.frames.map(frame=>frame.title)).toContain("Ask a TLD server");
    const authoritative=run("kinetic.cn.extension.048.v3").run;
    expect(authoritative.frames.find(frame=>frame.title==="Ask the authoritative server")?.rows[0][0]).toBe("Authoritative DNS server");
  });
});
