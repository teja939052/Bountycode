import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

function digitProfile(engine:string,title:string,left:string,right:string):TeachingCapabilityProfile {
 return {engine,title,predictionLabel:"Predict the smallest matching digit, or NULL if none",resultLabel:"Smallest matching digit",
 fields:[
  {key:"left",label:"First digit of the three-digit integer",initial:left,help:"Enter 1–9; the first digit cannot be zero."},
  {key:"right",label:"Last digit",initial:right,help:"Enter 0–9. The middle digit x can be any digit 0–9; compare every match."},
 ]};
}
export const divisibilityExperiments={
 "kinetic.quant.extension.038.v3":digitProfile("missingDigitNine","Use the digit sum to test divisibility by nine","4","2"),
 "kinetic.quant.extension.098.v3":digitProfile("missingDigitEleven","Use alternating digit sum to test divisibility by eleven","4","3"),
 "kinetic.quant.extension.039.v3":{
  engine:"countInclusiveMultiples",title:"Count multiples with inclusive bounds",
  predictionLabel:"Predict the number of integer multiples, including endpoints",resultLabel:"Multiple count",
  fields:[
   {key:"left",label:"Inclusive lower bound",initial:"13",help:"Use signed whole bounds; zero and negative multiples are allowed if in range."},
   {key:"right",label:"Inclusive upper bound",initial:"48",help:"Must be at least the lower bound."},
   {key:"divisor",label:"Positive divisor",initial:"6",help:"Enter a positive whole divisor. The same divisor is used for every candidate."},
  ],
 },
 "kinetic.quant.extension.099.v3":{
  engine:"largestMultipleAtMost",title:"Locate the last multiple at or below a bound",
  predictionLabel:"Predict the largest integer multiple not exceeding the bound",resultLabel:"Largest multiple",
  fields:[
   {key:"bound",label:"Inclusive upper bound",initial:"97",help:"Try an exact multiple or a negative integer to test the behavior of floor."},
   {key:"divisor",label:"Positive divisor",initial:"8",help:"Enter 1–1000000; integer multiples can include zero or negative values."},
  ],
 },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
