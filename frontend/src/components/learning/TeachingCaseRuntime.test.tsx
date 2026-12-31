// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect,vi} from "vitest";
import {act,cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
const {run,enabled}=vi.hoisted(()=>({run:vi.fn(),enabled:vi.fn(()=>true)}));
vi.mock("../../services/browserCompiler",()=>({
  browserCompilerEnabled:enabled,
  isStandaloneProgram:()=>true,
  supportsBrowserLanguage:(language:string)=>["c","cpp","python","java"].includes(language),
  runBrowserCode:run,
}));
import TeachingCaseLab from "./TeachingCaseLab";
const cases=[
  {label:"Case A",code:"print(3)",illustrative_output:"3\n",reasoning:"First trace."},
  {label:"Case B",code:"print(8)",illustrative_output:"8\n",reasoning:"Second trace."}
];
afterEach(()=>{cleanup();vi.clearAllMocks();enabled.mockReturnValue(true)});
const result={success:true,stdout:"ACTUAL",stderr:"",exit_code:0,execution_time:1,source:"browser-practice",verified:false};
describe("isolated teaching runtime integration",()=>{
 it("sends the edited source and stdin to the canonical compiler and labels actual output",async()=>{
   run.mockResolvedValueOnce(result);
   render(<TeachingCaseLab cases={cases} language="python"/>);
   fireEvent.change(screen.getByLabelText("Editable teaching source"),{target:{value:"print(input())"}});
   fireEvent.change(screen.getByLabelText("Teaching standard input"),{target:{value:"hello"}});
   fireEvent.click(screen.getByRole("button",{name:"Run example"}));
   await waitFor(()=>expect(screen.getByText("Actual browser output")).toBeTruthy());
   expect(screen.getByText("ACTUAL")).toBeTruthy();
   expect(run.mock.calls[0].slice(0,3)).toEqual(["python","print(input())","hello"]);
   expect(screen.getByText(/did not supply a supported event trace/)).toBeTruthy();
   expect(screen.queryByText("Correct prediction.")).toBeNull();
   fireEvent.click(screen.getByRole("button",{name:"Reset source"}));
   expect((screen.getByLabelText("Editable teaching source") as HTMLTextAreaElement).value).toBe("print(3)");
   expect(screen.queryByText("ACTUAL")).toBeNull();
 });
 it("aborts a previous case and ignores a stale completion",async()=>{
   let finish:(value:unknown)=>void=()=>{};
   run.mockImplementationOnce(()=>new Promise(resolve=>{finish=resolve}));
   render(<TeachingCaseLab cases={cases} language="java"/>);
   fireEvent.click(screen.getByRole("button",{name:"Run example"}));
   const signal=run.mock.calls[0][3] as AbortSignal;
   fireEvent.click(screen.getByRole("button",{name:"Case B"}));
   expect(signal.aborted).toBe(true);
   await act(async()=>{finish(result)});
   expect(screen.queryByText("ACTUAL")).toBeNull();
   expect((screen.getByLabelText("Editable teaching source") as HTMLTextAreaElement).value).toBe("print(8)");
 });
 it("renders an honest unavailable state without fake execution",()=>{
   enabled.mockReturnValue(false);
   render(<TeachingCaseLab cases={cases} language="cpp"/>);
   expect(screen.getByText(/compiler is not configured/)).toBeTruthy();
   expect(screen.queryByRole("button",{name:"Run example"})).toBeNull();
   expect(run).not.toHaveBeenCalled();
 });
});
