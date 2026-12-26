import {describe,expect,it} from "vitest";
import {CT_CONCEPTS} from "./ctModel";
import {TRANSFER_TASKS,transferTask} from "./ctTransfer";

describe("golden CT new-context formative tasks",()=>{
 it("covers all ten concepts with two different prompts and valid answers",()=>{
  expect(Object.keys(TRANSFER_TASKS).sort()).toEqual(CT_CONCEPTS.map(c=>c.id).sort());
  const prompts = new Set<string>();
  for(const c of CT_CONCEPTS){
   expect(TRANSFER_TASKS[c.id]).toHaveLength(2);
   for(let i=0;i<2;i++){
    const q=transferTask(c.id,i);
    expect(prompts.has(q.prompt)).toBe(false);
    prompts.add(q.prompt);
    expect(q.options).toContain(q.answer);
    expect(new Set(q.options).size).toBe(q.options.length);
    expect(q.reason.length).toBeGreaterThan(20);
   }
  }
  expect(prompts.size).toBe(20);
 });
 it("rejects missing and out-of-range fixtures instead of repeating a known question",()=>{
  for(const attempt of [-1,2,0.5])expect(()=>transferTask("GL-001-001",attempt)).toThrow();
  expect(()=>transferTask("unknown",0)).toThrow();
 });
});
