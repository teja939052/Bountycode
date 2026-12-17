import {render,screen,fireEvent} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {describe,it,expect,vi} from "vitest";
import LaunchLanding from "./LaunchLanding";
import {machineFrame} from "../components/landing/FirstLineMotion";
vi.mock("../components/landing/GoogleOneTap",()=>({default:()=>null}));
describe("The First Line",()=>{
 const open=()=>render(<MemoryRouter><LaunchLanding/></MemoryRouter>);
 it("keeps the headline and the illustration separate with an accessible account path",()=>{
  const {container}=open();expect(screen.getByRole("heading",{level:1}).textContent).toContain("Learn to code.");
  expect(screen.getByRole("link",{name:"Start learning"}).getAttribute("href")).toBe("/register");
  expect(container.querySelector("canvas,video")).toBeNull();
  expect(screen.getByRole("img",{name:/illustrated program transforming input/})).toBeTruthy();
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
 it("keeps motion positions finite and repeatable",()=>{
  expect(machineFrame(0)).toMatchObject({left:128,right:512,y:111,wire:0,inputOpacity:1,resultOpacity:0});
  expect(machineFrame(1)).toMatchObject({left:272,right:368,y:166,wire:1,inputOpacity:0,resultY:248,resultOpacity:1});
  for(let f=0;f<=1;f+=.025)expect(machineFrame(f)).toEqual(machineFrame(f));
 });
 it("renders the hero art and text in separate layout containers",()=>{
  const {container}=open();
  expect(container.querySelector(".fl-hero-copy h1")).toBeTruthy();
  expect(container.querySelector(".fl-hero-art h1")).toBeNull();
  expect(container.querySelector(".fl-end-composition > div h2")).toBeTruthy();
 });
});