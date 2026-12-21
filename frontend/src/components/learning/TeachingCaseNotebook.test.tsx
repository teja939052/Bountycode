import {fireEvent,render,screen} from "@testing-library/react";
import {describe,it,expect,vi} from "vitest";
import TeachingCaseLab from "./TeachingCaseLab";
vi.mock("./NotebookProgram",()=>({default:({source,language}:{source:string;language:string})=><div aria-label="Notebook fixture">{language}:{source}</div>}));
const cases=[
 {label:"First",code:"print(1)",illustrative_output:"1\n",reasoning:"Print one."},
 {label:"Second",code:"print(2)",illustrative_output:"2\n",reasoning:"Print two."},
];
describe("Authored teaching case notebook",()=>{
 it("opens the exact selected example and replaces it when the case changes",async()=>{
  render(<TeachingCaseLab cases={cases} language="python"/>);
  expect(screen.queryByLabelText("Notebook fixture")).toBeNull();
  fireEvent.click(screen.getByRole("button",{name:"Try in notebook: First"}));
  expect((await screen.findByLabelText("Notebook fixture")).textContent).toBe("python:print(1)");
  fireEvent.click(screen.getByRole("button",{name:"Try in notebook: Second"}));
  expect((await screen.findByLabelText("Notebook fixture")).textContent).toBe("python:print(2)");
  fireEvent.click(screen.getByRole("button",{name:"Close notebook: Second"}));
  expect(screen.queryByLabelText("Notebook fixture")).toBeNull();
 });
 it("does not offer execution for an unsupported language",()=>{
  render(<TeachingCaseLab cases={cases} language="sql"/>);
  expect(screen.queryByRole("button",{name:"Try in notebook: First"})).toBeNull();
 });
});
