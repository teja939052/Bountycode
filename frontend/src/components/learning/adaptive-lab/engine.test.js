import { describe, expect, it } from "vitest";
import { buildLab, controls, diagnose, contextualHint, nextChallenge, modelFromObservations, selectContrast } from "./engine.js";

describe("adaptive formative runtime", () => {
  it("matches independent reference implementations for all bounded inputs", () => {
    for (let start=0;start<=6;start++) for(let end=0;end<=12;end++) for(let stride=1;stride<=3;stride++){
      let total=0;
      for(let i=start;i<=end;i+=stride) total+=i;
      const lab=buildLab("sum",{start,end,stride});
      expect(lab.result).toBe(total);
      expect(lab.frames.at(-1).event).toBe("stop");
    }
    for(let size=2;size<=9;size++) for(let threshold=0;threshold<=12;threshold++) for(let seed=0;seed<=9;seed++){
      const lab=buildLab("count",{size,threshold,seed});
      expect(lab.result).toBe(lab.frames[0].vars.array.filter(x=>x>=threshold).length);
    }
    for(let size=2;size<=10;size++) for(let target=0;target<=22;target++) for(let offset=0;offset<=3;offset++){
      const lab=buildLab("search",{size,target,offset});
      expect(lab.result).toBe(lab.frames[0].vars.array.indexOf(target));
    }
  });
  it("identifies matching alternative executions without claiming a diagnosis", () => {
    const lab=buildLab("sum",{start:1,end:5,stride:1});
    const answer=buildLab("sum",lab.params,"exclusive").result;
    const result=diagnose(lab,answer);
    expect(result.correct).toBe(false);
    expect(result.hypotheses.some(h=>h.id==="exclusive")).toBe(true);
    expect(result.divergence).toBeTruthy();
    expect(result.discriminator.distinguishes).toBe(true);
    expect(result.message).toMatch(/hypothesis|models/i);
  });
  it("does not invent a misconception for an unmatched answer",()=>{
    const result=diagnose(buildLab("sum"),99999);
    expect(result.correct).toBe(false);
    expect(result.hypotheses).toEqual([]);
    expect(result.message).toMatch(/not a diagnosis/);
  });
  it("uses a distinct case and state-derived hints",()=>{
    for(const kind of ["sum","count","search"]){
      const lab=buildLab(kind);
      expect(nextChallenge(lab).params).not.toEqual(lab.params);
      expect(contextualHint(lab,0,null,1)).toContain(lab.code[0]);
      expect(diagnose(lab,lab.result).correct).toBe(true);
      expect(controls(kind).length).toBeGreaterThan(0);
    }
  });
  it("rejects invalid input and mutation names",()=>{
    expect(()=>buildLab("sum",{stride:0})).toThrow();
    expect(()=>buildLab("search",{size:1000})).toThrow();
    expect(()=>buildLab("sum",{},"arbitrary")).toThrow();
    expect(()=>diagnose(buildLab("sum"),NaN)).toThrow();
  });
});

describe("cross-case formative inference",()=>{
  it("preserves ambiguity until a distinct observation separates hypotheses",()=>{
    const kind="sum",p={start:1,end:5,stride:1};
    const lab=buildLab(kind,p);
    const first={kind,params:p,answer:10,assisted:false};
    const state=modelFromObservations(kind,[first]);
    expect(state.leading.map(m=>m.id)).toContain("exclusive");
    const next=selectContrast(lab,[first]);
    expect(next.params).not.toEqual(p);
    const second={kind,params:next.params,answer:buildLab(kind,next.params,"exclusive").result,assisted:false};
    const combined=modelFromObservations(kind,[first,second]);
    expect(combined.observations).toBe(2);
    expect(combined.leading.map(m=>m.id)).toEqual(["exclusive"]);
  });
  it("does not count repeated or initially assisted cases",()=>{
    const kind="sum",p={start:1,end:5,stride:1};
    const assisted={kind,params:p,answer:10,assisted:true};
    const repeat={...assisted,assisted:false};
    expect(modelFromObservations(kind,[assisted,repeat]).observations).toBe(0);
    expect(modelFromObservations(kind,[repeat,repeat]).observations).toBe(1);
  });
});
