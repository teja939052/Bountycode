import {test,expect} from "vitest";
import {sourceSegments,sourceVisuals,sourceChoice} from "./revisionSourceVisuals.mjs";
test("exact source values and arithmetic fragments are preserved without evaluation",()=>{
 const text="Input [4,4,2,3]. Differences are 15, 15, 15. 4*5=20 and 3+20-3=20.";
 const models=sourceVisuals(text);
 expect(models.map(m=>m.fragment)).toEqual(["[4,4,2,3]","15, 15, 15","4*5=20","3+20-3=20"]);
 expect(models[0].cells.map(c=>c.value)).toEqual(["4","4","2","3"]);
 expect(models[3].cells.map(c=>c.value)).toEqual(["3+20-3","20"]);
 expect(sourceVisuals("2+2=5")[0].cells.at(-1).value).toBe("5"); // presentation never regrades
});
test("never interprets thousands separators, variable expressions or comparison operators as calculations",()=>{
 for(const text of ["1,000,000", "x+2=3", "4+2==6", "x=3","A conceptual explanation without numbers."])
  expect(sourceVisuals(text)).toEqual([]);
});
test("preserves arrow source and complete prose in reading segments",()=>{
 const text="HTTP → TCP → IP\nFirst divide by 3.5. Then compare.";
 expect(sourceVisuals(text)[0].cells.map(c=>c.value)).toEqual(["HTTP","TCP","IP"]);
 expect(sourceSegments(text).join("")).toBe(text);
 expect(sourceSegments("A. ".repeat(100)).join("")).toBe("A. ".repeat(100));
});

test("source choice never guesses an index or ambiguous match",()=>{
 const options=[{id:"B",text:"two"},{id:"A",text:"one"}];
 expect(sourceChoice(options,"A","").id).toBe("A");
 expect(sourceChoice(options,"","two").id).toBe("B");
 expect(sourceChoice(options,"0","two")).toBeNull();
 expect(sourceChoice([{id:"x",text:"same"},{id:"y",text:"same"}],"","same")).toBeNull();
});

test("author-delimited conceptual clauses stay verbatim, without causal inference",()=>{
 const text="TCP provides reliable delivery; UDP sends datagrams without delivery guarantees.";
 const m=sourceVisuals(text)[0];
 expect(m.kind).toBe("clauses");
 expect(m.cells.map(c=>c.value)).toEqual(["TCP provides reliable delivery","UDP sends datagrams without delivery guarantees."]);
 expect(sourceVisuals("x = 1; y = 2;")).toEqual([]);
});
