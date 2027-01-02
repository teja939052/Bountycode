import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
const fractionFields=(a:string,b:string,c:string,d:string)=>[
 {key:"a",label:"First numerator",initial:a,help:"Enter a signed integer from −10000 to 10000."},
 {key:"b",label:"First positive denominator",initial:b,help:"Enter 1–10000; the denominator must be positive."},
 {key:"c",label:"Second numerator",initial:c,help:"Enter a signed integer from −10000 to 10000."},
 {key:"d",label:"Second positive denominator",initial:d,help:"Enter 1–10000; do not divide by zero."},
];
export const rationalQuantityExperiments={
 "kinetic.quant.extension.045.v3":{
  engine:"fractionOfRemaining",title:"Track the changing base after two removals",predictionLabel:"Predict exact remaining units (integer or reduced fraction)",resultLabel:"Remaining units (exact)",
  fields:[
   {key:"initial",label:"Starting quantity (units)",initial:"120",help:"Enter 0–1000000 whole units. A fractional result is exact for divisible quantities, not whole items."},
   {key:"first",label:"First fraction removed",initial:"1/3",help:"Enter a fraction from 0 to 1 inclusive, e.g. 1/3."},
   {key:"second",label:"Fraction of the remainder removed",initial:"1/4",help:"This fraction uses the new base, not the starting quantity."},
  ],
 },
 "kinetic.quant.extension.046.v3":{
  engine:"singleRepeatingDigit",title:"Cancel the repeated decimal tail with 10x − x",predictionLabel:"Predict the numerator over 9 before reduction",resultLabel:"Numerator over 9",
  fields:[{key:"block",label:"One repeated digit",initial:"4",help:"Enter exactly one digit, including 0 or 9."}],
 },
 "kinetic.quant.extension.104.v3":{
  engine:"twoRepeatingDigits",title:"Align a two-digit repeating tail with 100x − x",predictionLabel:"Predict the numerator over 99 before reduction",resultLabel:"Numerator over 99",
  fields:[{key:"block",label:"Two-digit repeating block",initial:"12",help:"Enter exactly two digits; keep a leading zero, e.g. 03."}],
 },
 "kinetic.quant.extension.102.v3":{
  engine:"fractionCrossProduct",title:"Compare fractions using the sign of cross-products",predictionLabel:"Predict the signed difference ad − bc",resultLabel:"Cross-product difference",
  fields:fractionFields("3","7","2","5"),
 },
 "kinetic.quant.extension.103.v3":{
  engine:"addWithCommonDenominator",title:"Add equivalent numerators over a common denominator",predictionLabel:"Predict the numerator over the requested denominator",resultLabel:"Requested numerator",
  fields:[...fractionFields("1","3","1","4"),{key:"target",label:"Requested common denominator",initial:"12",help:"Positive common multiple of both denominators, up to 100000000."}],
 },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
