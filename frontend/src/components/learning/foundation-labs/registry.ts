import type {Demo} from "./contracts";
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
export const demos:Readonly<Record<string,Demo>>=Object.fromEntries([variables,branching,loops,arrays,functions,percentages,binarySearch,prefixSums,linearSearch,bubbleSort,stackQueue,recursion,hashing].map(d=>[d.id,d]));
// Explicit authored identity; never infer from a title, which can describe another skill.
const bySlug:Readonly<Record<string,string>>={
 "c.fundamentals.intro.01":"variables","c_fundamentals_01":"variables",
 "c.control_flow.if_else.01":"branching","python.control_flow.if_else.01":"branching",
 "c.loops.for.02":"loops","c.arrays.declaration.02":"arrays","python.collections.lists.01":"arrays",
 "c.functions.intro.02":"functions","cpp.functions.intro.01":"functions",
 "quant_percentages":"percentages","quant_percentages_01":"percentages",
 "dsa_binary_search_01":"binary-search",
 "searching_basics":"linear-search",
 "sorting_basics":"bubble-sort","arrays_basics":"arrays",
 "stacks_queues":"stack-queue","recursion_basics":"recursion","hashing_basics":"hashing",
};
export const demoForLesson=(slug:string):Demo|undefined=>Object.prototype.hasOwnProperty.call(bySlug,slug)?demos[bySlug[slug]]:undefined;
