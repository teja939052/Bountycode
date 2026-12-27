// @vitest-environment jsdom
import {afterEach,beforeEach,describe,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import AnimatedTraceQuiz from "./AnimatedTraceQuiz";
import {direction} from "./beginnerQuizLabs";
beforeEach(()=>vi.stubGlobal("matchMedia",()=>({matches:true,addEventListener:()=>{},removeEventListener:()=>{},addListener:()=>{},removeListener:()=>{}})));
afterEach(()=>{cleanup();vi.unstubAllGlobals()});
describe("real simulation stage controls",()=>{
 it("accepts a visual choice, jumps to the committed reduced-motion state and reviews backwards",()=>{
  render(<AnimatedTraceQuiz demo={direction}/>);
  expect((screen.getByRole("button",{name:"State 2",exact:true}) as HTMLButtonElement).disabled).toBe(true);
  const watchers=screen.getByLabelText("Variable watchers");
  expect(within(watchers).getByText("2")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Select slot b"}));
  fireEvent.click(screen.getByRole("button",{name:"Run this instruction"}));
  expect(screen.getByText("Your prediction",{exact:true})).toBeTruthy();
  expect(within(watchers).getAllByText("9")).toHaveLength(2);
  const stage=screen.getByRole("region",{name:"Simulation stage"});
  fireEvent.keyDown(stage,{key:"ArrowLeft"});expect(within(watchers).getByText("2")).toBeTruthy();
  fireEvent.keyDown(stage,{key:"ArrowRight"});expect(within(watchers).getAllByText("9")).toHaveLength(2);
  fireEvent.keyDown(stage,{key:"r"});expect((screen.getByRole("button",{name:"State 2",exact:true}) as HTMLButtonElement).disabled).toBe(true);
 });
});
