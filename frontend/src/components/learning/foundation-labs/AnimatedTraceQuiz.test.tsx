// @vitest-environment jsdom
import {describe,it,expect,vi,afterEach} from "vitest";
import {render,screen,fireEvent,cleanup} from "@testing-library/react";
import AnimatedTraceQuiz from "./AnimatedTraceQuiz";
import {reassign,breakLab} from "./beginnerQuizLabs";
vi.mock("../../visual-primitives/AnimationStage",()=>({default:()=>null}));
afterEach(cleanup);
describe("interactive prediction sequencing",()=>{
 it("requires a prediction, reveals an actual state, and resets after changing inputs",()=>{
  render(<AnimatedTraceQuiz demo={reassign}/>);
  const run=screen.getByRole("button",{name:"Run this instruction"});
  expect((run as HTMLButtonElement).disabled).toBe(true);
  expect(screen.queryByText("First read 4, add 2, then write 6 into x.")).toBeNull();
  fireEvent.click(screen.getByRole("radio",{name:"4"}));
  fireEvent.click(run);
  expect(screen.getByText("Compare with the actual result")).toBeTruthy();
  expect(screen.getByText("First read 4, add 2, then write 6 into x.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Next prediction"}));
  expect(screen.getByText("Which value is stored after multiplying?")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Reset"}));
  expect(screen.getByText("Which number replaces the old x?")).toBeTruthy();
 });
 it("provides the concrete target and hides the next outcome before revealing",()=>{
  render(<AnimatedTraceQuiz demo={breakLab}/>);
  expect(screen.getByText("Stop before printing a value equal to 7.")).toBeTruthy();
  expect(screen.queryByText("Visit next item")).toBeNull();
  expect(screen.queryByText("The condition is false; print this item and keep going.")).toBeNull();
 });
});
