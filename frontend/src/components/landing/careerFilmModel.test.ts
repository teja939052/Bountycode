import {describe,expect,it} from "vitest";
import {cameraKeys,clampProgress,sampleCamera,sampleTraveller} from "./careerFilmModel";
describe("career film deterministic motion",()=>{
 it("hits the three authored camera keyframes",()=>{
  cameraKeys.forEach((key,i)=>{
   const pose=sampleCamera(i);
   (Object.keys(key) as (keyof typeof key)[]).forEach(k=>expect(pose[k]).toBeCloseTo(key[k],8));
   expect(sampleTraveller(i).x).toBe(-10+10*i);
  });
 });
 it("returns identical samples when scrolling backward",()=>{
  const progress=Array.from({length:201},(_,i)=>i/100);
  const forward=progress.map(p=>[sampleCamera(p,.8),sampleTraveller(p)]);
  expect([...progress].reverse().map(p=>[sampleCamera(p,.8),sampleTraveller(p)]).reverse()).toEqual(forward);
 });
 it("clamps invalid progress and returns finite camera poses",()=>{
  expect(clampProgress(-1)).toBe(0);expect(clampProgress(5)).toBe(2);expect(clampProgress(NaN)).toBe(0);
  for(const p of [-1,NaN,0,1,2,3])for(const a of [0,.5,1,2,NaN])expect(Object.values(sampleCamera(p,a)).every(Number.isFinite)).toBe(true);
 });
 it("frames narrow viewports and allows a finite entrance dolly",()=>{
  expect(sampleCamera(0,.7).z).toBeGreaterThan(sampleCamera(0,1).z);
  expect(sampleCamera(0,1,0).z).toBeGreaterThan(sampleCamera(0,1,1).z);
  expect(sampleCamera(1,1,0)).toEqual(sampleCamera(1,1,1));
 });
 it("crosses the connecting bridges at their centers",()=>{
  for(const p of [.5,1.5])expect(sampleTraveller(p).z).toBeCloseTo(0,8);
 });
});
