import {describe,expect,it} from "vitest";

import {initialValues,updateControl} from "./contracts";
import {variables} from "./variables";

describe("Variables and assignment foundation lab",()=>{
 it("shows mutation as a value copy, not a live link",()=>{
  const frames=variables.trace(initialValues(variables));
  expect(frames.map(frame=>frame.title)).toEqual(["Assign x","Assign y = x","Mutate x"]);
  expect(frames[2].cells.map(cell=>[cell.label,cell.value])).toEqual([
   ["x : int","9"],["y : int","5"],["relationship","separate storage"],
  ]);
  expect(frames.at(-1)?.output).toBe("5");
 });

 it("exposes a deterministic type-error diagnosis and repair",()=>{
  const values=updateControl(variables,initialValues(variables),"challenge",1);
  const frames=variables.trace(values);
  expect(frames.map(frame=>frame.title)).toEqual([
   "Assign x","Assign y = x","Mutate x","Break: type mismatch","Repair the assignment",
  ]);
  expect(frames[3].output).toBe("TypeError: expected int, got string");
  expect(frames.at(-1)?.output).toBe("x=9; y=5");
  expect(frames.at(-1)?.cells.find(cell=>cell.label==="repair")?.status).toBe("checked");
 });

 it("changes the trace when the learner mutates the input",()=>{
  const values=updateControl(variables,initialValues(variables),"replacement",14);
  const frames=variables.trace(values);
  expect(frames[2].cells.find(cell=>cell.label==="x : int")?.value).toBe("14");
  expect(frames[2].cells.find(cell=>cell.label==="y : int")?.value).toBe("5");
  expect(frames).toEqual(variables.trace(values));
 });
});
