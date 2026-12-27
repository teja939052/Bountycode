// @vitest-environment jsdom
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,describe,expect,it,vi} from "vitest";
import ExecutionStepperLab from "./ExecutionStepperLab";
afterEach(cleanup);
const parameters={program:[{op:"assign",variable:"x",expression:{kind:"literal",value:7}}]};
describe("authoritative execution stepper",()=>{
 it("does not invent a trace or run unsupported actions without server state",()=>{
  const action=vi.fn();render(<ExecutionStepperLab parameters={parameters} onAction={action}/>);
  expect(screen.getByText(/Verified trace state is unavailable/)).toBeTruthy();
  expect(screen.getByRole("button",{name:"Next line"})).toBeDisabled();
  expect(screen.queryByText(/sum =/)).toBeNull();expect(action).not.toHaveBeenCalled();
 });
 it("renders server state and only emits supported actions",()=>{
  const action=vi.fn(),complete=vi.fn();
  const {rerender}=render(<ExecutionStepperLab parameters={parameters} onAction={action} onComplete={complete} simulationView={{status:"running",pc:0,step:0,variables:{},output:[],allowed_actions:["step_forward","reset"]}}/>);
  fireEvent.click(screen.getByRole("button",{name:"Next line"}));
  expect(action).toHaveBeenCalledWith("step_forward",{});expect(complete).not.toHaveBeenCalled();
  rerender(<ExecutionStepperLab parameters={parameters} onAction={action} onComplete={complete} simulationView={{status:"halted",step:1,pc:1,variables:{x:7},output:[7],allowed_actions:["reset","step_backward"],event:{changed:["x"]}}}/>);
  expect(screen.getByText("x")).toBeTruthy();fireEvent.click(screen.getByRole("button",{name:"Finish trace"}));expect(complete).toHaveBeenCalledWith(true);
 });
});
