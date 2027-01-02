import {beforeEach, describe, expect, it, vi} from "vitest";
import {fireEvent,render,screen,waitFor} from "@testing-library/react";
import PrismActivity from "./PrismActivity";
const m=vi.hoisted(()=>({view:vi.fn(),submit:vi.fn()}));
vi.mock("@/services/api",()=>({default:{lessonRuntime:{getSimulationView:m.view,submitInteraction:m.submit}}}));
vi.mock("@/components/learning/VisualReplay",()=>({default:()=> <div>Shared replay</div>}));
vi.mock("@/components/learning/GuideCreature",()=>({default:()=> <span>Cresnel guide</span>}));
beforeEach(()=>vi.resetAllMocks());
describe("PRISM shared runtime",()=>{
 it("sends the current step and revision and accepts server completion",async()=>{
  m.view.mockRejectedValueOnce(new Error("no simulation state")).mockResolvedValueOnce({view:{kind:"quantitative",states:[{label:"Sum",value:"31/24"}],revision:5}});
  m.submit.mockResolvedValueOnce({next_state:"acting",revision:5}).mockResolvedValueOnce({next_state:"completed",revision:6,completed:true});
  const next=vi.fn(),revision=vi.fn();
  const {rerender}=render(<PrismActivity step={{id:"fixture_step_2",title:"Predict",prompt:"Explain"}} sessionId="session" studentId="student" stepIndex={2} revision={4} onRevision={revision} onAdvance={next}/>);
  const commit=screen.getByRole("button",{name:"Commit response and explore"});
  const reasoning=screen.getByLabelText("Your reasoning");
  await waitFor(()=>expect(reasoning).not.toBeDisabled());
  fireEvent.change(reasoning,{target:{value:"Use a common denominator"}});
  expect(commit).not.toBeDisabled();fireEvent.click(commit);
  await screen.findByText("Shared replay");
  expect(m.submit).toHaveBeenCalledWith("session","student","prism_commit",expect.objectContaining({expected_step_index:2,expected_revision:4}));
  expect(revision).toHaveBeenCalledWith(5);
  rerender(<PrismActivity step={{id:"fixture_step_2",title:"Predict",prompt:"Explain"}} sessionId="session" studentId="student" stepIndex={2} revision={5} onRevision={revision} onAdvance={next}/>);
  fireEvent.click(screen.getByRole("button",{name:"Continue"}));
  await waitFor(()=>expect(next).toHaveBeenCalledOnce());
  expect(m.submit).toHaveBeenLastCalledWith("session","student","prism_continue",expect.objectContaining({expected_step_index:2,expected_revision:5}));
 });
 it("keeps nested answer models out of the pre-prediction input panel",async()=>{
  m.view.mockRejectedValueOnce(new Error("no saved view"));
  render(<PrismActivity step={{id:"memo_feel",title:"Feel",prompt:"Review the memo",simulation_parameters:{model_inputs:{passage:"Orders due tomorrow: A ready, C unknown.",constraints:["prioritize due tomorrow"],expected_answer:"A",decision_trace:{summary:"A is ready and C is not"},evidence_annotations:[{claim:"All participants preferred A",status:"Contradicted"}],orientation_model:{turns:3}}}}} sessionId="session" studentId="student" stepIndex={0} revision={0} onRevision={()=>{}} onAdvance={()=>{}}/>);
  expect(await screen.findByText("Orders due tomorrow: A ready, C unknown.")).toBeInTheDocument();
  expect(screen.getByText("prioritize due tomorrow")).toBeInTheDocument();
  expect(screen.queryByText("A is ready and C is not")).not.toBeInTheDocument();
  expect(screen.queryByText("Contradicted")).not.toBeInTheDocument();
  expect(screen.queryByText("A")).not.toBeInTheDocument();
  expect(screen.queryByText("3")).not.toBeInTheDocument();
 });

});
