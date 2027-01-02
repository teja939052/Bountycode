import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

const ranges={key:"ranges",label:"Half-open query ranges",initial:"1:4",help:"Enter 1–8 comma-separated left:right ranges, with 0 ≤ left ≤ right ≤ array length. Equal endpoints mean empty."};
export const dsaPrefixExperiments={
 "kinetic.dsa.pattern.prefix.17.v5":{
  engine:"prefixParityQueries",title:"Cancel the common prefix with XOR",
  predictionLabel:"Predict the parity of each queried sum, in order (0 or 1; comma-separated)",resultLabel:"Range parities",
  fields:[
   {key:"values",label:"Signed values",initial:"3,2,4,5",help:"Enter up to 32 integers from −10000 to 10000, or blank for an empty array."},
   ranges,
  ],
 },
 "kinetic.dsa.pattern.prefix.22.v5":{
  engine:"weightedPrefixQueries",title:"Change global weights into local range weights",
  predictionLabel:"Predict each weighted range sum, in order (comma-separated)",resultLabel:"Weighted range sums",
  fields:[
   {key:"values",label:"Signed values",initial:"2,3,4,5",help:"Enter up to 32 integers from −10000 to 10000, or blank for an empty array."},
   ranges,
   {key:"start",label:"Local starting weight",initial:"1",help:"Enter 1 for weights 1,2,… or 0 for weights 0,1,… . Compare the same range."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
