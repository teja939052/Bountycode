import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source: kinetic.expansion02.quant.017.v1, aptitude.quantitative.
 * Formative comparison uses rupees and positive whole output units. */
export const unitCostExperiments={
  "kinetic.expansion02.quant.017.v1":{
    engine:"unitCostSensitivity",title:"Spread one fixed cost over three output volumes",
    predictionLabel:'Predict exact ₹/unit at A, B, C as quoted values, e.g. ["12","8.5","25/3"]',
    resultLabel:"Exact average cost per unit (₹)",
    fields:[
      {key:"fixed",label:"Fixed cost (₹)",initial:"1200",help:"Use a nonnegative amount with up to two decimal places. This total stays fixed."},
      {key:"variable",label:"Variable cost per unit (₹)",initial:"10",help:"This per-unit amount stays constant for all scenarios."},
      {key:"volumeA",label:"Output A (units)",initial:"100",help:"Positive whole units; divide the fixed cost by this volume."},
      {key:"volumeB",label:"Output B (units)",initial:"200",help:"Compare the new fixed contribution with A."},
      {key:"volumeC",label:"Output C (units)",initial:"300",help:"Try a third positive quantity; use a reduced fraction for non-paise-exact averages."},
    ],
  },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
