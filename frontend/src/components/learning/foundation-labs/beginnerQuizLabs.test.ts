import {describe,it,expect} from "vitest";
import {beginnerQuizLabs} from "./beginnerQuizLabs";
import {beginnerQuizBindings} from "./beginnerQuizBindings";
import {initialValues,updateControl} from "./contracts";
import {quizDemoForLesson} from "./registry";
describe("animation-first beginner quiz traces",()=>{
 it("binds twenty distinct exact lesson identities and deterministic traces",()=>{
  expect(Object.keys(beginnerQuizBindings)).toHaveLength(20);
  expect(new Set(beginnerQuizLabs.map(d=>d.id)).size).toBe(20);
  for(const [slug,b] of Object.entries(beginnerQuizBindings))expect(quizDemoForLesson(slug)?.id).toBe(b.id);
  for(const d of beginnerQuizLabs){
   const defaults=initialValues(d),variants=[defaults,...d.controls.flatMap(c=>[updateControl(d,defaults,c.key,c.min),updateControl(d,defaults,c.key,c.max)])];
   for(const v of variants){
    const f=d.trace(v);expect(f.length).toBeGreaterThan(1);expect(f.length).toBeLessThan(100);
    expect(f[0].prediction).toBeUndefined();expect(f.at(-1)?.output).toBeDefined();
    for(const step of f.slice(1)){const q=step.prediction!;expect(q.choices).toContain(q.correct);expect(new Set(q.choices).size).toBeGreaterThan(1);expect(step.cells.some(c=>c.label===q.target)).toBe(true);expect(q.why.trim()).not.toBe("");expect(q.misconception.trim()).not.toBe("");}
   }
  }
 });
 it("pins changed-input, empty, negative and early-exit behavior",()=>{
  const out=(id:string,v:Record<string,number>)=>beginnerQuizLabs.find(d=>d.id===id)!.trace(v).at(-1)?.output;
  expect(out("quiz-state-04",{x:9,add:3,mul:2})).toBe("24");
  expect(out("quiz-state-06",{a:2,b:11})).toBe("11,2");
  expect(out("quiz-branching-01",{balance:100,cost:100})).toBe("0");
  expect(out("quiz-loops-03",{n:0})).toBe("0");
  expect(out("quiz-loops-05",{x:0})).toBe("0");
  expect(out("quiz-loops-12",{target:7})).toBe("4");
  expect(out("quiz-loops-13",{n:4})).toBe("1,3");
  expect(out("quiz-loops-15",{a:3,b:-4,d:2})).toBe("1");
  expect(out("quiz-loops-16",{a:-9,b:-2,d:-8})).toBe("-2");
  expect(out("quiz-loops-17",{a:0,b:6})).toBe("6");
  expect(out("quiz-loops-21",{n:1,bug:1})).toBe("0");
 });
});
