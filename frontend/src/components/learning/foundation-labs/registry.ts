import type {Demo} from "./contracts";
import {goldenLabs,goldenBindings} from "./goldenLabs";
import {programmingLabs,programmingBindings} from "./programmingLabs";
import {dsaStoryLabs,dsaStoryBindings} from "./dsaStoryLabs";
import {placementStoryLabs,placementStoryBindings} from "./placementStoryLabs";
import {coreCsStoryLabs,coreCsStoryBindings} from "./coreCsStoryLabs";
import {curriculumDepthLabs,curriculumDepthBindings} from "./curriculumDepthLabs";
import {applicationDepthLabs,applicationDepthBindings} from "./applicationDepthLabs";
import {variables} from "./variables";
import {branching} from "./branching";
import {loops} from "./loops";
import {arrays} from "./arrays";
import {functions} from "./functions";
import {percentages} from "./percentages";
import {binarySearch} from "./binarySearch";
import {prefixSums} from "./prefixSums";
import {linearSearch} from "./linearSearch";
import {bubbleSort} from "./bubbleSort";
import {stackQueue} from "./stackQueue";
import {recursion} from "./recursion";
import {hashing} from "./hashing";
import {crossSubjectLabs} from "./crossSubject";
import {beginnerDecisionLabs} from "./beginnerDecisions";
import {beginnerLoopLabs} from "./beginnerLoops";
import {beginnerCollectionLabs} from "./beginnerCollections";
import {ctReasoningLabs} from "./ctReasoning";
import {pseudocodeLabs} from "./pseudocodeLabs";
import {cMemoryLabs} from "./cMemoryLabs";
import {pythonObjectLabs} from "./pythonObjectLabs";
import {patternClosureLabs,patternClosureBindings} from "./patternClosureLabs";
import {morePatternLabs,morePatternBindings} from "./patternClosureLabsMore";
export const demos:Readonly<Record<string,Demo>>=Object.fromEntries([variables,branching,loops,arrays,functions,percentages,binarySearch,prefixSums,linearSearch,bubbleSort,stackQueue,recursion,hashing,...crossSubjectLabs,...beginnerDecisionLabs,...beginnerLoopLabs,...beginnerCollectionLabs,...ctReasoningLabs,...pseudocodeLabs,...cMemoryLabs,...pythonObjectLabs,...patternClosureLabs,...morePatternLabs,...goldenLabs,...programmingLabs,...dsaStoryLabs,...placementStoryLabs,...coreCsStoryLabs,...curriculumDepthLabs,...applicationDepthLabs].map(d=>[d.id,d]));
// The static Java journey reuses the existing Golden loop model; this is an
// exact lesson identity, not a title-based fallback or a second registry.
const javaJourneyBindings:Readonly<Record<string,string>>={
 "java-05-loops":"golden-exclusive-loop",
 // The authored Java Arrays lesson reuses the existing cross-language array
 // model; the code panel still renders the selected Java implementation.
 "java-06-arrays":"arrays",
};
// Explicit authored identity; never infer from a title, which can describe another skill.
const bySlug:Readonly<Record<string,string>>={
 ...patternClosureBindings,
 ...morePatternBindings,
 ...goldenBindings,
 ...javaJourneyBindings,
 "c.fundamentals.intro.01":"variables","c_fundamentals_01":"variables",
 "c.control_flow.if_else.01":"branching","python.control_flow.if_else.01":"branching",
 "c.loops.for.02":"loops","c.arrays.declaration.02":"arrays","python.collections.lists.01":"arrays",
 "c.functions.intro.02":"functions","cpp.functions.intro.01":"functions",
 "quant_percentages":"percentages","quant_percentages_01":"percentages",
 "dsa_binary_search_01":"binary-search",
 "dsa.binary_search.01":"binary-search",
 "aptitude.percentage.successive.01":"percentages",
 "searching_basics":"linear-search",
 "sorting_basics":"bubble-sort","arrays_basics":"arrays",
 "stacks_queues":"stack-queue","recursion_basics":"recursion","hashing_basics":"hashing",
 "dsa_sorting_basics_01":"bubble-sort",
 "kinetic.beginner.expressions.07.v1":"beginner-boolean-gate",
 "kinetic.beginner.branching.01.v1":"beginner-single-if",
 "kinetic.beginner.branching.07.v1":"beginner-boundary",
 "kinetic.beginner.loops.02.v1":"beginner-loop-lifecycle",
 "kinetic.beginner.loops.15.v1":"beginner-accumulator",
 "kinetic.beginner.loops.18.v1":"beginner-nested-visits",
 "kinetic.beginner.loops.19.v1":"beginner-dependent-pairs",
 "kinetic.beginner.functions.03.v1":"beginner-parameter-binding",
 "kinetic.beginner.functions.07.v1":"beginner-function-stack",
 "kinetic.beginner.collections.04.v1":"beginner-indexed-write",
 "kinetic.beginner.collections.07.v1":"beginner-shift-insert",
 "kinetic.beginner.collections.08.v1":"linear-search",
 "kinetic.beginner.collections.15.v1":"beginner-matrix-order",
 "kinetic.beginner.collections.20.v1":"hashing",
 "kinetic.beginner.debugging.12.v1":"beginner-operation-growth",
 "kinetic.ct.construct.06.v2":"ct-shipping-rule",
 "kinetic.ct.recognize.06.v2":"ct-monotone-capacity",
 "kinetic.ct.recognize.08.v2":"ct-connectivity",
 "kinetic.pseudo.expressions.06.v2":"pseudo-assignment-order",
 "kinetic.pseudo.iteration.08.v2":"pseudo-output-order",
 "kinetic.pseudo.bits.01.v2":"pseudo-bit-mask",
 "kinetic.pseudo.calls.09.v2":"pseudo-recursive-output",
 "kinetic.c.027.v2":"c-pointer-write",
 "kinetic.c.031.v2":"c-double-pointer",
 "kinetic.c.041.v2":"c-realloc-path",
 "kinetic.c.054.v2":"c-queue-wrap",
 "kinetic.python.nested-list-init.v2":"python-nested-alias",
 "kinetic.python.yield-state.v2":"python-generator-resume",
 "kinetic.c.arrays.04.v2":"beginner-shift-insert",
 "kinetic.quant.016.v1":"weighted-mean","kinetic.os.005.v1":"fcfs","kinetic.os.022.v1":"fifo-pages",
 "kinetic.cn.008.v1":"cidr-subnet","kinetic.sql.004.v1":"sql-null","kinetic.sql.008.v1":"sql-having",
 "kinetic.git_se.002.v1":"git-staging","kinetic.verbal.001.v1":"subject-agreement","kinetic.dsa.007.v1":"difference-array",
 "kinetic.dsa.prereq.31.v2":"stack-queue",
 ...programmingBindings,
 ...dsaStoryBindings,
 ...placementStoryBindings,
 ...coreCsStoryBindings,
 ...curriculumDepthBindings,
 ...applicationDepthBindings,
};
export const demoForLesson=(slug:string):Demo|undefined=>Object.prototype.hasOwnProperty.call(bySlug,slug)?demos[bySlug[slug]]:undefined;
