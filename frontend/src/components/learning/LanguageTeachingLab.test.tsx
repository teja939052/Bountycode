// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import LanguageTeachingLab,{type LanguageLenses,resolveTeachingLanguage,LANGUAGE_IDS} from "./LanguageTeachingLab";
afterEach(cleanup);
const lenses=Object.fromEntries(LANGUAGE_IDS.map(lang=>[lang,{overview:lang+" implementation",library:lang+" operations",complexity:"O(1)",pitfall:"Check empty",compile_standard:lang,teaching_cases:[
 {label:"Peek",code:lang+" example 1",illustrative_output:"3\n",reasoning:"Read only."},
 {label:"Pop",code:lang+" example 2",illustrative_output:"2\n",reasoning:"Remove."}
]}])) as LanguageLenses;

describe("selected-language DSA teaching",()=>{
 it("normalizes preference and uses an explicit supported fallback",()=>{
  expect(resolveTeachingLanguage("C++")).toBe("cpp");
  expect(resolveTeachingLanguage("Python")).toBe("python");
  expect(resolveTeachingLanguage("java")).toBe("java");
  expect(resolveTeachingLanguage("unsupported")).toBe("cpp");
 });
 it.each(LANGUAGE_IDS)("defaults to the saved %s language",lang=>{
  render(<LanguageTeachingLab lenses={lenses} preferredLanguage={lang}/>);
  expect(screen.getByText(lang+" operations")).toBeTruthy();
  expect(screen.getByText(lang+" example 1")).toBeTruthy();
 });
 it("clears the previous prediction and result when comparing another language",()=>{
  render(<LanguageTeachingLab lenses={lenses} preferredLanguage="java"/>);
  fireEvent.change(screen.getByLabelText("Your predicted output"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare prediction"}));
  expect(screen.getByText("Your prediction matches.")).toBeTruthy();
  fireEvent.change(screen.getByLabelText("Compare language"),{target:{value:"c"}});
  expect(screen.getByText("c operations")).toBeTruthy();
  expect(screen.getByText("c example 1")).toBeTruthy();
  expect(screen.queryByText("Your prediction matches.")).toBeNull();
  expect((screen.getByLabelText("Your predicted output") as HTMLTextAreaElement).value).toBe("");
 });
 it("follows a loaded profile when there is no local override",()=>{
  const {rerender}=render(<LanguageTeachingLab lenses={lenses}/>);
  expect(screen.getByText("cpp operations")).toBeTruthy();
  rerender(<LanguageTeachingLab lenses={lenses} preferredLanguage="python"/>);
  expect(screen.getByText("python operations")).toBeTruthy();
 });
});
