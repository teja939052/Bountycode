import {render,screen,fireEvent} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {describe,it,expect,vi} from "vitest";
import LaunchLanding from "./LaunchLanding";
vi.mock("../components/landing/GoogleOneTap",()=>({default:()=>null}));
describe("Fieldbook public landing",()=>{
 const open=()=>render(<MemoryRouter><LaunchLanding/></MemoryRouter>);
 it("shows the working experiment first, with account navigation and no expensive renderer",()=>{
  const {container}=open();
  expect(screen.getByRole("heading",{level:1}).textContent).toContain("Learn to think.");
  expect(screen.getByRole("link",{name:"Start learning"}).getAttribute("href")).toBe("/register");
  expect(container.querySelector("canvas")).toBeNull();
  expect(container.querySelector("video")).toBeNull();
  const compare=screen.getByRole("button",{name:"Compare middle"});
  for(let i=0;i<4&&!compare.hasAttribute("disabled");i++)fireEvent.click(compare);
  expect(screen.getByText("Found at index 9.")).toBeTruthy();
 });
 it("prints the exact loop trace and keeps its content available without scroll animation",()=>{
  open();
  const trace=screen.getByRole("figure",{name:"Execution trace of a loop adding zero through three"});
  expect(trace.textContent).toContain("0 + 1 + 2 + 3");
  for(const result of ["0 plus 0 equals 0","0 plus 1 equals 1","1 plus 2 equals 3","3 plus 3 equals 6"])expect(screen.getByLabelText(result)).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Compare middle"}));
  expect(screen.getByLabelText("Comparison history").textContent).toContain("28");
  expect(screen.getByLabelText("Remaining search space: 6 of 12 values")).toBeTruthy();
 });
 it("offers a real scroll-story trace with manual controls as the static fallback",()=>{
  open();expect(screen.getByRole("heading",{name:/Same numbers.*Less uncertainty/})).toBeTruthy();
  const next=screen.getByRole("button",{name:"Next story step"});
  fireEvent.click(next);expect(screen.getByRole("button",{name:"Show story step 2"}).getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(screen.getByRole("button",{name:"Show story step 5"}));
  expect(screen.getByRole("button",{name:"Show story step 5"}).getAttribute("aria-pressed")).toBe("true");
 });
 it("changes programming languages, evaluates a prediction and retains company selection",()=>{
  open();fireEvent.click(screen.getByRole("button",{name:"Java"}));
  expect(screen.getByLabelText("Java sample code")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"6"}));
  expect(screen.getByText("Exactly. 0 + 1 + 2 + 3 = 6.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:/Infosys/}));expect(screen.getByRole("heading",{name:"Infosys"})).toBeTruthy();
 });
});