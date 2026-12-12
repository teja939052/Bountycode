// @vitest-environment jsdom
import { afterEach, describe, expect, it } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { advanceTrace, memory, MemoryTheatre, startTrace } from "./MemoryTheatre";
afterEach(cleanup);
describe("live binary-search theatre",()=>{
 it("finds every present value and terminates for absent values",()=>{
  for(const target of [...memory,0,50,100]){
   let state=startTrace();
   for(let i=0;i<5&&!state.finished;i++) state=advanceTrace(state,target);
   expect(state.finished).toBe(true);
   expect(state.found).toBe(memory.some(n=>n===target));
   expect(state.comparisons).toBeLessThanOrEqual(4);
   if(state.found)expect(memory[Math.floor((state.lo+state.hi)/2)]).toBe(target);
   expect(advanceTrace(state,target)).toBe(state);
  }
 });
 it("does not advance on a wrong decision, then responds to correct input",()=>{
  render(<MemoryTheatre/>);
  fireEvent.click(screen.getByRole("button",{name:"Left half"}));
  expect(screen.getByRole("alert").textContent).toContain("Not quite");
  expect(screen.getByText("0 comparisons")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Right half"}));
  expect(screen.getByText("1 comparisons")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Found it"}));
  expect(screen.getByText("Found it at index 5.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Reset binary search"}));
  expect(screen.getByText("0 comparisons")).toBeTruthy();
 });
});
