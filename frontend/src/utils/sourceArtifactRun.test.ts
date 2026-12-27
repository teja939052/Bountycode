import {describe,it,expect} from "vitest";
import {sourceArtifactRun} from "./dryRunModel.mjs";
import {normalizeTrace} from "./tracePresentation.mjs";
describe("source artifact replay",()=>{
 const raw={version:"revision-source-replay-v1",provenance:"source_artifact",execution_verified:false,title:"Source",frames:[
  {caption:"A",layout:"timeline",cells:[{label:"Cylinder",value:"53"}]},
  {caption:"B",layout:"timeline",cells:[{label:"Cylinder",value:"98"}]}]};
 it("uses exact source frame data and rejects fabricated provenance",()=>{
  expect(sourceArtifactRun(raw)?.scenarios[0].frames[1].cells[0].value).toBe("98");
  expect(sourceArtifactRun({...raw,execution_verified:true})).toBeNull();
  expect(sourceArtifactRun({...raw,frames:[{...raw.frames[0],hidden_tests:[]}]})).toBeNull();
 });
 it("preserves observed exception event metadata only on browser observations",()=>{
  const event={line:2,observed_event:"exception",scope:"main",action:"Exception event",variables:{x:"0"}};
  const base={success:true,execution_verified:false,steps:[event]};
  const observed=normalizeTrace({...base,source:"browser_instrumented"},3);
  expect(observed.steps[0].observedEvent).toBe("exception");
  expect(observed.steps[0].scope).toBe("main");
  expect(normalizeTrace({...base,source:"static_ast"},3).steps[0].observedEvent).toBeUndefined();
 });
});
