// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect,vi} from "vitest";
import {act,cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
import TeachingCaseLab,{normalizeTeachingOutput,inputCharacters} from "./TeachingCaseLab";
const runtime=vi.hoisted(()=>({run:vi.fn()}));
vi.mock("../../services/browserCompiler",()=>({browserCompilerEnabled:()=>true,isStandaloneProgram:()=>true,supportsBrowserLanguage:()=>true,runBrowserCode:runtime.run}));
afterEach(()=>{cleanup();runtime.run.mockReset()});
const cases=[
 {label:"Case A",code:"int n=3;",illustrative_output:"3\n",reasoning:"First trace."},
 {label:"Case B",code:"int n=8;",illustrative_output:"8\n",reasoning:"Second trace."}
];
describe("authored dynamic teaching cases",()=>{
 it("normalizes line endings and surrounding whitespace",()=>{
  expect(normalizeTeachingOutput(" 3 \r\n 4\n")).toBe("3\n4");
  expect(normalizeTeachingOutput("3,4")).not.toBe(normalizeTeachingOutput("4,3"));
 });
 it("selects a changed case, hides prior result and compares new prediction",()=>{
  render(<TeachingCaseLab cases={cases}/>);
  expect(screen.queryByText("First trace.")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Correct prediction.")).toBeTruthy();
  expect(screen.getByText("First trace.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Case B"}));
  expect(screen.queryByText("First trace.")).toBeNull();
  expect(screen.getByText("int n=8;")).toBeTruthy();
  expect((screen.getByLabelText("Your predicted output") as HTMLTextAreaElement).value).toBe("");
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Not quite. Compare your prediction with the authored output.")).toBeTruthy();
  expect(screen.getByText("Second trace.")).toBeTruthy();
 });
});

describe("isolated teaching compiler",()=>{
 const result={success:true,stdout:"3\n",stderr:"",exit_code:0,execution_time:1,source:"browser-practice",verified:false};
 it.each(["c","cpp","python","java"])("executes %s through the existing runtime without awarding mastery",async language=>{
  runtime.run.mockResolvedValue(result);
  render(<TeachingCaseLab cases={cases} language={language}/>);
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  expect(await screen.findByText("Observed output matches the authored example.")).toBeTruthy();
  expect(runtime.run).toHaveBeenCalledWith(language,cases[0].code,"",expect.any(AbortSignal));
  expect(screen.getByText("0 / 2 variants predicted correctly in this session")).toBeTruthy();
 });
 it("cancels and ignores an old result after changing the example",async()=>{
  let resolve!:(value:typeof result)=>void;
  runtime.run.mockImplementation(()=>new Promise(r=>{resolve=r}));
  render(<TeachingCaseLab cases={cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  await waitFor(()=>expect(runtime.run).toHaveBeenCalled());
  const signal=runtime.run.mock.calls[0][3] as AbortSignal;
  fireEvent.click(screen.getByRole("button",{name:"Case B"}));
  expect(signal.aborted).toBe(true);
  await act(async()=>resolve(result));
  expect(screen.queryByText("Observed compiler result")).toBeNull();
 });
 it("keeps truncated and failing observations distinct from a prediction pass",async()=>{
  runtime.run.mockResolvedValue({...result,output_truncated:true});
  render(<TeachingCaseLab cases={cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  expect(await screen.findByText("Output truncated; comparison unavailable.")).toBeTruthy();
 });
});

describe("prediction exposure integrity",()=>{
 it("does not count an answer learned from a revealed example",()=>{
  render(<TeachingCaseLab cases={cases}/>);
  fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("0 / 2 variants predicted correctly in this session")).toBeTruthy();
  expect(screen.getByText("Matches the authored output. This example was already revealed; comparison is practice only.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Case B"}));
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"8"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("1 / 2 variants predicted correctly in this session")).toBeTruthy();
 });
 it("does not turn a corrected comparison into an original correct prediction",()=>{
  render(<TeachingCaseLab cases={cases}/>);
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"9"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("0 / 2 variants predicted correctly in this session")).toBeTruthy();
 });
 it("marks observed compiler output as exposed before accepting comparisons",async()=>{
  runtime.run.mockResolvedValue({success:true,stdout:"3\n",stderr:"",exit_code:0,execution_time:1,source:"browser-practice",verified:false});
  render(<TeachingCaseLab cases={cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  expect(await screen.findByText("Observed compiler result")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("0 / 2 variants predicted correctly in this session")).toBeTruthy();
 });
 it("cancels an active run when the authored cases are replaced",async()=>{
  let resolve!:(value:unknown)=>void;
  runtime.run.mockImplementation(()=>new Promise(r=>{resolve=r}));
  const {rerender}=render(<TeachingCaseLab cases={cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  await waitFor(()=>expect(runtime.run).toHaveBeenCalled());
  const signal=runtime.run.mock.calls[0][3] as AbortSignal;
  rerender(<TeachingCaseLab cases={[{...cases[0],code:"int n=5;",illustrative_output:"5"},cases[1]]} language="java"/>);
  expect(signal.aborted).toBe(true);
  await act(async()=>resolve({success:true,stdout:"3",stderr:""}));
  expect(screen.queryByText("Observed compiler result")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"5"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("1 / 2 variants predicted correctly in this session")).toBeTruthy();
 });
});

describe("source-synchronized boundary traces",()=>{
 it("reveals the scanner state only after prediction and highlights the matching source line",async()=>{
  const {boundaryCasesForLesson}=await import("./foundation-labs/boundaryCases");
  const boundary=boundaryCasesForLesson("java-l02-07")!;
  const {container}=render(<TeachingCaseLab cases={boundary.cases} language="java" title={boundary.title}/>);
  expect(screen.queryByRole("region",{name:"Authored state trace"})).toBeNull();
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3:[]"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Correct prediction.")).toBeTruthy();
  expect(container.querySelector('[aria-current="step"]')?.textContent).toContain("new Scanner");
  fireEvent.click(screen.getByRole("button",{name:"Next state"}));
  expect(container.querySelector('[aria-current="step"]')?.textContent).toContain("nextInt");
  fireEvent.click(screen.getByRole("button",{name:"Next state"}));
  expect(container.querySelector('[aria-current="step"]')?.textContent).toContain("String label");
  fireEvent.click(screen.getByRole("button",{name:"Repair: consume separator"}));
  expect(screen.queryByRole("region",{name:"Authored state trace"})).toBeNull();
  runtime.run.mockResolvedValue({success:true,stdout:"3:[Ada Rao]\n",stderr:""});
  fireEvent.click(screen.getByRole("button",{name:"Run actual example"}));
  expect(await screen.findByText("Observed output matches the authored example.")).toBeTruthy();
  expect(runtime.run).toHaveBeenCalledWith("java",boundary.cases[1].code,"3\nAda Rao\n",expect.any(AbortSignal));
 });
 it("preserves meaningful spaces in the repaired Scanner output",async()=>{
  const {boundaryCasesForLesson}=await import("./foundation-labs/boundaryCases");
  render(<TeachingCaseLab cases={boundaryCasesForLesson("java-l02-07")!.cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"CRLF and spaces"}));
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"12:[Ada Rao]"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Not quite. Compare your prediction with the authored output.")).toBeTruthy();
 });
});

it("shows exactly the missing boundary cells and clears the trace on repair",async()=>{
 const {boundaryCasesForLesson}=await import("./foundation-labs/boundaryCases");
 render(<TeachingCaseLab cases={boundaryCasesForLesson("kinetic.beginner.loops.19.v1")!.cases} language="java"/>);
 fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
 const next=screen.getByRole("button",{name:"Next state"}) as HTMLButtonElement;
 for(let i=0;i<40&&!next.disabled;i++)fireEvent.click(next);
 expect(next.disabled).toBe(true);
 expect(screen.getByRole("cell",{name:"Pair (0,3): Missing"})).toBeTruthy();
 expect(screen.getByRole("cell",{name:"Pair (1,3): Missing"})).toBeTruthy();
 expect(screen.getByRole("cell",{name:"Pair (2,3): Missing"})).toBeTruthy();
 expect(screen.getByRole("cell",{name:"Pair (0,2): Visited"})).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Repair · n=4"}));
 expect(screen.queryByRole("region",{name:"Authored state trace"})).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
 expect(screen.getByRole("cell",{name:"Pair (0,3): Pending"})).toBeTruthy();
});

it("shares the 1.5× clock and cancels a running trace when a case changes",async()=>{
 const {boundaryCasesForLesson}=await import("./foundation-labs/boundaryCases");
 vi.useFakeTimers();
 try{
  render(<TeachingCaseLab cases={boundaryCasesForLesson("java-l02-07")!.cases} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
  expect((screen.getByLabelText("Trace speed") as HTMLSelectElement).value).toBe("1.5");
  fireEvent.click(screen.getByRole("button",{name:"Play trace"}));
  act(()=>vi.advanceTimersByTime(799));
  expect(screen.getByText("Step 1 of 4")).toBeTruthy();
  act(()=>vi.advanceTimersByTime(1));
  expect(screen.getByText("Step 2 of 4")).toBeTruthy();
  fireEvent.change(screen.getByRole("slider",{name:"Jump to teaching state"}),{target:{value:"0"}});
  act(()=>vi.advanceTimersByTime(2000));
  expect(screen.getByText("Step 1 of 4")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Play trace"}));
  fireEvent.click(screen.getByRole("button",{name:"Repair: consume separator"}));
  act(()=>vi.advanceTimersByTime(2000));
  fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
  expect(screen.getByText("Step 1 of 5")).toBeTruthy();
  expect(screen.getByRole("button",{name:"Play trace"})).toBeTruthy();
 }finally{vi.useRealTimers();}
});


describe("Unicode input cursor",()=>{
 it("maps UTF-16 cursor offsets to complete displayed characters",()=>{
  expect(inputCharacters("A😀B",1)).toEqual([
   {character:"A",index:0,offset:0,consumed:true,current:false},
   {character:"😀",index:1,offset:1,consumed:false,current:true},
   {character:"B",index:2,offset:3,consumed:false,current:false},
  ]);
  expect(inputCharacters("A😀B",3)[2]).toMatchObject({offset:3,consumed:false,current:true});
 });
 it("marks the character after a supplementary character at the correct offset",async()=>{
  const {scannerCase}=await import("./foundation-labs/boundaryCases");
  const value=scannerCase("Unicode input",3,"😀 Ada",true);
  render(<TeachingCaseLab cases={[value]} language="java"/>);
  fireEvent.click(screen.getByRole("button",{name:"Reveal teaching result"}));
  fireEvent.click(screen.getByRole("button",{name:"Next state"}));
  fireEvent.click(screen.getByRole("button",{name:"Next state"}));
  expect(screen.getByLabelText('Character 2 at UTF-16 offset 2: "😀" (unread)')).toBeTruthy();
  expect(screen.getByLabelText('Character 3 at UTF-16 offset 4: " " (unread)')).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Next state"}));
  expect(screen.getByLabelText('Character 3 at UTF-16 offset 4: " " (consumed)')).toBeTruthy();
  expect(screen.getByText("EOF")).toBeTruthy();
 });
});

it("compares an edited program against the authored output only for the same input",async()=>{
 runtime.run.mockResolvedValue({success:true,stdout:"9\n",stderr:"",exit_code:0});
 render(<TeachingCaseLab cases={cases} language="java"/>);
 fireEvent.change(screen.getByLabelText("Editable teaching source"),{target:{value:"print(9)"}});
 fireEvent.click(screen.getByRole("button",{name:"Run example"}));
 expect(await screen.findByRole("region",{name:"First output difference"})).toHaveTextContent('"3"');
 expect(screen.getByRole("region",{name:"First output difference"})).toHaveTextContent('"9"');
 fireEvent.change(screen.getByLabelText("Teaching standard input"),{target:{value:"different input"}});
 expect(screen.queryByRole("region",{name:"First output difference"})).not.toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Run example"}));
 expect(await screen.findByText(/no reference comparison is available for this run/)).toBeInTheDocument();
 expect(screen.queryByRole("region",{name:"First output difference"})).not.toBeInTheDocument();
});
