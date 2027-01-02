import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

function residueProfile(engine:string,title:string,a:string,b:string,modulus:string):TeachingCapabilityProfile {
 return {engine,title,predictionLabel:"Predict the nonnegative remainder",resultLabel:"Remainder",
 fields:[
   {key:"a",label:"First integer",initial:a,help:"Enter a signed whole number from −100000 to 100000."},
   {key:"b",label:"Second integer",initial:b,help:"Enter a signed whole number; negative operands can reveal a sign error."},
   {key:"modulus",label:"Positive modulus",initial:modulus,help:"Enter 1–100000. Remainders must be nonnegative and strictly less than this modulus."},
 ]};
}
/** Exact Kinetic draft identities; public teaching computations only. */
export const modularArithmeticExperiments={
 "kinetic.quant.extension.035.v3":residueProfile("modularAddition","Reduce addends before adding","83","49","7"),
 "kinetic.quant.extension.036.v3":residueProfile("modularProduct","Reduce factors before multiplying","23","19","5"),
 "kinetic.quant.extension.095.v3":residueProfile("modularSubtraction","Normalize a negative difference","3","12","5"),
 "kinetic.quant.extension.037.v3":{
  engine:"positivePowerUnitDigit",title:"Trace the repeating cycle of a power's unit digit",
  predictionLabel:"Predict the unit digit (0–9)",resultLabel:"Unit digit",
  fields:[
   {key:"base",label:"Nonnegative integer base",initial:"7",help:"Enter 0–1000000; only the unit digit influences later unit digits."},
   {key:"exponent",label:"Positive integer exponent",initial:"13",help:"Enter 1–1000000000. Use a cycle boundary to test indexing; exponent zero is outside this lesson."},
  ],
 },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
