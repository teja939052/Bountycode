import {describe,it,expect} from "vitest";
import {beginnerCheckScenes,checkSceneFor} from "./beginnerCheckScenes";
import {beginnerQuizBindings} from "./beginnerQuizBindings";
describe("assessment input visualizations",()=>{
 it("maps each animated lesson once and rejects altered question identity",()=>{
  expect(Object.keys(beginnerCheckScenes).sort()).toEqual(Object.keys(beginnerQuizBindings).sort());
  for(const [slug,scene] of Object.entries(beginnerCheckScenes)){
   expect(checkSceneFor(slug,{step_id:scene.questionId,prompt:scene.prompt})).toBe(scene);
   expect(checkSceneFor(slug,{step_id:scene.questionId,prompt:"different question"})).toBeUndefined();
   expect(checkSceneFor(slug,{step_id:"different id",prompt:scene.prompt})).toBeUndefined();
   expect(Object.keys(scene).sort()).toEqual(["cells","code","label","prompt","questionId"]);
  }
 });
});
