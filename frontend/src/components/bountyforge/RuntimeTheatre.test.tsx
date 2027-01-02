import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import RuntimeTheatre from "./RuntimeTheatre";
import type { CompilerRuntimeTrace } from "../../services/compilerVisualization";

const trace: CompilerRuntimeTrace = {
  version: "bountyforge-runtime-v1",
  evidence: "runtime-trace",
  complete: true,
  truncated: false,
  executionMs: 1.4,
  events: [
    { id: "runtime-0", kind: "allocation", line: 1, label: "Create array", evidence: "runtime-trace", payload: { length: 3 } },
    { id: "runtime-1", kind: "variable-write", line: 1, label: "Write total", evidence: "runtime-trace", payload: { name: "total", value: 7 } },
    { id: "runtime-2", kind: "output", line: 2, label: "Write value", evidence: "runtime-trace", payload: { value: 7 } },
  ],
};

describe("BountyForge Runtime Theatre", () => {
  afterEach(() => {cleanup(); vi.useRealTimers();});
  it("renders semantic memory, variable and output scenes from runtime events", () => {
    render(<RuntimeTheatre trace={trace} />);

    expect(screen.getByText("Actual runtime evidence · Memory Theatre")).toBeInTheDocument();
    expect(screen.getByText("No variable writes have occurred in this scene.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next runtime event" }));
    expect(screen.getByText("total")).toBeInTheDocument();
    expect(screen.getByText("7")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next runtime event" }));
    expect(screen.getByText("7", { selector: "pre" })).toBeInTheDocument();
  });

  it("shows a source-linked failure chain only for observed runtime diagnostics", () => {
    const diagnosticTrace: CompilerRuntimeTrace = {
      ...trace,
      events: [{ id: "runtime-diagnostic", kind: "diagnostic", line: 4, label: "Division or remainder by zero is not defined for this program.", evidence: "runtime-trace", payload: { reason: "division-by-zero" } }],
    };
    render(<RuntimeTheatre trace={diagnosticTrace} />);

    expect(screen.getByRole("region", { name: "Observed runtime failure chain" })).toBeInTheDocument();
    expect(screen.getAllByText("Division or remainder by zero is not defined for this program.")).toHaveLength(2);
    expect(screen.getByText(/Source line 4/)).toBeInTheDocument();
  });

  it("uses adjustable notebook speed and resets semantic state when replaying", () => {
    vi.useFakeTimers();
    render(<RuntimeTheatre trace={trace} />);
    expect(screen.getByRole("combobox", {name:"Playback speed"})).toHaveValue("1.5");
    fireEvent.click(screen.getByRole("button", {name:"Play runtime evidence"}));
    act(() => vi.advanceTimersByTime(800));
    expect(screen.getByText("Step 2 / 3")).toBeInTheDocument();
    fireEvent.change(screen.getByRole("combobox", {name:"Playback speed"}), {target:{value:"2"}});
    act(() => vi.advanceTimersByTime(599));
    expect(screen.getByText("Step 2 / 3")).toBeInTheDocument();
    act(() => vi.advanceTimersByTime(1));
    expect(screen.getByRole("button", {name:"Replay runtime evidence"})).toBeEnabled();
    fireEvent.click(screen.getByRole("button", {name:"Replay runtime evidence"}));
    expect(screen.getByText("Step 1 / 3")).toBeInTheDocument();
    expect(screen.getByText("No variable writes have occurred in this scene.")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Pause runtime evidence"}));
    act(() => vi.advanceTimersByTime(5000));
    expect(screen.getByText("Step 1 / 3")).toBeInTheDocument();
  });

  it("steps with the keyboard without capturing child input navigation", () => {
    render(<RuntimeTheatre trace={trace} />);
    const region = screen.getByRole("region", {name:"BountyForge runtime theatre"});
    fireEvent.keyDown(region, {key:"End"});
    expect(screen.getByText("7", {selector:"pre"})).toBeInTheDocument();
    fireEvent.keyDown(region, {key:"ArrowLeft"});
    expect(screen.getByText("Waiting for output…")).toBeInTheDocument();
    fireEvent.keyDown(screen.getByRole("combobox", {name:"Playback speed"}), {key:"Home"});
    expect(screen.getByText("Step 2 / 3")).toBeInTheDocument();
    fireEvent.keyDown(region, {key:"Home"});
    expect(screen.queryByText("total", {selector:"span"})).not.toBeInTheDocument();
    expect(screen.getByRole("button", {name:"Previous runtime event"})).toBeDisabled();
  });

  it("cancels old playback on replacement but preserves a semantically identical rerender", () => {
    vi.useFakeTimers();
    const view = render(<RuntimeTheatre trace={trace} />);
    fireEvent.click(screen.getByRole("button", {name:"Next runtime event"}));
    view.rerender(<RuntimeTheatre trace={structuredClone(trace)} />);
    expect(screen.getByText("Step 2 / 3")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Play runtime evidence"}));
    view.rerender(<RuntimeTheatre trace={{...trace,events:trace.events.map(event=>({...event,id:event.id+"-new",label:"New run"}))}} />);
    act(() => vi.advanceTimersByTime(5000));
    expect(screen.getByText("Step 1 / 3")).toBeInTheDocument();
    expect(screen.getByRole("button", {name:"Play runtime evidence"})).toBeInTheDocument();
  });

  it("reports calls as history without inventing returns or live stack frames", () => {
    render(<RuntimeTheatre trace={{...trace,events:[
      {id:"call-1",kind:"call",label:"Observed f",evidence:"runtime-trace"},
      {id:"call-2",kind:"call",label:"Observed g",evidence:"runtime-trace"},
    ]}} />);
    fireEvent.click(screen.getByRole("button", {name:"Next runtime event"}));
    expect(screen.getByText("Observed call history")).toBeInTheDocument();
    expect(screen.getByText("1. f")).toBeInTheDocument();
    expect(screen.getByText("2. g")).toBeInTheDocument();
    expect(screen.queryByText(/call stack|call frames/i)).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", {name:"Reset runtime replay"}));
    expect(screen.queryByText("2. g")).not.toBeInTheDocument();
  });
});

it("ties source replay to the current observed coordinate and preserves captured output events", () => {
  const outputTrace: CompilerRuntimeTrace = {...trace, events:Array.from({length:9},(_,index)=>({
    id:"output-"+index,kind:"output",label:"Observed output",line:index+1,
    evidence:"runtime-trace",payload:{value:String(index)},
  }))};
  const source=Array.from({length:9},(_,index)=>"print("+index+")").join("\n");
  render(<RuntimeTheatre trace={outputTrace} source={source}/>);
  const region=screen.getByRole("region",{name:"BountyForge runtime theatre"});
  expect(screen.getByLabelText("Recorded source line")).toHaveTextContent("1: print(0)");
  fireEvent.keyDown(region,{key:"End"});
  expect(screen.getByLabelText("Recorded source line")).toHaveTextContent("9: print(8)");
  expect(screen.getByText("012345678",{selector:"pre"})).toBeInTheDocument();
});

it("retains same-named Python locals in separate recorded activations without claiming live stack or writes",()=>{
 const recorded:CompilerRuntimeTrace={...trace,events:[
  {id:"outer",kind:"operation",line:2,label:"Observed local value: x",evidence:"runtime-trace",payload:{phase:"local-observation",frame:"activation-1",function:"f",name:"x",value:"2"}},
  {id:"inner",kind:"operation",line:2,label:"Observed local value: x",evidence:"runtime-trace",payload:{phase:"local-observation",frame:"activation-2",function:"f",name:"x",value:"1"}},
  {id:"removed",kind:"operation",line:3,label:"Local no longer present: x",evidence:"runtime-trace",payload:{phase:"local-removed",frame:"activation-2",function:"f",name:"x"}},
 ]};
 const view=render(<RuntimeTheatre trace={recorded}/>);
 fireEvent.keyDown(screen.getByRole("region",{name:"BountyForge runtime theatre"}),{key:"End"});
 expect(screen.getByRole("region",{name:"Observed locals by activation"})).toBeInTheDocument();
 expect(screen.getByText("f · activation-1")).toBeInTheDocument();
 expect(screen.getByText("f · activation-2")).toBeInTheDocument();
 expect(screen.getByText("no longer present at callback")).toBeInTheDocument();
 expect(screen.getByText(/history, not a live stack/)).toBeInTheDocument();
 view.unmount();
});

it("inspects parsed AST spans separately from observed runtime events",()=>{
 const source='x="🙂"';
 const parsedSyntax:NonNullable<CompilerRuntimeTrace["parsedSyntax"]>={version:"bountyforge-parsed-ast-v1",evidence:"parsed-ast",language:"python",parser:"CPython ast",sourceHash:"test-only",sourceLength:source.length,truncated:false,nodes:[
  {id:0,parent:null,kind:"Module",field:"root"},
  {id:1,parent:0,kind:"Constant",field:"body[0]",span:{startLine:1,startColumn:3,endLine:1,endColumn:7}}
 ]};
 render(<RuntimeTheatre trace={{...trace,parsedSyntax}} source={source}/>);
 expect(screen.getByRole("region",{name:"Parsed Python abstract syntax tree"})).toBeInTheDocument();
 expect(screen.getByText(/Structure, not execution/)).toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:/Constant body/}));
 expect(screen.getByLabelText("Selected parser source span")).toHaveTextContent('"🙂"');
 expect(screen.getByText("Step 1 / 3")).toBeInTheDocument();
});

it("shows the actual observed line path and counts only within each activation as replay seeks",()=>{
 const line=(id:string,frame:string,line:number):CompilerRuntimeTrace["events"][number]=>({
  id,kind:"operation",line,label:"Reached line "+line,evidence:"runtime-trace",payload:{phase:"line-before",frame,function:"f"}
 });
 const recorded:CompilerRuntimeTrace={...trace,events:[
  line("outer-1","activation-1",1),line("inner-1","activation-2",1),line("inner-2","activation-2",2),
  line("outer-2","activation-1",2),line("outer-3","activation-1",1),line("outer-4","activation-1",2)
 ]};
 render(<RuntimeTheatre trace={recorded} source={"x=1\nprint(x)"}/>);
 expect(screen.getByRole("region",{name:"Observed source control flow"})).toBeInTheDocument();
 expect(screen.getByText("1 line visits")).toBeInTheDocument();
 fireEvent.keyDown(screen.getByRole("region",{name:"BountyForge runtime theatre"}),{key:"End"});
 expect(screen.getByText("6 line visits")).toBeInTheDocument();
 expect(screen.getByRole("button",{name:"Jump to latest observed transition from line 1 to 2, activation-1"})).toBeInTheDocument();
 expect(screen.getByRole("button",{name:"Jump to latest observed transition from line 1 to 2, activation-2"})).toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Jump to latest observed transition from line 1 to 2, activation-2"}));
 expect(screen.getByText("3 line visits")).toBeInTheDocument();
 expect(screen.getByLabelText("Recorded source line")).toHaveTextContent("2: print(x)");
 expect(screen.queryByRole("button",{name:"Jump to latest observed transition from line 1 to 2, activation-1"})).not.toBeInTheDocument();
 expect(screen.getByText("observation events")).toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Reset runtime replay"}));
 expect(screen.getByText("1 line visits")).toBeInTheDocument();
});
