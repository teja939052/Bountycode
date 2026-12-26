// @vitest-environment jsdom
import {describe,it,expect} from "vitest";
import {render,cleanup} from "@testing-library/react";
import {missionBatch01} from "./missionBatch01";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
import {buildTrace,sampleTrace} from "./simulationTrace";
import MissionScene,{missionSceneMatchCount} from "./MissionScene";
describe("batch 01 dedicated visual review",()=>{
 it("resolves each of the 300 lesson identities to exactly one adapter",()=>{
  const ids=Object.keys(missionBatch01).map(slug=>{
   const demo=demoForLesson(slug);expect(demo,slug).toBeDefined();
   expect(missionSceneMatchCount(demo!.id),slug).toBe(1);return demo!.id;
  });
  expect(ids).toHaveLength(300);expect(new Set(ids).size).toBe(300);
 });
 it("mounts each composition at start, transition and final state",()=>{
  for(const slug of Object.keys(missionBatch01)){
   const demo=demoForLesson(slug)!,values=initialValues(demo),trace=buildTrace(demo,values,"observe");
   const last=trace.length-1;
   try{
    const scene=(at:number)=><MissionScene demo={demo} values={values} trace={trace} sample={sampleTrace(trace,at,last,false)}/>;
    const view=render(scene(0));
    for(const at of [0,Math.min(.5,last),last]){
     view.rerender(scene(at));
     expect(view.container.querySelector("[data-mission-scene]"),slug).not.toBeNull();
     expect(view.container.querySelector("svg"),slug).not.toBeNull();
     expect(view.container.innerHTML,slug).not.toMatch(/(?:="NaN"|="Infinity"|="-Infinity")/);
    }
   }finally{cleanup()}
  }
 },120000);
});
