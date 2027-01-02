import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Source-bound profiles; wrappers use the existing gcd engine's actual trace. */
export const factorRelationExperiments={
 "kinetic.quant.extension.043.v3":{
  engine:"equalSizeGrouping",title:"Find the largest equal-size group for two collections",
  predictionLabel:"Predict the largest group size in items",resultLabel:"Largest group size",
  fields:[
   {key:"a",label:"First collection size",initial:"42",help:"Enter 1–100000 whole items."},
   {key:"b",label:"Second collection size",initial:"56",help:"The group size must divide both sizes exactly."},
  ],
 },
 "kinetic.quant.extension.044.v3":{
  engine:"simultaneousRecurrence",title:"Find the next common ring after a shared start",
  predictionLabel:"Predict the next common ring time in minutes",resultLabel:"Next simultaneous ring (minutes)",
  fields:[
   {key:"a",label:"First alarm period (minutes)",initial:"6",help:"Enter a positive whole period (1–100000 minutes); both start at minute 0."},
   {key:"b",label:"Second alarm period (minutes)",initial:"15",help:"Find the smallest positive multiple of both periods, not their product unless coprime."},
  ],
 },
 "kinetic.quant.extension.101.v3":{
  engine:"recoverFactorPartner",title:"Use and verify the GCD–LCM product identity",
  predictionLabel:"Predict the second integer, or NULL if the claims are inconsistent",resultLabel:"Verified second integer",
  fields:[
   {key:"a",label:"Known positive integer",initial:"12",help:"Enter 1–100000."},
   {key:"gcd",label:"Claimed greatest common divisor",initial:"4",help:"Enter 1–100000; it must divide both numbers."},
   {key:"lcm",label:"Claimed least common multiple",initial:"60",help:"Enter 1–10000000000; the implied partner must be within the model bound of 100000."},
  ],
 },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
