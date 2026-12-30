import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter, Routes, Route } from "react-router-dom";
import MathSlider, { applyChange } from "@/components/widgets/MathSlider";
import ConstraintArranger, { constraintStatus } from "@/components/widgets/ConstraintArranger";
import ExecutionStepper, { supportsProgrammingTrace } from "@/components/widgets/ExecutionStepper";
import LessonLab, { validCursor } from "./LessonLab";
const m = vi.hoisted(() => ({ request: vi.fn(), start: vi.fn(), interaction: vi.fn(), view: vi.fn() }));
vi.mock("@/services/api/request", () => ({ requestWithRetry: m.request }));
vi.mock("@/services/api", () => ({ default: { lessonRuntime: { startSession: m.start, submitInteraction: m.interaction, getSimulationView: m.view } } }));
const lesson = {id:"fixture", title:"Synthetic teaching fixture", version:"1", steps:[{title:"Read",step_type:"explain",content:"Read this example."},{title:"Predict",step_type:"predict_output",options:[{text:"A"},{text:"B"}]}]};
const session = {session_id:"test",student_id:"student",lesson_id:"fixture",version:"1"};
function lab() { return render(<MemoryRouter initialEntries={["/lab/fixture"]}><Routes><Route path="/lab/:slug" element={<LessonLab/>}/></Routes></MemoryRouter>); }
beforeEach(() => {vi.resetAllMocks();m.request.mockResolvedValue(lesson); m.start.mockResolvedValue(session);});
describe("Cresnel candidate – component tests, not product E2E", () => {
  it("uses the new base, then undo and reset; has no grading or submission side effects", () => {
    render(<MathSlider parameters={{base_value:100,percentage:20}}/>);
    fireEvent.click(screen.getByRole("button",{name:"Increase 20%"}));
    fireEvent.click(screen.getByRole("button",{name:"Decrease 20%"}));
    expect(screen.getByText("Net change: -4%")).toBeVisible();
    expect(screen.getByText(/120 × 0.8 = 96/)).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Undo change"}));
    expect(screen.getByText("Net change: +20%")).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Reset model"}));
    expect(screen.getByText("Net change: 0%")).toBeVisible();
    expect(m.interaction).not.toHaveBeenCalled();
    expect(applyChange(100,1.2)).toBe(120);
    expect(applyChange(100,Infinity)).toBeNull();
  });
  it("allows deliberate keyboard-accessible arrangement, clearing validity on undo", () => {
    render(<ConstraintArranger/>);
    fireEvent.click(screen.getByRole("button",{name:"B"}));fireEvent.click(screen.getByRole("button",{name:"Place B in position 0"}));
    fireEvent.click(screen.getByRole("button",{name:"A"}));fireEvent.click(screen.getByRole("button",{name:"Place A in position 1"}));
    expect(screen.getByText("violated")).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Undo"}));
    expect(screen.getByText("pending")).toBeVisible();
    expect(constraintStatus({type:"unknown",entity1:"A",entity2:"B"},{A:0,B:1})).toBe("unsupported");
    expect(m.interaction).not.toHaveBeenCalled();
  });
  it("blocks unsupported loop simulation rather than making up output", () => {
    const program = [{op:"while",condition:{kind:"literal",value:1}}];
    expect(supportsProgrammingTrace(program)).toBe(false);
    render(<ExecutionStepper program={program} onAction={vi.fn()}/>);
    expect(screen.getByRole("button",{name:"Step forward"})).toBeDisabled();
    expect(screen.getByText(/current simulation engine cannot verify/)).toBeVisible();
  });
  it("uses server snapshot and sends one canonical step action", () => {
    const onAction = vi.fn();
    render(<ExecutionStepper program={[{op:"assign",variable:"x",expression:{kind:"literal",value:5}}]} view={{current_line:0,variables:{x:5},output:["5"]}} onAction={onAction}/>);
    fireEvent.click(screen.getByRole("button",{name:"Step forward"}));
    expect(onAction).toHaveBeenCalledExactlyOnceWith("step_forward",{});
    expect(screen.getByText("Next instruction")).toBeVisible();
  });
  it("does not invent saved cursor or submit from reference mode", async () => {
    expect(validCursor(session as Parameters<typeof validCursor>[0],2)).toBeNull();
    lab();
    expect(await screen.findByText("Reference mode — progress is not being recorded")).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Next section"}));
    expect(screen.getByRole("button",{name:"Submit response"})).toBeDisabled();
    expect(m.interaction).not.toHaveBeenCalled();
  });
  it("uses a supplied authoritative cursor (forward compatibility) and no mastery on completion", async () => {
    m.start.mockResolvedValue({...session,current_step_index:1,revision:0,state:'acting',completed:false});
    m.interaction.mockResolvedValue({correct:true,score:1,max_score:1,feedback:"Accepted",next_state:"completed",current_step_index:2,revision:1,completed:true});
    lab();
    expect(await screen.findByRole("heading",{name:"Predict"})).toBeVisible();
    fireEvent.click(screen.getByLabelText("A"));
    fireEvent.click(screen.getByRole("button",{name:"Submit response"}));
    expect(await screen.findByText("Guided learning finished")).toBeVisible();
    expect(screen.queryByText(/You've mastered/)).toBeNull();
    expect(m.interaction).toHaveBeenCalledTimes(1);
  });
  it("uses the persisted mathematical snapshot and versioned action receipt", async () => {
    const model={id:"fixture",title:"Server model",version:"1",steps:[{title:"Model",step_type:"interactive",widget_id:"math_slider",simulation_engine_id:"mathematical_v1",simulation_parameters:{base_value:100,percentage:20}}]};
    m.request.mockResolvedValue(model);
    m.start.mockResolvedValue({...session,current_step_index:0,revision:1,state:"acting",completed:false});
    m.view.mockResolvedValueOnce({view:{current_step_index:0,revision:1,current_value:120,history:[{before:100,after:120,factor:1.2,label:"+20%"}]}})
      .mockResolvedValueOnce({view:{current_step_index:0,revision:2,current_value:96,history:[{before:100,after:120,factor:1.2,label:"+20%"},{before:120,after:96,factor:0.8,label:"-20%"}]}});
    m.interaction.mockResolvedValue({correct:null,score:0,max_score:0,feedback:"State updated",next_state:"acting",current_step_index:0,revision:2,completed:false});
    lab();
    expect(await screen.findByText("Net change: +20%")).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Decrease 20%"}));
    expect(await screen.findByText("Net change: -4%")).toBeVisible();
    expect(m.interaction).toHaveBeenCalledWith("test","student","apply_percentage",expect.objectContaining({percentage:-20,expected_step_index:0,expected_revision:1,submission_id:expect.any(String)}));
  });
  it("blocks a stale server mutation and requires a reload", async () => {
    m.start.mockResolvedValue({...session,current_step_index:1,revision:3,state:"acting",completed:false});
    m.interaction.mockRejectedValue(new Error("Session changed; reload required"));
    lab();
    expect(await screen.findByRole("heading",{name:"Predict"})).toBeVisible();
    fireEvent.click(screen.getByLabelText("A"));
    fireEvent.click(screen.getByRole("button",{name:"Submit response"}));
    expect(await screen.findByText("Reference mode — progress is not being recorded")).toBeVisible();
    expect(screen.getByRole("button",{name:"Submit response"})).toBeDisabled();
  });
  it("ignores a stale result after navigation", async () => {
    let resolve!: (value: unknown) => void;
    m.request.mockImplementationOnce(() => new Promise(r => {resolve=r;}));
    const result = lab();
    await waitFor(() => expect(m.request).toHaveBeenCalledTimes(1));
    result.unmount();
    resolve(lesson);
    await Promise.resolve();
    expect(m.start).not.toHaveBeenCalled();
  });
});
