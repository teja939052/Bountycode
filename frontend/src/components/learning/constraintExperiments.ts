import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact authored formative lessons; the canonical bank and release remain server-owned. */
export const constraintExperiments = {
  // extension01.reasoning.023 — two feasible orders; add one clue to eliminate one.
  "kinetic.expansion01.reasoning.023.v1": {
    engine:"orderingUniqueness",title:"Eliminate orders one clue at a time",
    predictionLabel:"Predict how many complete orders survive",resultLabel:"Feasible orders",
    fields:[
      {key:"before",label:"Precedence (earlier:later)",initial:"A:B",help:"A:B means A must come before B, not necessarily immediately. Leave blank to omit."},
      {key:"forbidden",label:"Forbidden slot (person:slot)",initial:"C:2",help:"C:2 means C cannot occupy slot 2. Leave blank to omit."},
      {key:"required",label:"Extra required slot (person:slot)",initial:"",help:"Try C:3 to add a restriction. Leave blank to test whether the first two clues are sufficient."},
    ],
  },
  // extension02.reasoning.018 — x²=9, unique only under a positive integer domain.
  "kinetic.expansion02.reasoning.018.v1": {
    engine:"squareDomainSufficiency",title:"One equation, different integer domains",
    predictionLabel:"Predict all permitted roots as an ordered list, e.g. [2]",resultLabel:"Permitted integer roots",
    fields:[
      {key:"rhs",label:"Right side of x² = n",initial:"9",help:"Use a whole number from −10000 to 10000. Negative values and nonsquares test whether an integer solution exists."},
      {key:"domain",label:"Permitted integer domain",initial:"positive",help:"Choose all, positive, nonnegative, negative or nonpositive. The equation stays the same."},
    ],
  },
  // expand.reasoning.086 — A,B in {1,2}, distinct.
  "kinetic.reasoning.extension.086.v3": {
    engine:"pairAssignments",title:"Count ordered pairs after applying a constraint",
    predictionLabel:"Predict the number of permitted ordered pairs",resultLabel:"Feasible pairs",
    fields:[
      {key:"size",label:"Domain upper bound",initial:"2",help:"Both variables take whole values from 1 through this bound (1–6)."},
      {key:"condition",label:"Relationship between A and B",initial:"distinct",help:"Choose distinct, same or any. Compare which assignments remain."},
    ],
  },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
