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
 "kinetic.dsa.pattern.prefix.18.v5":{
  engine:"countPrefixesBelow",title:"Signed prefixes: don't stop at the first threshold violation",
  predictionLabel:"Predict how many nonempty prefixes are below the threshold",resultLabel:"Qualifying prefixes",
  fields:[
   {key:"values",label:"Signed values",initial:"4,-6,3",help:"Enter up to 32 integers; negatives can decrease the running sum."},
   {key:"threshold",label:"Strict upper threshold",initial:"2",help:"Count each nonempty prefix whose sum is strictly less than this value."},
  ],
 },
 "kinetic.dsa.pattern.prefix.20.v5":{
  engine:"firstPrefixReaching",title:"Find the shortest prefix that reaches the threshold",
  predictionLabel:"Predict the first reaching prefix length (n+1 if none)",resultLabel:"First reaching length",
  fields:[
   {key:"values",label:"Signed values",initial:"2,0,3,4",help:"Include zeros to test ties; try negatives to break the lower-bound assumption. Prefix length 0 is allowed."},
   {key:"threshold",label:"Target threshold",initial:"5",help:"Find the earliest boundary whose sum is at least this value, or n+1 if absent."},
  ],
 },
 "kinetic.dsa.pattern.prefix.21.v5":{
  engine:"equilibriumIndices",title:"Compare left and right sums without counting the current element",
  predictionLabel:"Predict the first matching index (−1 if absent) or comma-separated indices for all mode",resultLabel:"Balance result",
  fields:[
   {key:"values",label:"Signed values",initial:"1,7,3,6,5,6",help:"Enter up to 32 whole values. Try 0,0,0 to test multiple matches; blank is empty."},
   {key:"mode",label:"Tie policy",initial:"first",help:"first: earliest match or −1; all: all matches in order, [] for none."},
  ],
 },
 "kinetic.dsa.pattern.prefix.19.v5":{
  engine:"sparseRangeExtrema",title:"Cover each static range with two power-of-two blocks",
  predictionLabel:"Predict each range extremum, in order (comma-separated)",resultLabel:"Range extrema",
  fields:[
   {key:"values",label:"Static values",initial:"7,2,5,1,6",help:"Enter 1–32 whole numbers. Updates would require rebuilding."},
   {key:"ranges",label:"Nonempty half-open ranges",initial:"1:4",help:"Enter 1–8 left:right ranges, where 0 ≤ left < right ≤ array length."},
   {key:"mode",label:"Extremum",initial:"min",help:"min or max. These operations tolerate overlap; ordinary sums do not."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
