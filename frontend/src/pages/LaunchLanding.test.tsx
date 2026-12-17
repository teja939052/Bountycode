import {render,screen,fireEvent} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {describe,it,expect,vi} from "vitest";
import LaunchLanding from "./LaunchLanding";
import {paperGeometry} from "../components/landing/FirstLineMotion";
vi.mock("../components/landing/GoogleOneTap",()=>({default:()=>null}));
describe("The First Line",()=>{
 const open=()=>render(<MemoryRouter><LaunchLanding/></MemoryRouter>);
 it("uses the original editorial architecture with an accessible account path",()=>{
  const {container}=open();expect(screen.getByRole("heading",{level:1}).textContent).toContain("Every idea");
  expect(screen.getByRole("link",{name:"Start learning"}).getAttribute("href")).toBe("/register");
  expect(container.querySelector("canvas,video")).toBeNull();
  expect(screen.getByRole("img",{name:/Folded paper architecture/})).toBeTruthy();
 });
 it("retains the working binary search and comparison trace",()=>{
  open();const compare=screen.getByRole("button",{name:"Compare middle"});
  fireEvent.click(compare);expect(screen.getByLabelText("Comparison history").textContent).toContain("28");
  for(let i=0;i<4&&!compare.hasAttribute("disabled");i++)fireEvent.click(compare);
  expect(screen.getByText("Found at index 9.")).toBeTruthy();
 });
 it("allows a decision-machine input change, and preserves language and company interactions",()=>{
  const {container}=open();
  const input=container.querySelector<HTMLButtonElement>(".fl-inputs button")!;
  fireEvent.click(input);expect(input.getAttribute("aria-pressed")).toBe("true");
  fireEvent.click(screen.getByRole("button",{name:"Java"}));expect(screen.getByLabelText("Java sample code")).toBeTruthy();
  const answers=container.querySelector(".bs-predict")!;
  fireEvent.click(Array.from(answers.querySelectorAll("button")).find(b=>b.textContent==="6")!);
  expect(screen.getByText("Exactly. 0 + 1 + 2 + 3 = 6.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:/Infosys/}));expect(screen.getByRole("heading",{name:"Infosys"})).toBeTruthy();
 });
 it("keeps every paper edge connected and every frame deterministic",()=>{
  for(let f=0;f<=1;f+=.025){const a=paperGeometry(f);expect(a.panels).toHaveLength(10);expect(a).toEqual(paperGeometry(f));for(let i=0;i<9;i++){const left=a.panels[i].split(" "),right=a.panels[i+1].split(" ");expect(left[1]).toBe(right[0]);expect(left[2]).toBe(right[3]);}}
 });
});