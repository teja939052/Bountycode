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

it("shows contrast arrangements and explicit zero-solution cases",()=>{
 const {frames,extra}=prismFrames({kind:"constraint",count:1,boards:[{A:2,B:3,C:1,D:4}],contrasts:[
  {label:"Removed clue",count:2,boards:[{A:1,B:2,C:3,D:4},{A:2,B:3,C:1,D:4}]},
  {label:"Conflicting clue",count:0,boards:[]},
 ]});
 expect(frames[0].cells.map(c=>c.value)).toEqual(["C","A","B","D"]);
 expect(extra[0][0].caption).toContain("Removed clue");
 expect(extra[1][0].cells[0].value).toBe("0");
});
