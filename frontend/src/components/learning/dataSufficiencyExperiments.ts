import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
function profile(title:string,first:string,second:string,target:string):TeachingCapabilityProfile{
 return {engine:"exactStatementSufficiency",title,
 predictionLabel:'Predict [I only, II only, I and II] as quoted statuses, e.g. ["insufficient","insufficient","sufficient"]',
 resultLabel:"Statement sufficiency",
 fields:[
  {key:"first",label:"Statement I: a,b,c for ax + by = c",initial:first,help:"Use whole coefficients −20–20 and right side −1000–1000. Variables are rational numbers."},
  {key:"second",label:"Statement II: a,b,c for ax + by = c",initial:second,help:"Test an independent equation, a redundant proportional equation or incompatible constants."},
  {key:"target",label:"Requested expression",initial:target,help:"Choose x, y, sum (x+y) or product (xy). Statuses: sufficient, insufficient, inconsistent."},
 ]};
}
export const dataSufficiencyExperiments={
 "kinetic.reasoning.018.v2":profile("Check each statement before combining them","1,1,10","0,1,3","x"),
 "kinetic.reasoning.extension.061.v3":profile("Check whether the requested sum is already fixed","1,1,10","1,0,3","sum"),
 "kinetic.reasoning.extension.062.v3":profile("Distinguish independent, redundant, and contradictory constraints","1,1,8","1,-1,2","x"),
 "kinetic.reasoning.extension.091.v3":profile("A product can be known without both factors","1,0,0","0,1,5","product"),
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
