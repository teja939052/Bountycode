import {describe,expect,it} from "vitest";
import {sampleFilm,sampleSectionProgress,magneticOffset,clamp} from "./cinematicModel";
describe("cinematic motion contract",()=>{
 it("has deterministic reversible camera and sculpture poses",()=>{
  const positions=Array.from({length:301},(_,i)=>i/100);
  const forward=positions.map(p=>sampleFilm(p,1.5));
  expect([...positions].reverse().map(p=>sampleFilm(p,1.5)).reverse()).toEqual(forward);
 });
 it("clamps invalid and overscrolled values",()=>{
  expect(sampleFilm(-1)).toEqual(sampleFilm(0));expect(sampleFilm(100)).toEqual(sampleFilm(3));
  expect(sampleFilm(NaN)).toEqual(sampleFilm(0));
  expect(clamp(Infinity)).toBe(0);
 });
 it("keeps all camera components finite for narrow viewports",()=>{
  for(const aspect of [0,.3,.8,1,1.5,NaN])for(const p of [0,.1,1,1.5,2,3])expect(Object.values(sampleFilm(p,aspect)).every(Number.isFinite)).toBe(true);
 });
 it("assembles the three ribbons smoothly",()=>{
  expect(sampleFilm(0).spread).toBeGreaterThan(sampleFilm(1).spread);
  expect(sampleFilm(2).spread).toBe(0);expect(sampleFilm(3).spread).toBe(0);
  for(const p of [1,2])expect(Math.abs(sampleFilm(p-.001).spread-sampleFilm(p+.001).spread)).toBeLessThan(.0001);
 });
 it("makes entrance dolly independent from later seeking",()=>{
  expect(sampleFilm(0,1,0).z).toBeGreaterThan(sampleFilm(0,1,1).z);
  expect(sampleFilm(2,1,0)).toEqual(sampleFilm(2,1,1));
 });
 it("maps the reserved scroll range to the complete film",()=>{
  expect(sampleSectionProgress(-.5)).toBe(0);expect(sampleSectionProgress(.5)).toBe(1.5);expect(sampleSectionProgress(1.2)).toBe(3);
 });
 it("bounds magnetic movement and guards degenerate rectangles",()=>{
  expect(magneticOffset(1000,1000,0,0,50,40)).toEqual({x:12,y:9});
  expect(magneticOffset(25,20,0,0,50,40)).toEqual({x:0,y:0});
  expect(magneticOffset(5,5,0,0,0,0)).toEqual({x:0,y:0});
  expect(magneticOffset(NaN,5,0,0,20,20)).toEqual({x:0,y:0});
 });
});
