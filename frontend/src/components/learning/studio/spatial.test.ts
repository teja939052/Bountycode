// @vitest-environment jsdom
import {afterEach,describe,expect,it,vi} from "vitest";
import {animateLesson} from "./spatial.js";

afterEach(()=>{vi.unstubAllGlobals();document.body.replaceChildren();});

describe("optional lesson entrance motion",()=>{
 it("honors reduced motion",async()=>{
  vi.stubGlobal("matchMedia",()=>({matches:true}));
  const host=document.createElement("div");host.innerHTML='<div class="concept-card"></div>';document.body.append(host);
  const animate=vi.fn();Object.defineProperty(host.firstElementChild,"animate",{value:animate});
  const cleanup=await animateLesson(host,()=>true);cleanup();expect(animate).not.toHaveBeenCalled();
 });
 it("cancels every animation on cleanup",async()=>{
  vi.stubGlobal("matchMedia",()=>({matches:false}));
  const host=document.createElement("div");host.innerHTML='<div class="concept-card"></div><div class="concept-card"></div>';document.body.append(host);
  const cancel=vi.fn();
  for(const node of host.children)Object.defineProperty(node,"animate",{value:vi.fn(()=>({cancel}))});
  const cleanup=await animateLesson(host,()=>true);cleanup();expect(cancel).toHaveBeenCalledTimes(2);
 });
 it("does not animate a stale host",async()=>{
  vi.stubGlobal("matchMedia",()=>({matches:false}));
  const host=document.createElement("div");host.innerHTML='<div class="concept-card"></div>';document.body.append(host);
  const animate=vi.fn();Object.defineProperty(host.firstElementChild,"animate",{value:animate});
  await animateLesson(host,()=>false);expect(animate).not.toHaveBeenCalled();
 });
});
