import { describe, expect, it } from "vitest";
import { prismFrames } from "./prismReplay";
describe("PRISM shared visual replay projection",()=>{
 it("preserves exact fraction values and labels",()=>{
  const {frames,extra}=prismFrames({kind:"quantitative",states:[{label:"Common denominator",value:"24"},{label:"Sum",value:"31/24"}],contrast:[{label:"Sum",value:"1/2"}]});
  expect(frames[1].cells[1].value).toBe("31/24");
  expect(extra[0][0].cells[0].value).toBe("1/2");
 });
 it("renders zero solutions without inventing a board",()=>{
  const {frames}=prismFrames({kind:"constraint",count:0,boards:[]});
  expect(frames[0].cells[0].value).toBe("0");
  expect(frames[0].visual).toBeUndefined();
 });
 it("keeps the authored exact percentage base",()=>{
  const {frames}=prismFrames({kind:"percentage",nodes:[{id:"0",label:"Original",value:"100",scale:1},{id:"1",label:"After increase",value:"120",scale:1},{id:"2",label:"After decrease",value:"96",scale:.8}],edges:[{from:0,to:1,rate:"20",base:"100",delta:"20"},{from:1,to:2,rate:"-20",base:"120",delta:"-24"}]});
  expect(frames[2].caption).toContain("base 120");
  expect(frames[2].cells[2].value).toBe("96");
 });
});
