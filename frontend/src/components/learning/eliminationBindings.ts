import type {EliminationMode} from "./eliminationModel";
export type EliminationBinding={planningId:string;skillId:string;version:string;domain:string;mode:EliminationMode};
// Exact locked identities only; no authored answer data in this manifest.
export const eliminationBindings:Readonly<Record<string,EliminationBinding>>={
  "kinetic.reasoning.001.v2": {
    "planningId": "plan.reasoning.001",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.002.v2": {
    "planningId": "plan.reasoning.002",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.003.v2": {
    "planningId": "plan.reasoning.003",
    "skillId": "reasoning.analogies",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.004.v2": {
    "planningId": "plan.reasoning.004",
    "skillId": "reasoning.logical",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.005.v2": {
    "planningId": "plan.reasoning.005",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.007.v2": {
    "planningId": "plan.reasoning.007",
    "skillId": "reasoning.blood_relations",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.008.v2": {
    "planningId": "plan.reasoning.008",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.009.v2": {
    "planningId": "plan.reasoning.009",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.010.v2": {
    "planningId": "plan.reasoning.010",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.011.v2": {
    "planningId": "plan.reasoning.011",
    "skillId": "reasoning.puzzles",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.012.v2": {
    "planningId": "plan.reasoning.012",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.014.v2": {
    "planningId": "plan.reasoning.014",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.015.v2": {
    "planningId": "plan.reasoning.015",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.016.v2": {
    "planningId": "plan.reasoning.016",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.018.v2": {
    "planningId": "plan.reasoning.018",
    "skillId": "reasoning.data_sufficiency",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sufficiency"
  },
  "kinetic.reasoning.017.v2": {
    "planningId": "plan.reasoning.017",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.019.v2": {
    "planningId": "plan.reasoning.019",
    "skillId": "reasoning.puzzles",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.020.v2": {
    "planningId": "plan.reasoning.020",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.021.v2": {
    "planningId": "plan.reasoning.021",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.022.v2": {
    "planningId": "plan.reasoning.022",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.023.v2": {
    "planningId": "plan.reasoning.023",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.024.v2": {
    "planningId": "plan.reasoning.024",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.025.v2": {
    "planningId": "plan.reasoning.025",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.026.v3": {
    "planningId": "expand.reasoning.026",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.027.v3": {
    "planningId": "expand.reasoning.027",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.028.v3": {
    "planningId": "expand.reasoning.028",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.029.v3": {
    "planningId": "expand.reasoning.029",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.030.v3": {
    "planningId": "expand.reasoning.030",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.031.v3": {
    "planningId": "expand.reasoning.031",
    "skillId": "reasoning.analogies",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.032.v3": {
    "planningId": "expand.reasoning.032",
    "skillId": "reasoning.analogies",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.033.v3": {
    "planningId": "expand.reasoning.033",
    "skillId": "reasoning.analogies",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.034.v3": {
    "planningId": "expand.reasoning.034",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.035.v3": {
    "planningId": "expand.reasoning.035",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.036.v3": {
    "planningId": "expand.reasoning.036",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.037.v3": {
    "planningId": "expand.reasoning.037",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.038.v3": {
    "planningId": "expand.reasoning.038",
    "skillId": "reasoning.direction_sense",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.039.v3": {
    "planningId": "expand.reasoning.039",
    "skillId": "reasoning.direction_sense",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.040.v3": {
    "planningId": "expand.reasoning.040",
    "skillId": "reasoning.direction_sense",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.041.v3": {
    "planningId": "expand.reasoning.041",
    "skillId": "reasoning.blood_relations",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.042.v3": {
    "planningId": "expand.reasoning.042",
    "skillId": "reasoning.blood_relations",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.043.v3": {
    "planningId": "expand.reasoning.043",
    "skillId": "reasoning.blood_relations",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.044.v3": {
    "planningId": "expand.reasoning.044",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.045.v3": {
    "planningId": "expand.reasoning.045",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.046.v3": {
    "planningId": "expand.reasoning.046",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.047.v3": {
    "planningId": "expand.reasoning.047",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.048.v3": {
    "planningId": "expand.reasoning.048",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.049.v3": {
    "planningId": "expand.reasoning.049",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.050.v3": {
    "planningId": "expand.reasoning.050",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.051.v3": {
    "planningId": "expand.reasoning.051",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.052.v3": {
    "planningId": "expand.reasoning.052",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.053.v3": {
    "planningId": "expand.reasoning.053",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "deduction"
  },
  "kinetic.reasoning.extension.054.v3": {
    "planningId": "expand.reasoning.054",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "deduction"
  },
  "kinetic.reasoning.extension.055.v3": {
    "planningId": "expand.reasoning.055",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "deduction"
  },
  "kinetic.reasoning.extension.056.v3": {
    "planningId": "expand.reasoning.056",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.057.v3": {
    "planningId": "expand.reasoning.057",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.058.v3": {
    "planningId": "expand.reasoning.058",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.059.v3": {
    "planningId": "expand.reasoning.059",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.060.v3": {
    "planningId": "expand.reasoning.060",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.061.v3": {
    "planningId": "expand.reasoning.061",
    "skillId": "reasoning.data_sufficiency",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sufficiency"
  },
  "kinetic.reasoning.extension.062.v3": {
    "planningId": "expand.reasoning.062",
    "skillId": "reasoning.data_sufficiency",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sufficiency"
  },
  "kinetic.reasoning.extension.063.v3": {
    "planningId": "expand.reasoning.063",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.064.v3": {
    "planningId": "expand.reasoning.064",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.065.v3": {
    "planningId": "expand.reasoning.065",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.066.v3": {
    "planningId": "expand.reasoning.066",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.067.v3": {
    "planningId": "expand.reasoning.067",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.068.v3": {
    "planningId": "expand.reasoning.068",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.069.v3": {
    "planningId": "expand.reasoning.069",
    "skillId": "reasoning.puzzles",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.070.v3": {
    "planningId": "expand.reasoning.070",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.071.v3": {
    "planningId": "expand.reasoning.071",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.072.v3": {
    "planningId": "expand.reasoning.072",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.073.v3": {
    "planningId": "expand.reasoning.073",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.074.v3": {
    "planningId": "expand.reasoning.074",
    "skillId": "reasoning.series",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.075.v3": {
    "planningId": "expand.reasoning.075",
    "skillId": "reasoning.analogies",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.076.v3": {
    "planningId": "expand.reasoning.076",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.077.v3": {
    "planningId": "expand.reasoning.077",
    "skillId": "reasoning.coding_decoding",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sequence"
  },
  "kinetic.reasoning.extension.078.v3": {
    "planningId": "expand.reasoning.078",
    "skillId": "reasoning.direction_sense",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.079.v3": {
    "planningId": "expand.reasoning.079",
    "skillId": "reasoning.direction_sense",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.080.v3": {
    "planningId": "expand.reasoning.080",
    "skillId": "reasoning.blood_relations",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.081.v3": {
    "planningId": "expand.reasoning.081",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.082.v3": {
    "planningId": "expand.reasoning.082",
    "skillId": "reasoning.ordering_ranking",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.083.v3": {
    "planningId": "expand.reasoning.083",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.084.v3": {
    "planningId": "expand.reasoning.084",
    "skillId": "reasoning.seating_arrangements",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.085.v3": {
    "planningId": "expand.reasoning.085",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.086.v3": {
    "planningId": "expand.reasoning.086",
    "skillId": "reasoning.constraint_satisfaction",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.087.v3": {
    "planningId": "expand.reasoning.087",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "deduction"
  },
  "kinetic.reasoning.extension.088.v3": {
    "planningId": "expand.reasoning.088",
    "skillId": "reasoning.syllogisms",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "deduction"
  },
  "kinetic.reasoning.extension.089.v3": {
    "planningId": "expand.reasoning.089",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.090.v3": {
    "planningId": "expand.reasoning.090",
    "skillId": "reasoning.deductive_elimination",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.091.v3": {
    "planningId": "expand.reasoning.091",
    "skillId": "reasoning.data_sufficiency",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "sufficiency"
  },
  "kinetic.reasoning.extension.092.v3": {
    "planningId": "expand.reasoning.092",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.093.v3": {
    "planningId": "expand.reasoning.093",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.094.v3": {
    "planningId": "expand.reasoning.094",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.095.v3": {
    "planningId": "expand.reasoning.095",
    "skillId": "reasoning.clocks_calendars",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "calculation"
  },
  "kinetic.reasoning.extension.096.v3": {
    "planningId": "expand.reasoning.096",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.097.v3": {
    "planningId": "expand.reasoning.097",
    "skillId": "reasoning.visual_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "relationship"
  },
  "kinetic.reasoning.extension.098.v3": {
    "planningId": "expand.reasoning.098",
    "skillId": "reasoning.puzzles",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "constraint"
  },
  "kinetic.reasoning.extension.099.v3": {
    "planningId": "expand.reasoning.099",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.reasoning.extension.100.v3": {
    "planningId": "expand.reasoning.100",
    "skillId": "reasoning.analytical_reasoning",
    "version": "1.0.0",
    "domain": "reasoning",
    "mode": "evidence"
  },
  "kinetic.verbal.002.v2": {
    "planningId": "plan.verbal.002",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.003.v2": {
    "planningId": "plan.verbal.003",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.004.v2": {
    "planningId": "plan.verbal.004",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.005.v2": {
    "planningId": "plan.verbal.005",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.006.v2": {
    "planningId": "plan.verbal.006",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.007.v2": {
    "planningId": "plan.verbal.007",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.008.v2": {
    "planningId": "plan.verbal.008",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.009.v2": {
    "planningId": "plan.verbal.009",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.010.v2": {
    "planningId": "plan.verbal.010",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.011.v2": {
    "planningId": "plan.verbal.011",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.012.v2": {
    "planningId": "plan.verbal.012",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.013.v2": {
    "planningId": "plan.verbal.013",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.014.v2": {
    "planningId": "plan.verbal.014",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.015.v2": {
    "planningId": "plan.verbal.015",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.016.v2": {
    "planningId": "plan.verbal.016",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.018.v2": {
    "planningId": "plan.verbal.018",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.019.v2": {
    "planningId": "plan.verbal.019",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.020.v2": {
    "planningId": "plan.verbal.020",
    "skillId": "verbal.business_communication",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "communication"
  },
  "kinetic.verbal.extension.021.v3": {
    "planningId": "expand.verbal.021",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.022.v3": {
    "planningId": "expand.verbal.022",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.023.v3": {
    "planningId": "expand.verbal.023",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.024.v3": {
    "planningId": "expand.verbal.024",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.025.v3": {
    "planningId": "expand.verbal.025",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.026.v3": {
    "planningId": "expand.verbal.026",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.027.v3": {
    "planningId": "expand.verbal.027",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.028.v3": {
    "planningId": "expand.verbal.028",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.029.v3": {
    "planningId": "expand.verbal.029",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.030.v3": {
    "planningId": "expand.verbal.030",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.031.v3": {
    "planningId": "expand.verbal.031",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.032.v3": {
    "planningId": "expand.verbal.032",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.033.v3": {
    "planningId": "expand.verbal.033",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.034.v3": {
    "planningId": "expand.verbal.034",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.035.v3": {
    "planningId": "expand.verbal.035",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.036.v3": {
    "planningId": "expand.verbal.036",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.037.v3": {
    "planningId": "expand.verbal.037",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.038.v3": {
    "planningId": "expand.verbal.038",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.039.v3": {
    "planningId": "expand.verbal.039",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.040.v3": {
    "planningId": "expand.verbal.040",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.041.v3": {
    "planningId": "expand.verbal.041",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.042.v3": {
    "planningId": "expand.verbal.042",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.043.v3": {
    "planningId": "expand.verbal.043",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.044.v3": {
    "planningId": "expand.verbal.044",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.045.v3": {
    "planningId": "expand.verbal.045",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.046.v3": {
    "planningId": "expand.verbal.046",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.047.v3": {
    "planningId": "expand.verbal.047",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.048.v3": {
    "planningId": "expand.verbal.048",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.049.v3": {
    "planningId": "expand.verbal.049",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.050.v3": {
    "planningId": "expand.verbal.050",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.051.v3": {
    "planningId": "expand.verbal.051",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.052.v3": {
    "planningId": "expand.verbal.052",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.053.v3": {
    "planningId": "expand.verbal.053",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.054.v3": {
    "planningId": "expand.verbal.054",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.055.v3": {
    "planningId": "expand.verbal.055",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.056.v3": {
    "planningId": "expand.verbal.056",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.057.v3": {
    "planningId": "expand.verbal.057",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.058.v3": {
    "planningId": "expand.verbal.058",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.059.v3": {
    "planningId": "expand.verbal.059",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.060.v3": {
    "planningId": "expand.verbal.060",
    "skillId": "verbal.verbal_reasoning",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.061.v3": {
    "planningId": "expand.verbal.061",
    "skillId": "verbal.para_jumbles",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "coherence"
  },
  "kinetic.verbal.extension.062.v3": {
    "planningId": "expand.verbal.062",
    "skillId": "verbal.para_jumbles",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "coherence"
  },
  "kinetic.verbal.extension.063.v3": {
    "planningId": "expand.verbal.063",
    "skillId": "verbal.business_communication",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "communication"
  },
  "kinetic.verbal.extension.064.v3": {
    "planningId": "expand.verbal.064",
    "skillId": "verbal.email_etiquette",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "communication"
  },
  "kinetic.verbal.extension.065.v3": {
    "planningId": "expand.verbal.065",
    "skillId": "verbal.business_communication",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "communication"
  },
  "kinetic.verbal.extension.066.v3": {
    "planningId": "expand.verbal.066",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.067.v3": {
    "planningId": "expand.verbal.067",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.068.v3": {
    "planningId": "expand.verbal.068",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.069.v3": {
    "planningId": "expand.verbal.069",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.070.v3": {
    "planningId": "expand.verbal.070",
    "skillId": "verbal.grammar",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.071.v3": {
    "planningId": "expand.verbal.071",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.072.v3": {
    "planningId": "expand.verbal.072",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.073.v3": {
    "planningId": "expand.verbal.073",
    "skillId": "verbal.sentence_correction",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "grammar"
  },
  "kinetic.verbal.extension.074.v3": {
    "planningId": "expand.verbal.074",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.075.v3": {
    "planningId": "expand.verbal.075",
    "skillId": "verbal.vocabulary",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "meaning"
  },
  "kinetic.verbal.extension.076.v3": {
    "planningId": "expand.verbal.076",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.077.v3": {
    "planningId": "expand.verbal.077",
    "skillId": "verbal.reading_comprehension",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.078.v3": {
    "planningId": "expand.verbal.078",
    "skillId": "verbal.verbal_reasoning",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "evidence"
  },
  "kinetic.verbal.extension.079.v3": {
    "planningId": "expand.verbal.079",
    "skillId": "verbal.para_jumbles",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "coherence"
  },
  "kinetic.verbal.extension.080.v3": {
    "planningId": "expand.verbal.080",
    "skillId": "verbal.email_etiquette",
    "version": "1.0.0",
    "domain": "verbal",
    "mode": "communication"
  }
};
export function eliminationBindingFor(slug:string):EliminationBinding|undefined{return Object.prototype.hasOwnProperty.call(eliminationBindings,slug)?eliminationBindings[slug]:undefined}
