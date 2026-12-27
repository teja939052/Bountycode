// @vitest-environment jsdom
import {describe,it,expect,afterEach} from "vitest";
import {render,cleanup} from "@testing-library/react";
import {missionBatch01} from "../learning/foundation-labs/missionBatch01";
import {demoForLesson} from "../learning/foundation-labs/registry";
import {initialValues} from "../learning/foundation-labs/contracts";
import RelationalGrid,{relationalSceneIds,joinInputs,emittedPairs} from "./RelationalGrid";
import SchedulerTrack,{schedulerSceneIds,roundRobinSegments} from "./SchedulerTrack";
import ElasticContainer,{elasticSceneIds} from "./ElasticContainer";
import ArrayShiftScene,{arrayShiftSceneIds} from "./ArrayShiftScene";
import MemoryAllocationScene,{memoryAllocationSceneIds,residentPage} from "./MemoryAllocationScene";
afterEach(cleanup);
describe("additional dedicated mission pictures",()=>{
 it("binds all 33 adapters to existing batch identities",()=>{
  const ids=[...relationalSceneIds,...schedulerSceneIds,...elasticSceneIds,...arrayShiftSceneIds,...memoryAllocationSceneIds];
  expect(new Set(ids).size).toBe(33);
  const actual=new Set(Object.keys(missionBatch01).map(s=>demoForLesson(s)?.id));
  for(const id of ids)expect(actual.has(id),id).toBe(true);
 });
 it("uses only real row identities and exactly the emitted pair labels",()=>{
  for(const slug of Object.keys(missionBatch01)){
   const demo=demoForLesson(slug)!;if(!relationalSceneIds.includes(demo.id))continue;
   const initial=initialValues(demo);
   for(const v of [initial,...demo.controls.flatMap(c=>[{...initial,[c.key]:c.min},{...initial,[c.key]:c.max}])]){
    const f=demo.trace(v),out=f.at(-1)!,rows=joinInputs(demo.id,v),pairs=emittedPairs(demo.id,out);
    expect(pairs.map(p=>p.label).join(",")||"empty",slug).toBe(out.output);
    for(const pair of pairs){if(pair.left)expect(rows.left.some(r=>r.id===pair.left),slug).toBe(true);if(pair.right)expect(rows.right.some(r=>r.id===pair.right),slug).toBe(true)}
    const {container,unmount}=render(<RelationalGrid id={demo.id} values={v} before={f[0]} after={out} phase={1}/>);
    expect(container.querySelectorAll("[data-pair]")).toHaveLength(pairs.length);unmount();
   }
  }
 });
 it("round-robin work and context switches agree with independent totals for every legal combination",()=>{
  for(let burst=1;burst<=12;burst++)for(let q=1;q<=12;q++)for(let overhead=0;overhead<=3;overhead++){
   const s=roundRobinSegments(burst,q,overhead),sum=s.reduce((a,b)=>a+b.duration,0);
   expect(sum).toBe(2*burst+(2*Math.ceil(burst/q)-1)*overhead);
   expect(s.filter(x=>x.label==="A").reduce((a,b)=>a+b.duration,0)).toBe(burst);
   expect(s.filter(x=>x.label==="B").reduce((a,b)=>a+b.duration,0)).toBe(burst);
  }
 });
 it("treats reference metadata updates as the same resident page",()=>{expect(residentPage("1 / last 3")).toBe(residentPage("1 / last 6"));expect(residentPage("1 / bit 0")).toBe(residentPage("1 / bit 1"));expect(residentPage("2")).not.toBe(residentPage("1"))});
 it("renders all remaining adapters for defaults and single-control bounds without invalid geometry",()=>{
  for(const slug of Object.keys(missionBatch01)){
   const demo=demoForLesson(slug)!,id=demo.id,initial=initialValues(demo);
   if(![...schedulerSceneIds,...elasticSceneIds,...arrayShiftSceneIds,...memoryAllocationSceneIds].includes(id))continue;
   for(const v of [initial,...demo.controls.flatMap(c=>[{...initial,[c.key]:c.min},{...initial,[c.key]:c.max}])]){
    const f=demo.trace(v);
    for(let i=1;i<f.length;i++){
     const props={id,values:v,before:f[i-1],after:f[i],phase:.6};
     const view=schedulerSceneIds.includes(id)?<SchedulerTrack {...props}/>:elasticSceneIds.includes(id)?<ElasticContainer {...props}/>:arrayShiftSceneIds.includes(id)?<ArrayShiftScene {...props}/>:<MemoryAllocationScene {...props}/>;
     const {container,unmount}=render(view);expect(container.innerHTML,slug).not.toMatch(/NaN|Infinity/);unmount();
    }
   }
  }
 });
});
