import assert from "node:assert/strict";
import {test} from "node:test";
import {assessVisualFrames} from "./visualClarity.mjs";

test("scores authored frames by visible state change and labels provenance",()=>{
 const result=assessVisualFrames([
  {caption:"Start",cells:[{label:"i",value:"0"}]},
  {caption:"Increment",cells:[{label:"i",value:"1"}]},
 ],"authored_model");
 assert.equal(result.ok,true); assert.equal(result.changedTransitions,1);
 assert.match(result.evidenceLabel,/not recorded execution/);
});

test("fails a static or malformed sequence without inventing evidence",()=>{
 const result=assessVisualFrames([
  {caption:"Start",cells:[{label:"i",value:"0"}]},
  {caption:"Still",cells:[{label:"i",value:"0"}]},
 ],"authored_model");
 assert.equal(result.ok,false); assert.deepEqual(result.issues,["no_state_change"]);
 assert.match(result.evidenceLabel,/not recorded execution/);
});
