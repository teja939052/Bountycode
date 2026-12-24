import {describe,it,expect} from "vitest";
import {recoveredSimulationBindings,recoveredDemos} from "./RecoveredSimulationSlot";
import {recoveredSimulationIdentities} from "./recoveredSimulationIdentities";
import {contrastBindings} from "../contrastBindings";
import {transferBindings,transferBindingFor} from "../transferBindings";
import {expansion01TransferBindings} from "../expansion01TransferBindings";
import {reasoningBindings} from "../reasoningBindings";
import {eliminationBindings} from "../eliminationBindings";
import {matchesLearningBinding} from "../learningBindingIdentity";

describe("Consolidated learning workspace inventory",()=>{
 it("binds every recovered simulation exactly once to a versioned lesson",()=>{
  const keys=Object.keys(recoveredSimulationBindings).sort();
  expect(keys).toHaveLength(350);
  expect(keys).toEqual(Object.keys(recoveredSimulationIdentities).sort());
  for(const key of keys){
   expect(recoveredDemos[recoveredSimulationBindings[key]]).toBeDefined();
   const binding=recoveredSimulationIdentities[key];
   expect(matchesLearningBinding({version:binding.version,skill_id:binding.skillId},binding)).toBe(true);
   expect(matchesLearningBinding({version:"changed",skill_id:binding.skillId},binding)).toBe(false);
  }
 });
 it("keeps teaching workspace identities distinct",()=>{
  const ids=[...Object.keys(recoveredSimulationBindings),...Object.keys(contrastBindings),...Object.keys(transferBindings),...Object.keys(expansion01TransferBindings),...Object.keys(reasoningBindings),...Object.keys(eliminationBindings)];
  expect(ids).toHaveLength(2094);
  expect(new Set(ids).size).toBe(2094);
  expect(Object.keys(expansion01TransferBindings)).toHaveLength(44);
  for(const [slug,binding] of Object.entries(expansion01TransferBindings))expect(transferBindingFor(slug)).toEqual(binding);
 });
 it("produces nonempty traces for every recovered default model",()=>{
  for(const demo of Object.values(recoveredDemos)){
   const values=Object.fromEntries(demo.controls.map(control=>[control.key,control.initial]));
   const frames=demo.trace(values);
   expect(frames.length, demo.id).toBeGreaterThan(0);
   expect(frames.every(frame=>frame.title&&frame.narration&&Array.isArray(frame.cells)),demo.id).toBe(true);
  }
 });
});
