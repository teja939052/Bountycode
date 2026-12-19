// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ReasoningWorkspace from "./ReasoningWorkspace";
import {reasoningBindings,reasoningBindingFor} from "./reasoningBindings";
import {reasoningPrompts,workspaceAllowed,canRevealChoices} from "./reasoningWorkspaceModel";
afterEach(cleanup);
describe("Formative reasoning workspace",()=>{
 it("binds 300 exact identities with valid modes",()=>{expect(Object.keys(reasoningBindings)).toHaveLength(300);expect(new Set(Object.values(reasoningBindings).map(x=>x.planningId)).size).toBe(300);for(const b of Object.values(reasoningBindings))expect(reasoningPrompts[b.mode]).toBeDefined();expect(reasoningBindingFor("toString")).toBeUndefined()});
 it("is disabled for assessments, unflagged sessions and nonchoice steps",()=>{expect(workspaceAllowed(true,"practice","learn",4)).toBe(true);expect(workspaceAllowed(true,"practice","assessment",4)).toBe(false);expect(workspaceAllowed(true,"assessment","learn",4)).toBe(false);expect(workspaceAllowed(false,"practice","learn",4)).toBe(false);expect(workspaceAllowed(true,"practice","learn",1)).toBe(false);expect(canRevealChoices(" ","rule")).toBe(false)});
 it("hides choices until notes or explicit skip; reset removes notes",()=>{render(<ReasoningWorkspace mode="trace" submitted={false} correct={null}><button>Choice A</button></ReasoningWorkspace>);expect(screen.queryByText("Choice A")).toBeNull();const reveal=screen.getByRole("button",{name:"Compare with choices"}) as HTMLButtonElement;expect(reveal.disabled).toBe(true);fireEvent.change(screen.getByLabelText(reasoningPrompts.trace.first),{target:{value:"x=1"}});fireEvent.change(screen.getByLabelText(reasoningPrompts.trace.second),{target:{value:"x becomes 2"}});expect(reveal.disabled).toBe(false);fireEvent.click(reveal);expect(screen.getByText("Choice A")).toBeTruthy();fireEvent.click(screen.getByText("Hide choices and start reasoning again"));expect(screen.queryByText("Choice A")).toBeNull();fireEvent.click(screen.getByText("Show choices without notes"));expect(screen.getByText("Choice A")).toBeTruthy()});
 it("only shows reflection after server-graded wrong answer",()=>{const {rerender}=render(<ReasoningWorkspace mode="contract" submitted={false} correct={null}><button>Choice A</button></ReasoningWorkspace>);expect(screen.queryByText(/Which part would you revisit/)).toBeNull();rerender(<ReasoningWorkspace mode="contract" submitted correct={false}><button>Choice A</button></ReasoningWorkspace>);expect(screen.getByText(/Which part would you revisit/)).toBeTruthy();expect(screen.getByLabelText("Write a corrected reasoning path")).toBeTruthy()});
});
