// Public scene bindings to existing source identities. Release stays server-owned.
const subsetFields = [
  {key:"values",label:"Values by position",initial:"1,2,3",help:"Up to five whole numbers. Repeated values represent distinct positions. Leave blank for the empty set."},
];
const subset = {engine:"subsetTree",title:"Choose, explore and undo",fields:subsetFields};
export const backtrackingExperiments = {
  "kinetic.dsa.pattern.backtracking.01.v3": {
    engine:"decisionTree",title:"Trace a binary decision tree",
    fields:[{key:"depth",label:"Number of binary decisions",initial:"3",help:"Choose 0–5. A complete path records one choice at each level."}],
  },
  "kinetic.dsa.pattern.backtracking.02.v3": subset,
  "kinetic.dsa.pattern.backtracking.03.v3": {...subset,title:"Enumerate subsets by position"},
  "kinetic.dsa.pattern.backtracking.07.v3": {
    engine:"combinationTree",title:"Reuse candidates to reach a target",
    fields:[
      {key:"values",label:"Positive candidates",initial:"2,3,6,7",help:"Up to five distinct positive whole numbers. Each may be reused."},
      {key:"target",label:"Target sum",initial:"7",help:"Choose 0–12. Combinations use nondecreasing candidate order."},
    ],
  },
  "kinetic.dsa.pattern.backtracking.08.v3": {
    engine:"wordTree",title:"Search a grid without reusing a cell",
    fields:[
      {key:"board",label:"Letter board",initial:"AB/CA",help:"A rectangular board up to 3 × 3. Separate rows with /."},
      {key:"word",label:"Word to find",initial:"ABA",help:"One to six characters. Count distinct paths using horizontal and vertical moves."},
    ],
  },
  "kinetic.dsa.pattern.backtracking.09.v3": {
    engine:"queenTree",title:"Place non-attacking queens",
    fields:[{key:"size",label:"Board size",initial:"4",help:"Choose 1–5. Count distinct boards with one queen in each row."}],
  },
} satisfies Record<string,{engine:string;title:string;fields:{key:string;label:string;initial:string;help:string}[]}>;

export type BacktrackingProfile = (typeof backtrackingExperiments)[keyof typeof backtrackingExperiments];
export function backtrackingProfile(lessonId:string) {
  return backtrackingExperiments[lessonId as keyof typeof backtrackingExperiments];
}
