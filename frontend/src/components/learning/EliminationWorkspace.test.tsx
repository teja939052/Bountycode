// @vitest-environment jsdom
import React from "react";
import {afterEach,describe,it,expect} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import EliminationWorkspace from "./EliminationWorkspace";
import {eliminationBindings,eliminationBindingFor} from "./eliminationBindings";
import {eliminationPrompts,initialOptionNotes,updateOptionNote,readyForChoice,reviewSelection,eliminationAllowed} from "./eliminationModel";
afterEach(cleanup);
describe("Evidence elimination workspace",()=>{
 it("has 176 unique explicit identities and valid modes",()=>{expect(Object.keys(eliminationBindings)).toHaveLength(176);expect(new Set(Object.values(eliminationBindings).map(x=>x.planningId)).size).toBe(176);for(const b of Object.values(eliminationBindings))expect(eliminationPrompts[b.mode]).toBeDefined();expect(eliminationBindingFor("constructor")).toBeUndefined()});
 it("requires a clue, kept and eliminated candidates and reasons",()=>{let notes=initialOptionNotes(3);notes=updateOptionNote(notes,0,{mark:"keep",reason:"matches"});notes=updateOptionNote(notes,1,{mark:"eliminate",reason:"conflicts"});expect(readyForChoice("rule",notes)).toBe(true);expect(readyForChoice(" ",notes)).toBe(false);expect(readyForChoice("rule",updateOptionNote(notes,1,{reason:" "}))).toBe(false)});
 it("provides only feedback grounded in the submitted server result",()=>{const notes=[{mark:"eliminate" as const,reason:"test"},{mark:"keep" as const,reason:"test"}];expect(reviewSelection(notes,0,true)).toContain("marked for elimination");expect(reviewSelection(notes,1,false)).toContain("retained option was incorrect");expect(reviewSelection(notes,null,false)).toBeNull();expect(reviewSelection(notes,1,null)).toBeNull()});
 it("preserves phase and flag gates",()=>{expect(eliminationAllowed(true,"learn","practice",4)).toBe(true);expect(eliminationAllowed(true,"assessment","practice",4)).toBe(false);expect(eliminationAllowed(false,"learn","practice",4)).toBe(false);expect(eliminationAllowed(true,"learn","assessment",4)).toBe(false)});
 it("can skip optional notes and displays the existing submit controls",()=>{render(<EliminationWorkspace mode="grammar" options={["is","are"]} submitted={false} selectedIndex={null} correct={null}><button>Server choice</button></EliminationWorkspace>);expect(screen.queryByText("Server choice")).toBeNull();expect((screen.getByRole("button",{name:"Choose my final answer"}) as HTMLButtonElement).disabled).toBe(true);fireEvent.click(screen.getByText("Skip notes and answer"));expect(screen.getByText("Server choice")).toBeTruthy();fireEvent.click(screen.getByText("Start elimination again"));expect(screen.queryByText("Server choice")).toBeNull()});
});
