import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import AlgorithmArena from "./AlgorithmArena";
import type { CompilerVisualTrace } from "../../services/compilerVisualization";

const trace: CompilerVisualTrace = {
  version: "bountyforge-visual-v1",
  runId: "arena-test",
  language: "python",
  codeHash: "abcd1234",
  evidence: "static-analysis",
  complete: true,
  diagnostics: [],
  causalChain: [],
  syntaxNodes: [{ id: "program", kind: "program", label: "PYTHON program", line: 1, parentId: "program" }],
  frames: [{ event:{id:"allocate",kind:"allocation",line:1,label:"Allocate values",evidence:"static-analysis"}, id: "array", line: 1, title: "Array allocated", detail: "Three cells", variables: {}, kind: "state", array: { name: "values", values: [3, 1, 2], activeIndex: 1 } }],
  events: [
    { id: "allocate", kind: "allocation", line: 1, label: "Allocate values", evidence: "static-analysis", payload: { length: 3 } },
    { id: "read", kind: "memory-read", line: 2, label: "Read values[1]", evidence: "static-analysis", payload: { index: 1, value: 1 } },
  ],
};

describe("AlgorithmArena", () => {
  it("renders source-derived structure and bounded playback controls", () => {
    render(<AlgorithmArena source="values = [3, 1, 2]\nvalues.sort()" trace={trace} />);
    expect(screen.getByRole("region", { name: "BountyForge Algorithm Arena" })).toBeInTheDocument();
    expect(screen.getByText("Sorting choreography")).toBeInTheDocument();
    expect(screen.getByText("[1]")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reverse algorithm replay" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next arena event" }));
    expect(screen.getByText("Read values[1]")).toBeInTheDocument();
    expect(screen.getByText("Arena step 2 / 2")).toBeInTheDocument();
  });

  it("does not fabricate a structure when evidence is absent", () => {
    render(<AlgorithmArena source="print('hello')" trace={{ ...trace, frames: [{ ...trace.frames[0], array: undefined }], events: [{ id: "output", kind: "output", line: 1, label: "Write output", evidence: "runtime-trace" }] }} runtimeTrace={{ version: "bountyforge-runtime-v1", evidence: "runtime-trace", complete: true, truncated: false, executionMs: 4, events: [{ id: "output", kind: "output", line: 1, label: "Write output", evidence: "runtime-trace" }] }} />);
    expect(screen.getByText(/will not invent stack, heap or graph state/i)).toBeInTheDocument();
    expect(screen.getByText("runtime-trace")).toBeInTheDocument();
  });
});

it("keeps observed calls as history, not inferred live stack frames",()=>{
 const runtimeTrace={version:"bountyforge-runtime-v1",evidence:"runtime-trace",complete:true,truncated:false,executionMs:4,events:[
   {id:"call-a",kind:"call",label:"Observed f",evidence:"runtime-trace"},
   {id:"call-b",kind:"call",label:"Observed g",evidence:"runtime-trace"},
   {id:"alloc",kind:"allocation",label:"Observed allocation",evidence:"runtime-trace",payload:{length:3}},
 ]} as const;
 render(<AlgorithmArena source="f()" trace={trace} runtimeTrace={{...runtimeTrace,events:[...runtimeTrace.events]}} />);
 fireEvent.click(screen.getByRole("button",{name:"Next arena event"}));
 expect(screen.getByText("Observed call history")).toBeInTheDocument();
 expect(screen.queryByText("Observed call stack")).not.toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Next arena event"}));
 expect(screen.getByText("Observed allocation reports")).toBeInTheDocument();
 expect(screen.getByText(/reported size 3/)).toBeInTheDocument();
 expect(screen.queryByText(/3 bytes/)).not.toBeInTheDocument();
});
