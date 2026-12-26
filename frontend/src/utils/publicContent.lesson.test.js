import {describe,it,expect} from "vitest";
import {validPublicLesson,createContentLoader} from "./publicContent.mjs";

const phases=["feel","discover","predict","build","break","transfer","return"];
const lesson=()=>({kind:"lesson",id:"dsa.demo",version:"1",title:"Example",
 skill_id:"dsa.arrays",mode:"public_formative_read_only",objective:"Trace an array",
 theme:"iris",scenes:phases.map(phase=>({phase,title:phase,narration:"Teaching text",
 ...(phase==="predict"?{prompt:"Choose",options:["A","B"]}:{})}))});

describe("public CDN lesson contract",()=>{
 it("accepts the seven-phase teaching projection",()=>expect(validPublicLesson(lesson())).toBe(true));
 it("rejects unexpected private fields at all nested boundaries",()=>{
  for(const key of ["correct_index","hidden_test_cases","reference_solution","cognitive_mapping"]){
   const v=lesson();v[key]="private";expect(validPublicLesson(v)).toBe(false);
   const w=lesson();w.scenes[2][key]="private";expect(validPublicLesson(w)).toBe(false);
  }
 });
 it("rejects malformed scene order, invalid build flags and incomplete code",()=>{
  const a=lesson();a.scenes.reverse();expect(validPublicLesson(a)).toBe(false);
  const b=lesson();b.scenes[3].visual_lab=false;expect(validPublicLesson(b)).toBe(false);
  const c=lesson();c.scenes[1].code="print(1)";expect(validPublicLesson(c)).toBe(false);
 });
 it("does not read authenticated or unrelated content",async()=>{
  const loader=createContentLoader({fetcher:()=>{throw Error("unexpected fetch")}});
  expect(await loader.get("assessment","secret")).toBeNull();
  expect(await loader.get("lesson","../private")).toBeNull();
 });
});
