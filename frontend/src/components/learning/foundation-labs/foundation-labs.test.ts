import {describe,it,expect} from "vitest";
import {demos,demoForLesson} from "./registry";
import {goldenLabs,goldenBindings} from "./goldenLabs";
import {initialValues,updateControl,LANGUAGES} from "./contracts";
const last=(id:string,v:Record<string,number>)=>demos[id].trace(v).slice(-1)[0].output;
describe("foundation lab traces",()=>{
 // Existing authored trace-only labs. Missing code in any other lab is a regression.
 const traceOnly = new Set([
  ...goldenLabs.map(d=>d.id),
  "programming-struct","programming-cpp-map","programming-python-rebind","programming-python-list","programming-python-dict","programming-java-interface","programming-pseudo-trace",
  "story-array-traversal","story-prefix-range","story-hash-frequency","story-factorial","story-tree-inorder","story-graph-bfs","story-fib-memo","story-greedy-intervals",
  "placement-percent","placement-profit","placement-compound","placement-workers","placement-relative-speed","placement-probability","placement-gcd","placement-series","placement-direction","placement-agreement",
  "corecs-select","corecs-foreign-key","corecs-transaction","corecs-fcfs","corecs-paging","corecs-deadlock","corecs-subnet","corecs-http","corecs-route","corecs-unit-test","corecs-ci",
  "depth-dfs","depth-queens","depth-normalization","depth-indexes","depth-averages","depth-family-links",
  "application-min-heap","application-list-reversal","application-dependent-loops","application-having-count","application-null-comparison","application-mixture",
  "weighted-mean", "fcfs", "fifo-pages", "cidr-subnet", "sql-null", "sql-having",
  "git-staging", "subject-agreement", "difference-array", "beginner-operation-growth",
  "ct-shipping-rule", "ct-monotone-capacity", "ct-connectivity",
  "pseudo-assignment-order", "pseudo-output-order", "pseudo-bit-mask", "pseudo-recursive-output",
  "c-pointer-write", "c-double-pointer", "c-realloc-path", "c-queue-wrap",
  "python-nested-alias", "python-generator-resume",
  "stable-zero-compaction", "count-pairs-below", "dutch-flag-regions", "max-flip-window",
  "equilibrium-scan", "kadane-ending", "nonadjacent-choice", "positive-power-two",
  "remainder-pairs", "balance-prefix", "distinct-windows", "blocked-paths",
  "descending-search", "integer-root", "subset-partition", "weighted-prefix",
 ]);
 it("covers authored language examples and bounded controls for every lab",()=>{
  for(const d of Object.values(demos)){
   const v=initialValues(d);
   expect(d.trace(v).length, d.id).toBeGreaterThan(0);
   if(d.code === undefined){
    expect(traceOnly.has(d.id), `${d.id}: missing required code examples`).toBe(true);
   }else{
    expect(typeof d.code, d.id).toBe("function");
    for(const l of LANGUAGES)expect(d.code(v,l).trim(), `${d.id}/${l}`).not.toBe("");
   }
   for(const c of d.controls){
    expect(updateControl(d,v,c.key,Infinity), `${d.id}/${c.key}`).toEqual(v);
    expect(updateControl(d,v,c.key,c.max+100)[c.key], `${d.id}/${c.key}`).toBe(c.max);
    expect(updateControl(d,v,c.key,c.min-100)[c.key], `${d.id}/${c.key}`).toBe(c.min);
   }
  }
 });
 it("keeps copied integer values separate",()=>expect(last("variables",{initial:7,replacement:9})).toBe("7"));
 it("handles the exact branch boundary",()=>expect(last("branching",{score:60,cutoff:60})).toBe("Pass"));
 it("handles zero and nonzero loop sizes",()=>{expect(last("loops",{n:0})).toBe("0");expect(last("loops",{n:10})).toBe("55")});
 it("uses zero-based indices",()=>{expect(last("arrays",{index:0})).toBe("12");expect(last("arrays",{index:4})).toBe("60")});
 it("returns a function value",()=>expect(last("functions",{x:8,y:5})).toBe("13"));
 it("uses changing percentage bases",()=>{expect(last("percentages",{up:20,down:20})).toBe("960");expect(last("percentages",{up:0,down:0})).toBe("1000")});
 it("handles found and missing binary search targets",()=>{expect(last("binary-search",{target:31})).toBe("5");expect(last("binary-search",{target:0})).toBe("-1")});
 it("supports empty ranges and negative entries",()=>{expect(last("prefix-sums",{left:1,right:4})).toBe("10");expect(last("prefix-sums",{left:3,right:3})).toBe("0")});
 it("never guesses a concept from arbitrary titles",()=>{expect(demoForLesson("some binary search title")).toBeUndefined();expect(demoForLesson("c.loops.for.02")?.id).toBe("loops")});
});
