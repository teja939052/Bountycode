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
 it.each(["/a/..//example.invalid", "/..//login/é/./é?q=synthetic#step", "/%5c/%2e%2e///lesson/login?q=synthetic#step", "/a/%2e%2e//example.invalid"])("rejects network-path references created by normalization: %s",(value)=>{
  expect(safeReturnTo(value)).toBe("/dashboard");
 });
 it("preserves safe dot-segment normalization",()=>{
  expect(safeReturnTo("/lessons/a/../b?step=2#practice")).toBe("/lessons/b?step=2#practice");
 });
 it.each([
  "/les\tsons/a", "/les\nsons/a", "/les\rsons/a", "/lessons/\u0000a", "/lessons/\u007fa",
  "lessons/a", "?step=1", "#step", "//bountycode.invalid/lessons/a", "//bountycode.invalid:443/lessons/a",
  "/LOGIN", "/Register?x=1", "/API/v1", "/OnBoarding", "/Forgot-Password", "/RESET-PASSWORD",
 ])("rejects ambiguous raw or case-varied destination %s", (value)=>{
  expect(safeReturnTo(value)).toBe("/dashboard");
 });
 it("preserves fragment-only state and rejects blocked return state",()=>{
  expect(returnState({pathname:"/prepare",search:"",hash:"#skills"})).toEqual({returnTo:"/prepare#skills"});
  expect(returnState({pathname:"/LOGIN",search:"?x=1",hash:"#step"})).toEqual({returnTo:"/dashboard"});
 });
});
