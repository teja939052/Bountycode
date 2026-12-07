import {describe,it,expect} from "vitest";
import {samplePlan,sampleDestination} from "./demoSchedule";
describe("demo scheduling only",()=>{it("never exceeds budget or schedules completed samples",()=>{for(let budget=0;budget<=720;budget++){const plan=samplePlan(budget,[0,2]);expect(plan.planned).toBeLessThanOrEqual(budget);expect(plan.missions.every(m=>m.index!==0&&m.index!==2)).toBe(true);expect(plan.planned+plan.remaining).toBe(budget)}});it("links to exact lesson and language",()=>expect(sampleDestination(4,"java")).toBe("/demo/journey?concept=binary-search&lang=java"))});
