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
 it("changes programming languages, evaluates a prediction and retains company selection",()=>{
  open();fireEvent.click(screen.getByRole("button",{name:"Java"}));
  expect(screen.getByLabelText("Java sample code")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"6"}));
  expect(screen.getByText("Exactly. 0 + 1 + 2 + 3 = 6.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:/Infosys/}));expect(screen.getByRole("heading",{name:"Infosys"})).toBeTruthy();
 });
});