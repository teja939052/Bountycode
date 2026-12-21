// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
vi.mock("../../services/browserCompiler",()=>({
 browserCompilerEnabled:()=>true,
 runBrowserCode:vi.fn(async()=>({success:true,stdout:"42\n",stderr:""}))
}));
vi.mock("./CodeTracer",()=>({default:()=>null}));
vi.mock("./DiagnosticHints",()=>({default:()=>null}));
import NotebookProgram from "./NotebookProgram";
import {runBrowserCode} from "../../services/browserCompiler";
afterEach(()=>{cleanup();vi.clearAllMocks()});
describe("authored baseline compiler comparison",()=>{
 it("compares actual runner output only with an unchanged authored case",async()=>{
  render(<NotebookProgram source="print(42)" language="python" illustrativeOutput="42"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run in browser"}));
  expect(await screen.findByText(/Browser output matches the authored example/)).toBeTruthy();
  expect(runBrowserCode).toHaveBeenCalledWith("python","print(42)","",expect.any(AbortSignal));
  fireEvent.change(screen.getByLabelText("Transfer source"),{target:{value:"print(43)"}});
  fireEvent.click(screen.getByRole("button",{name:"Run in browser"}));
  expect(await screen.findByText("Browser output")).toBeTruthy();
  expect(screen.queryByText(/Browser output matches the authored example/)).toBeNull();
 });
 it("reports a differing output without asserting mastery",async()=>{
  render(<NotebookProgram source="print(42)" language="python" illustrativeOutput="43"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run in browser"}));
  expect(await screen.findByText(/Browser output differs from the authored example/)).toBeTruthy();
 });
});
