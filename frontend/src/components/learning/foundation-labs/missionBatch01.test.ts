import {describe,it,expect} from "vitest";
import {missionBatch01} from "./missionBatch01";
import {demoForLesson} from "./registry";
import {initialValues,updateControl} from "./contracts";
import {buildTrace} from "./simulationTrace";
import {missionEntities,themeFor} from "./missionPictureModel";
describe("game mission batch 01",()=>{
 it("keeps exactly 300 distinct existing versioned bindings",()=>{expect(Object.keys(missionBatch01)).toHaveLength(300);for(const [id,b] of Object.entries(missionBatch01)){expect(b.version,id).toBeTruthy();expect(b.skillId,id).toBeTruthy();expect(demoForLesson(id),id).toBeDefined();expect(themeFor(b.domain).accent).toMatch(/^#/)}});
 it("replays actual authored traces for defaults and each individual input boundary",()=>{
  for(const id of Object.keys(missionBatch01)){
   const demo=demoForLesson(id)!;const defaults=initialValues(demo);
   for(const v of [defaults,...demo.controls.flatMap(c=>[updateControl(demo,defaults,c.key,c.min),updateControl(demo,defaults,c.key,c.max)])]){
    const t=buildTrace(demo,v,"observe");expect(t.length,id).toBeGreaterThan(0);expect(buildTrace(demo,v,"observe"),id).toEqual(t);
    for(let i=1;i<t.length;i++){const before=t[i-1].frame,after=t[i].frame;expect(missionEntities(before,after,0).map(c=>[c.label,c.value]).sort(),id).toEqual(before.cells.map(c=>[c.label,c.value]).sort());expect(missionEntities(before,after,1).map(c=>[c.label,c.value]).sort(),id).toEqual(after.cells.map(c=>[c.label,c.value]).sort())}
   }
  }
 });
});
