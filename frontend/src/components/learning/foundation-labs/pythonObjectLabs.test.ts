import {describe,it,expect} from "vitest";
import {nestedAliases,generatorState} from "./pythonObjectLabs";
import {demoForLesson} from "./registry";
const last=(f:ReturnType<typeof nestedAliases.trace>)=>f[f.length-1];
describe("Python object identity and generator state",()=>{
 it("binds exact authored lessons",()=>{
  expect(demoForLesson("kinetic.python.nested-list-init.v2")).toBe(nestedAliases);
  expect(demoForLesson("kinetic.python.yield-state.v2")).toBe(generatorState);
 });
 it("distinguishes repeated references from independent rows",()=>{
  for(let shared=0;shared<=1;shared++)for(let column=0;column<2;column++)for(let value=0;value<=9;value++){
   const row=[0,0];row[column]=value;
   expect(last(nestedAliases.trace({shared,column,value})).output).toBe(JSON.stringify([row,shared?row:[0,0]]));
  }
 });
 it("returns exactly the requested prefix and exhaustion markers",()=>{
  for(let n=0;n<=6;n++)for(let requests=0;requests<=7;requests++){
   const expected=Array.from({length:requests},(_,i)=>i<n?String(i*2):"end").join(",")||"empty";
   expect(last(generatorState.trace({n,requests})).output).toBe(expected);
  }
 });
});
