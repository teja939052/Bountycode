import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
function profile(title:string,sets:string,premise1:string,premise2:string,query:string):TeachingCapabilityProfile{
 return {engine:"categoricalEntailment",title,
 predictionLabel:"Predict must follow, not forced, contradicted, or inconsistent premises",
 resultLabel:"Conclusion status",
 fields:[
  {key:"sets",label:"Set names (A, B, then optional C)",initial:sets,help:"Enter two or three comma-separated distinct names, in the order A/B/C."},
  {key:"premise1",label:"First premise",initial:premise1,help:"Use all A B, some A B, no A B, some-not A B or exists A. A universal does not assert existence."},
  {key:"premise2",label:"Optional second premise",initial:premise2,help:"Use the same syntax or leave blank. Change one premise to see surviving models."},
  {key:"query",label:"Proposed conclusion",initial:query,help:"Use the same syntax. Test whether every feasible model supports it; distinguish inconsistency from validity."},
 ]};
}
export const syllogismExperiments={
 "kinetic.reasoning.013.v1":profile("Follow a witness through set inclusion","coders, learners, interns","all A B","some A C","some C B"),
 "kinetic.reasoning.extension.053.v3":profile("Test the existential information needed by universals","analysts, graduates","all A B","exists A","exists B"),
 "kinetic.reasoning.extension.054.v3":profile("Check existential conversion with the same witness","engineers, musicians","some A B","","some B A"),
 "kinetic.reasoning.extension.055.v3":profile("Propagate exclusion through set inclusion","A, B, C","all A B","no B C","no A C"),
 "kinetic.reasoning.extension.087.v3":profile("Distinguish some-not existence from reversed claims","A, B","some-not A B","","exists A"),
 "kinetic.reasoning.extension.088.v3":profile("Check symmetric disjointness without adding existence","engineers, minors","no A B","","no B A"),
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
