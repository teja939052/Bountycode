import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source bindings from kinetic_dsa_v4_graph_order.json.
 * Both objects teach Kahn's indegree-zero elimination: the first emits a valid
 * deterministic order, while the second demonstrates that a cycle leaves
 * vertices un-emitted and therefore cannot produce a topological ordering.
 */
export const kahnOrderingLessonId="kinetic.dsa.pattern.graph-order.02.v3" as const;
export const kahnCycleLessonId="kinetic.dsa.pattern.graph-order.04.v3" as const;

const baseFields=[
  {key:"n",label:"Number of vertices",initial:"4",help:"Use 1–12 vertices numbered from 0. Edges must connect existing vertices."},
  {key:"edges",label:"Directed edges",initial:"0:1,0:2,2:3",help:"Enter directed from:to pairs. The queue removes vertices with zero remaining incoming edges."},
];

export const kahnOrderProfile={
  engine:"topo",
  title:"Emit vertices as their indegree reaches zero",
  predictionLabel:"Predict the full emitted order; use NULL for a cycle",
  resultLabel:"Valid topological order",
  fields:baseFields,
} satisfies TeachingCapabilityProfile;

export const kahnCycleProfile={
  engine:"topo",
  title:"Reject a directed graph that still has a cycle",
  predictionLabel:"Can Kahn's queue emit every vertex? Enter yes or no.",
  predictionProjection:"acyclic",
  resultLabel:"All vertices emitted",
  fields:[
    {...baseFields[0],initial:"2"},
    {key:"edges",label:"Directed cycle",initial:"0:1,1:0",help:"A directed cycle keeps both vertices at positive indegree, so neither can enter the initial queue."},
  ],
} satisfies TeachingCapabilityProfile;

export const kahnGraphExperiments:Readonly<Record<typeof kahnOrderingLessonId|typeof kahnCycleLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [kahnOrderingLessonId]:kahnOrderProfile,
  [kahnCycleLessonId]:kahnCycleProfile,
});