import {render,screen,fireEvent,cleanup} from "@testing-library/react";
import {afterEach,describe,expect,it} from "vitest";
import PracticeVisualSequence from "./PracticeVisualSequence";
import type {PracticeFrame} from "../../services/api/releasedPractice";
afterEach(cleanup);
const frame=(caption:string,value:string):PracticeFrame=>({layout:"array",caption,cells:[{label:"value",value}]});
const neutral=frame("Given input","3"),first=frame("Compare adjacent values","4"),second=frame("Next step","5");
describe("shared question illustration",()=>{
 it("never renders illustrations not unlocked by the server and can revisit earlier steps",()=>{
  const {rerender}=render(<PracticeVisualSequence neutral={neutral} hints={[first,second]} revealedCount={0}/>);
  expect(screen.getByText("Given input")).toBeTruthy();
  expect(screen.queryByText("Compare adjacent values")).toBeNull();
  expect(screen.queryByRole("button",{name:"Hint 2"})).toBeNull();
  rerender(<PracticeVisualSequence neutral={neutral} hints={[first,second]} revealedCount={1}/>);
  expect(screen.getByText("Compare adjacent values")).toBeTruthy();
  expect(screen.queryByText("Next step")).toBeNull();
  fireEvent.click(screen.getByRole("button",{name:"Problem"}));
  expect(screen.getByText("Given input")).toBeTruthy();
  rerender(<PracticeVisualSequence neutral={neutral} hints={[first,second]} revealedCount={2}/>);
  expect(screen.getByText("Next step")).toBeTruthy();
 });
 it("keeps original hint indices when a hint has no authored illustration",()=>{
  render(<PracticeVisualSequence neutral={neutral} hints={[null,second]} revealedCount={2}/>);
  expect(screen.queryByRole("button",{name:"Hint 1"})).toBeNull();
  expect(screen.getByRole("button",{name:"Hint 2"})).toBeTruthy();
 });
});

it("navigates multiple problem and unlocked hint frames without revealing locked hint pages",()=>{
 const page=frame("Second given view","x"),locked=frame("Hidden hint page","secret");
 const {rerender}=render(<PracticeVisualSequence neutral={neutral} neutralSequence={[neutral,page]} hints={[first]} hintSequences={[[first,locked]]} revealedCount={0}/>);
 fireEvent.click(screen.getByRole("button",{name:"Next view"}));
 expect(screen.getByText("Second given view")).toBeTruthy();
 expect(screen.queryByText("Hidden hint page")).toBeNull();
 rerender(<PracticeVisualSequence neutral={neutral} neutralSequence={[neutral,page]} hints={[first]} hintSequences={[[first,locked]]} revealedCount={1}/>);
 expect(screen.getByText("Compare adjacent values")).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Next view"}));
 expect(screen.getByText("Hidden hint page")).toBeTruthy();
});

it("plays only the selected unlocked illustration, stops at its final frame, and pauses on hint change",async()=>{
 const {vi}=await import("vitest");
 const {act}=await import("@testing-library/react");
 vi.useFakeTimers();
 try{
  const {rerender}=render(<PracticeVisualSequence neutral={neutral} neutralSequence={[neutral,first,second]} hints={[first]} hintSequences={[[first,second]]} revealedCount={0}/>);
  fireEvent.click(screen.getByRole("button",{name:"Play"}));
  act(()=>vi.advanceTimersByTime(1000));
  expect(screen.getByText("2 of 3")).toBeTruthy();
  rerender(<PracticeVisualSequence neutral={neutral} neutralSequence={[neutral,first,second]} hints={[first]} hintSequences={[[first,second]]} revealedCount={1}/>);
  expect(screen.getByText("1 of 2")).toBeTruthy();
  act(()=>vi.advanceTimersByTime(2000));
  expect(screen.getByText("1 of 2")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Play"}));
  act(()=>vi.advanceTimersByTime(1000));
  expect(screen.getByText("2 of 2")).toBeTruthy();
  expect(screen.getByRole("button",{name:"Replay"})).toBeTruthy();
 }finally{vi.useRealTimers();}
});
