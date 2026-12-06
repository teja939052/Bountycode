import {describe,it,expect} from "vitest";
import {loopLifecycle,arbitraryAccumulator,nestedVisits,dependentPairs} from "./beginnerLoops";
import {demoForLesson} from "./registry";
import {LANGUAGES,initialValues,type Demo} from "./contracts";
const output=(lab:Demo,v:Record<string,number>)=>{const f=lab.trace(v);return f[f.length-1].output};
describe("beginner loop laboratories",()=>{
 it("binds exact lesson identities",()=>{
  for(const [id,lab] of [["02",loopLifecycle],["15",arbitraryAccumulator],["18",nestedVisits],["19",dependentPairs]] as const)expect(demoForLesson("kinetic.beginner.loops."+id+".v1")).toBe(lab);
 });
 it("matches independent visit count formula including empty loops",()=>{
  for(let start=0;start<=6;start++)for(let end=0;end<=6;end++)for(let step=1;step<=3;step++)expect(output(loopLifecycle,{start,end,step})).toBe(String(start>end?0:Math.floor((end-start)/step)+1));
 });
 it("distinguishes an accumulator from the reset bug",()=>{
  for(let a=-5;a<=9;a++)for(let b=-5;b<=9;b++)for(let c=-5;c<=9;c++)for(let reset=0;reset<=1;reset++)expect(output(arbitraryAccumulator,{a,b,c,reset})).toBe(String(reset?c:a+b+c));
 });
 it("visits each rectangular cell exactly once",()=>{
  for(let rows=0;rows<=4;rows++)for(let cols=0;cols<=4;cols++){
   const frames=nestedVisits.trace({rows,cols});const visits=frames.filter(f=>f.title.startsWith("Visit ("));
   expect(visits.length).toBe(rows*cols);expect(new Set(visits.map(f=>f.title)).size).toBe(rows*cols);
   expect(frames[frames.length-1].output).toBe(String(rows*cols));
  }
 });
 it("visits exactly the distinct unordered index pairs",()=>{
  for(let n=0;n<=6;n++){
   const frames=dependentPairs.trace({n});const pairs=frames.filter(f=>f.title.startsWith("Pair ("));
   expect(pairs.length).toBe(n<2?0:n*(n-1)/2);expect(new Set(pairs.map(f=>f.title)).size).toBe(pairs.length);
   for(const pair of pairs){const m=pair.title.match(/\((\d+),(\d+)\)/)!;expect(Number(m[1])).toBeLessThan(Number(m[2]));}
   expect(frames[frames.length-1].output).toBe(String(n*(n-1)/2));
  }
 });
 it("includes every supported language",()=>{
  for(const lab of [loopLifecycle,arbitraryAccumulator,nestedVisits,dependentPairs])for(const l of LANGUAGES)expect(lab.code!(initialValues(lab),l).trim()).not.toBe("");
 });
});
