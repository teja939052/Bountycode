import {describe,it,expect} from "vitest";
import {expansion01TransferBindings} from "./expansion01TransferBindings";
import {transferBindings,transferBindingFor} from "./transferBindings";
import {transferAllowed} from "./transferPracticeModel";
describe("Supplemental applied curriculum",()=>{it("does not duplicate locked bindings and resolves exact supplemental identities",()=>{const entries=Object.entries(expansion01TransferBindings);expect(entries).toHaveLength(44);expect(new Set(entries.map(([,b])=>b.planningId)).size).toBe(44);for(const [slug,b] of entries){expect(transferBindings[slug]).toBeUndefined();expect(transferBindingFor(slug)).toEqual(b);const lesson={id:slug,version:b.version,skill_id:b.skillId};const step={step_id:slug+":transfer",step_type:"explain",content:"Practice"};expect(transferAllowed(true,"learn",lesson,step,b)).toBe(true);expect(transferAllowed(true,"assessment",lesson,step,b)).toBe(false);}})});
