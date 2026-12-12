// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import TeachingCaseLab,{normalizeTeachingOutput} from "./TeachingCaseLab";
afterEach(cleanup);
const cases=[
 {label:"Case A",code:"int n=3;",illustrative_output:"3\n",reasoning:"First trace."},
 {label:"Case B",code:"int n=8;",illustrative_output:"8\n",reasoning:"Second trace."}
];
describe("authored dynamic teaching cases",()=>{
 it("normalizes line endings and surrounding whitespace",()=>{
  expect(normalizeTeachingOutput(" 3 \r\n 4\n")).toBe("3\n4");
  expect(normalizeTeachingOutput("3,4")).not.toBe(normalizeTeachingOutput("4,3"));
 });
 it("selects a changed case, hides prior result and compares new prediction",()=>{
  render(<TeachingCaseLab cases={cases}/>);
  expect(screen.queryByText("First trace.")).toBeNull();
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Correct prediction.")).toBeTruthy();
  expect(screen.getByText("First trace.")).toBeTruthy();
  fireEvent.click(screen.getByRole("button",{name:"Case B"}));
  expect(screen.queryByText("First trace.")).toBeNull();
  expect(screen.getByText("int n=8;")).toBeTruthy();
  expect((screen.getByLabelText("Your predicted output") as HTMLTextAreaElement).value).toBe("");
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Not quite. Compare your prediction with the authored output.")).toBeTruthy();
  expect(screen.getByText("Second trace.")).toBeTruthy();
 });
});
