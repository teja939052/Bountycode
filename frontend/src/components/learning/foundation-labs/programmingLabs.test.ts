import {describe,it,expect} from "vitest";
import {programmingLabs,programmingBindings} from "./programmingLabs";
import {demoForLesson} from "./registry";
import {initialValues,updateControl} from "./contracts";

const expected=["82","2 9","7","9 3","8 2","4","15"];
describe("Programming foundation models",()=>{
 it("binds all seven source identities and produces the authored default outputs",()=>{
  expect(Object.keys(programmingBindings)).toHaveLength(7);
  for(const [slug,id] of Object.entries(programmingBindings))expect(demoForLesson(slug)?.id).toBe(id);
  expect(programmingLabs.map(d=>d.trace(initialValues(d)).at(-1)?.output)).toEqual(expected);
 });
 it("replays deterministically at all control endpoints without changing input",()=>{
  for(const d of programmingLabs){
   const values=initialValues(d);
   for(const v of [values,...d.controls.flatMap(c=>[updateControl(d,values,c.key,c.min),updateControl(d,values,c.key,c.max)])]){
    const before={...v};const frames=d.trace(v);
    expect(frames.length).toBeGreaterThan(1);
    expect(frames.length).toBeLessThan(20);
    expect(frames).toEqual(d.trace(v));
    expect(v).toEqual(before);
    expect(frames.at(-1)?.output).toBeDefined();
   }
  }
 });
 it("distinguishes insertion, append and assignment timing",()=>{
  const out=(id:string,v:Record<string,number>)=>programmingLabs.find(d=>d.id===id)!.trace(v).at(-1)?.output;
  expect(out("programming-cpp-map",{key:3,next:9})).toBe("3 4");
  expect(out("programming-python-list",{next:9,append:1})).toBe("8 4");
  expect(out("programming-python-dict",{insert:1,next:8})).toBe("3 3");
  expect(out("programming-java-interface",{implementation:1,fixed:4,alternate:9})).toBe("9");
  expect(out("programming-pseudo-trace",{x:5,y:10,next:2,early:1})).toBe("12");
 });
});
