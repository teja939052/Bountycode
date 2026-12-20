import {describe,it,expect} from "vitest";
import {normalizeTrace} from "./tracePresentation.mjs";
describe("trace provenance",()=>{
 const sample={success:true,steps:[{line:2,variables:{x:1},action:"Set x"}],stdout:"1"};
 it("does not treat queued, fallback or unverified AST data as recorded execution",()=>{
  expect(normalizeTrace({status:"queued"},3).kind).toBe("queued");
  expect(normalizeTrace({...sample,source:"fallback_trace"},3).kind).toBe("unavailable");
  expect(normalizeTrace({...sample,source:"ast_trace"},3).kind).toBe("unavailable");
 });
 it("never exposes AI output as executed output",()=>{
  const r=normalizeTrace({...sample,source:"ai_trace",execution_verified:false},3);
  expect(r.kind).toBe("illustrative");expect(r.output).toBeNull();
 });
 it("retains verified events but clamps missing or invalid source locations",()=>{
  const r=normalizeTrace({...sample,source:"runtime_trace",execution_verified:true},1);
  expect(r.kind).toBe("recorded");expect(r.steps[0].line).toBeNull();expect(r.steps[0].cells[0].value).toBe("1");
 });
});
