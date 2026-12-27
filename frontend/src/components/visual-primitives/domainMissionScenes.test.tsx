// @vitest-environment jsdom
import {describe,it,expect,afterEach} from "vitest";
import {render,cleanup,screen} from "@testing-library/react";
import {demoForLesson} from "../learning/foundation-labs/registry";
import {initialValues} from "../learning/foundation-labs/contracts";
import {missionBatch01} from "../learning/foundation-labs/missionBatch01";
import PacketTracer,{packetState} from "./PacketTracer";
import MathCanvas,{mathSceneIds} from "./MathCanvas";
afterEach(cleanup);
describe("explicit domain mission compositions",()=>{
 it("matches the existing registry for all dedicated picture adapters",()=>{
  const labs=Object.keys(missionBatch01).map(demoForLesson);
  expect(labs.filter(l=>l&&mathSceneIds.includes(l.id))).toHaveLength(15);
  expect(labs.filter(l=>l?.id==="cn-ipv4-ttl")).toHaveLength(1);
 });
 it("moves to the actual exhausted router without forwarding past it",()=>{
  const demo=demoForLesson("kinetic.cn.extension.036.v3")!;
  for(let ttl=1;ttl<=8;ttl++)for(let hops=1;hops<=8;hops++){
   const frames=demo.trace({ttl,hops}),last=frames.at(-1)!,previous=frames.at(-2)!;
   const state=packetState(previous,last,1);
   expect(state.to).toBe(Math.min(ttl,hops));
   expect(state.dropped).toBe(hops>=ttl);
   expect(state.ttl).toBe(Math.max(0,ttl-hops));
  }
  const frames=demo.trace({ttl:2,hops:5});
  const {container}=render(<PacketTracer before={frames[1]} after={frames[2]} phase={1} hops={5} initialTTL={2}/>);
  expect(container.querySelector('[data-primitive="packet-drop"]')).not.toBeNull();
  expect(container.querySelector('[data-primitive="packet-tracer"]')).toBeNull();
 });
 it("renders exact quantity and motion scenes for all adapters and their boundary inputs",()=>{
  for(const id of Object.keys(missionBatch01)){
   const demo=demoForLesson(id)!;if(!mathSceneIds.includes(demo.id))continue;
   const defaults=initialValues(demo);
   for(const values of [defaults,...demo.controls.map(c=>({...defaults,[c.key]:c.min})),...demo.controls.map(c=>({...defaults,[c.key]:c.max}))]){
    const frames=demo.trace(values);const result=frames.at(-1)!,previous=frames.at(-2)??result;
    const {container,unmount}=render(<MathCanvas id={demo.id} values={values} before={previous} after={result} phase={1}/>);
    expect(container.querySelector("svg"),id).not.toBeNull();
    expect(container.innerHTML,id).not.toMatch(/NaN|Infinity/);
    unmount();
   }
  }
 });
});
