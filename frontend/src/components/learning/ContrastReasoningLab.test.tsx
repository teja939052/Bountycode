// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import TeachingCaseLab from "./TeachingCaseLab";
import {alignContrastLines,comparePredictions,validContrastPair} from "./contrastModel";
import {contrastBindings,contrastBindingFor} from "./contrastBindings";
afterEach(cleanup);
const cases=[{label:"A",code:"x=1\nprint(x)",illustrative_output:"1\n",reasoning:"A assigns one."},{label:"B",code:"x=1\nx+=1\nprint(x)",illustrative_output:"2\n",reasoning:"B increments x."}];
describe("Reusable contrast reasoning",()=>{
 it("contains exactly 569 unique explicitly bound authored identities",()=>{expect(Object.keys(contrastBindings)).toHaveLength(569);expect(new Set(Object.values(contrastBindings).map(x=>x.planningId)).size).toBe(569);expect(contrastBindingFor("toString")).toBeUndefined();expect(contrastBindingFor("arbitrary title")).toBeUndefined()});
 it("aligns inserted lines without marking unchanged downstream lines",()=>{const lines=alignContrastLines(cases[0].code,cases[1].code);expect(lines.filter(x=>x.changed)).toHaveLength(1);expect(lines[2]).toMatchObject({a:"print(x)",b:"print(x)",changed:false});expect(validContrastPair(cases)).toBe(true);expect(validContrastPair([cases[0],cases[0]])).toBe(false)});
 it("distinguishes swapped and identical predictions from correct outputs",()=>{const pair=[cases[0],cases[1]] as [typeof cases[number],typeof cases[number]];const p=(text:string)=>({text,noOutput:false});expect(comparePredictions(pair,[p("1"),p("2")]).correct).toEqual([true,true]);expect(comparePredictions(pair,[p("2"),p("1")]).feedback).toContain("swapped");expect(comparePredictions(pair,[p("1"),p("1")]).feedback).toContain("identical");expect(comparePredictions(pair,[p(" 1"),p("2")]).correct).toEqual([false,true])});
 it("requires both predictions and reasoning, hides answers, then resets",()=>{render(<TeachingCaseLab cases={cases} contrast/>);const submit=screen.getByRole("button",{name:"Compare both predictions"}) as HTMLButtonElement;expect(submit.disabled).toBe(true);expect(screen.queryByText("A assigns one.")).toBeNull();fireEvent.change(screen.getByLabelText("Prediction for A"),{target:{value:"1"}});fireEvent.change(screen.getByLabelText("Prediction for B"),{target:{value:"2"}});fireEvent.change(screen.getByLabelText(/Which operation or rule/),{target:{value:"increment"}});expect(submit.disabled).toBe(false);fireEvent.click(submit);expect(screen.getByText("Both predictions match.")).toBeTruthy();fireEvent.click(screen.getByRole("button",{name:"Reset experiment"}));expect(screen.queryByText("A assigns one.")).toBeNull();expect(submit.disabled).toBe(true)});
 it("does not enable contrast by default",()=>{render(<TeachingCaseLab cases={cases}/>);expect(screen.queryByRole("region",{name:"Contrast reasoning lab"})).toBeNull()});
});
