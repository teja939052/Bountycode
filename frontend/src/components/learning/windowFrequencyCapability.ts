import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// These unreviewed sources use different algorithms and result contracts.
export const oddWindowLessonId="kinetic.dsa.pattern.sliding-window.16.v5";
export const requiredSymbolsLessonId="kinetic.dsa.pattern.sliding-window.17.v5";
export const binaryFlipWindowLessonId="kinetic.dsa.pattern.sliding-window.18.v5";
export const fixedWindowBoundsLessonId="kinetic.dsa.pattern.sliding-window.01.v3";
export const longestUniqueWindowLessonId="kinetic.dsa.pattern.sliding-window.09.v3";
export const replacementBudgetWindowLessonId="kinetic.dsa.pattern.sliding-window.10.v3";
export const windowAverageThresholdLessonId="kinetic.dsa.pattern.sliding-window.13.v5";
export const windowMaximumLessonId="kinetic.dsa.pattern.sliding-window.03.v3";
export const frequencyWindowLessonId="kinetic.dsa.pattern.sliding-window.04.v3";
export const frequencyWindowTransferLessonId="kinetic.dsa.pattern.sliding-window.14.v5";
export const atMostDistinctLessonId="kinetic.dsa.pattern.sliding-window.05.v3";
export const exactDistinctLessonId="kinetic.dsa.pattern.sliding-window.06.v3";
export const monotonicFeasibilityLessonId="kinetic.dsa.pattern.sliding-window.11.v3";
export const signedWindowLessonId="kinetic.dsa.pattern.sliding-window.12.v3";
export const windowFrequencyExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
 [oddWindowLessonId]:{
  engine:"oddWindowCounts",title:"Count at-most and exactly-k odd-number windows",
  predictionLabel:"Predict at-most and exactly-k counts (comma-separated)",resultLabel:"At-most and exact counts",
  fields:[
   {key:"values",label:"Values in order",initial:"1,2,1",help:"Enter 1–32 signed whole numbers between -10000 and 10000."},
   {key:"k",label:"Odd-number budget",initial:"1",help:"Choose a whole number from 0 to 32."},
  ],
 },
 [requiredSymbolsLessonId]:{
  engine:"requiredSymbolsWindow",title:"Track last positions of required symbols",
  predictionLabel:"Predict the number of subarrays containing all required symbols",resultLabel:"Valid subarrays",
  fields:[
   {key:"values",label:"Symbols in order",initial:"0,1,2,0",help:"Enter 1–32 symbols from zero through the alphabet size minus one."},
   {key:"size",label:"Alphabet size",initial:"3",help:"Choose 3 or 4 required symbols."},
  ],
 },
 [binaryFlipWindowLessonId]:{
  engine:"binaryFlipWindow",title:"Find the longest binary range within a flip budget",
  predictionLabel:"Predict the longest feasible length",resultLabel:"Longest length",
  fields:[
   {key:"values",label:"Binary values",initial:"1,0,1,1,0,1",help:"Enter 1–32 binary values, 0 or 1."},
   {key:"k",label:"Zero-flip budget",initial:"1",help:"Choose a whole number from 0 to 32."},
  ],
 },
 [fixedWindowBoundsLessonId]:{
  engine:"fixedWindowBounds",title:"List the valid fixed-width windows",
  predictionLabel:"Predict the number of valid nonempty windows",resultLabel:"Valid windows",
  fields:[
   {key:"n",label:"Number of values",initial:"5",help:"Choose a whole number from 0 to 32."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a whole number from 0 to 32. Zero-length windows are excluded."},
  ],
 },
 [longestUniqueWindowLessonId]:{
  engine:"longestUniqueWindow",title:"Find the longest range without repeated values",
  predictionLabel:"Predict the longest no-repeat range length",resultLabel:"Longest no-repeat length",
  fields:[{key:"values",label:"Values in order",initial:"1,2,1,3",help:"Enter 1–32 whole numbers between -10000 and 10000."}],
 },
 [replacementBudgetWindowLessonId]:{
  engine:"replacementBudgetWindow",title:"Keep replacements within a budget",
  predictionLabel:"Predict the longest range within the replacement budget",resultLabel:"Longest valid range length",
  fields:[
   {key:"values",label:"Symbols in order",initial:"0,1,0,2,0",help:"Enter 1–32 symbols; each symbol must be 0, 1 or 2."},
   {key:"k",label:"Replacement budget",initial:"1",help:"Choose a whole number from 0 to 32."},
  ],
 },
 [windowAverageThresholdLessonId]:{
  engine:"windowAverageThreshold",title:"Compare window averages without rounding",
  predictionLabel:"Predict how many window averages meet the threshold",resultLabel:"Qualifying windows",
  fields:[
   {key:"values",label:"Values in order",initial:"2,2,2,2,5,5",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a length from 1 through the number of values."},
   {key:"numerator",label:"Threshold numerator",initial:"3",help:"Enter a whole number from -10000 to 10000."},
   {key:"denominator",label:"Threshold denominator",initial:"1",help:"Enter a positive whole number from 1 to 10000."},
  ],
 },
 [windowMaximumLessonId]:{
  engine:"windowMax",title:"Keep maximum candidates in a decreasing deque",
  predictionLabel:"Predict the maximum of each complete window (comma-separated)",resultLabel:"Window maxima",
  fields:[
   {key:"values",label:"Values in order",initial:"2,1,4,3",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"2",help:"Choose a length from 1 through the number of values."},
  ],
 },
 [frequencyWindowLessonId]:{
  engine:"frequencyWindow",title:"Track the frequencies inside each fixed window",
  predictionLabel:"Predict distinct counts for each complete window (comma-separated)",
  resultLabel:"Distinct counts",
  fields:[
   {key:"values",label:"Values in order",initial:"1,1,2,3",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a length from 1 through the number of values."},
  ],
 },
 [frequencyWindowTransferLessonId]:{
  engine:"frequencyWindow",title:"Compare distinct counts as a fixed window moves",
  predictionLabel:"Predict distinct counts for each complete window (comma-separated)",
  resultLabel:"Distinct counts",
  fields:[
   {key:"values",label:"Values in order",initial:"1,2,1,3,2",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a length from 1 through the number of values."},
  ],
 },
 [atMostDistinctLessonId]:{
  engine:"atMostDistinct",title:"Count windows with at most k distinct values",
  predictionLabel:"Predict the number of subarrays with at most k distinct values",resultLabel:"Valid subarrays",
  fields:[
   {key:"values",label:"Values in order",initial:"1,2,1,3",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Distinct-value limit",initial:"2",help:"Choose a whole number from 0 to 32."},
  ],
 },
 [exactDistinctLessonId]:{
  engine:"exactDistinct",title:"Count exactly k distinct values by subtraction",
  predictionLabel:"Predict the number of subarrays with exactly k distinct values",resultLabel:"Exact-count subarrays",
  fields:[
   {key:"values",label:"Values in order",initial:"1,2,1,2,3",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Distinct-value count",initial:"2",help:"Choose a whole number from 0 to 32."},
  ],
 },
 // Same verified behavior as the signed counterexample; start from the
 // source's nonnegative example and let a learner change its sign assumptions.
 [monotonicFeasibilityLessonId]:{
  engine:"signedWindowComparison",title:"Test why monotonic window feasibility matters",
  predictionLabel:"Predict both longest lengths: shrinking rule, exhaustive search",
  resultLabel:"Rule and exhaustive lengths",
  fields:[
   {key:"values",label:"Values in order",initial:"2,3,1",help:"Enter 1–32 whole numbers between -10000 and 10000. Try 5,-4 with limit 2 to break the nonnegative assumption."},
   {key:"k",label:"Maximum allowed sum",initial:"5",help:"Enter a whole-number limit from -100000 to 100000."},
  ],
 },
 [signedWindowLessonId]:{
  engine:"signedWindowComparison",title:"Compare a window rule with signed exhaustive search",
  predictionLabel:"Predict the two best lengths: nonnegative-only rule, exhaustive search",
  resultLabel:"Rule and exhaustive lengths",
  fields:[
   {key:"values",label:"Signed values",initial:"5,-4",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Maximum allowed sum",initial:"2",help:"Enter a whole-number limit from -100000 to 100000."},
  ],
 },
});
