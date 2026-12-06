import {describe,it,expect} from "vitest";
import {safeReturnTo,returnState} from "./returnTo";
describe("authentication return destination",()=>{
 it("preserves the requested local route, query and hash",()=>{
  expect(safeReturnTo("/prepare?area=companies&id=tcs_nqt#skills")).toBe("/prepare?area=companies&id=tcs_nqt#skills");
  expect(returnState({pathname:"/lessons/a",search:"?mission=abc",hash:"#step"})).toEqual({returnTo:"/lessons/a?mission=abc#step"});
 });
 it.each(["https://evil.example","//evil.example","/\\evil.example","/login","/onboarding","/api/v1/auth","/register?x=1","/%2f%2fevil.example",null,undefined])("rejects unsafe or looping destination %s",(value)=>{
  expect(safeReturnTo(value)).toBe("/dashboard");
 });
});
