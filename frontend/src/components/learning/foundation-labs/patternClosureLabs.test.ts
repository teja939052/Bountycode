import {describe,it,expect} from "vitest";
import {patternClosureLabs,patternClosureBindings,stableZeroCompaction,countPairsBelow,dutchFlagRegions,maxFlipWindow,equilibriumScan,kadaneEnding,nonAdjacentChoice,boundedPowerOfTwo} from "./patternClosureLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const last=(lab:typeof stableZeroCompaction,v:Record<string,number>)=>lab.trace(v).at(-1)?.output;
function ranges(a:number[]){const r:number[][]=[];for(let i=0;i<a.length;i++)for(let j=i+1;j<=a.length;j++)r.push(a.slice(i,j));return r;}
describe("pattern closure interactive labs",()=>{
 it("binds eight unique exact lesson IDs",()=>{expect(Object.keys(patternClosureBindings)).toHaveLength(8);for(const [slug,id] of Object.entries(patternClosureBindings))expect(demoForLesson(slug)?.id).toBe(id);for(const lab of patternClosureLabs)expect(lab.trace(initialValues(lab)).length).toBeGreaterThan(1);});
 it("preserves nonzero order across 25 inputs",()=>{for(let first=0;first<=4;first++)for(let third=0;third<=4;third++){const a=[first,3,third,2,1];expect(last(stableZeroCompaction,{first,third})).toBe([...a.filter(x=>x!==0),...a.filter(x=>x===0)].join(" "));}});
 it("counts strict pairs using an independent quadratic oracle",()=>{for(let threshold=0;threshold<=16;threshold++){const a=[1,2,4,5,8];let count=0;for(let i=0;i<a.length;i++)for(let j=i+1;j<a.length;j++)if(a[i]+a[j]<threshold)count++;expect(last(countPairsBelow,{threshold})).toBe(String(count));}});
 it("partitions all supported category combinations",()=>{for(let first=0;first<=2;first++)for(let end=0;end<=2;end++)expect(last(dutchFlagRegions,{first,last:end})).toBe([first,0,1,2,end].sort((a,b)=>a-b).join(" "));});
 it("matches exhaustive feasible-window lengths",()=>{for(let budget=0;budget<=6;budget++)for(let middle=0;middle<=1;middle++){const a=[1,0,middle,1,0,1];const best=Math.max(0,...ranges(a).filter(r=>r.filter(x=>x===0).length<=budget).map(r=>r.length));expect(last(maxFlipWindow,{budget,middle})).toBe(String(best));}});
 it("finds the earliest equilibrium by independent side sums",()=>{for(let middle=-5;middle<=9;middle++)for(let tail=-5;tail<=9;tail++){const a=[1,7,middle,6,5,tail];const i=a.findIndex((_,i)=>a.slice(0,i).reduce((s,x)=>s+x,0)===a.slice(i+1).reduce((s,x)=>s+x,0));expect(last(equilibriumScan,{middle,tail})).toBe(String(i));}});
 it("matches exhaustive nonempty subarrays",()=>{for(let first=-6;first<=6;first++)for(let middle=-6;middle<=6;middle++){const a=[first,-2,middle,2,-1];const best=Math.max(...ranges(a).map(r=>r.reduce((s,x)=>s+x,0)));expect(last(kadaneEnding,{first,middle})).toBe(String(best));}});
 it("matches exhaustive nonadjacent subsets",()=>{for(let first=-5;first<=9;first++)for(let third=-5;third<=9;third++){const a=[first,7,third,3,1];let best=0;for(let mask=0;mask<32;mask++){if(mask&(mask<<1))continue;let sum=0;for(let i=0;i<a.length;i++)if(mask&(1<<i))sum+=a[i];best=Math.max(best,sum);}expect(last(nonAdjacentChoice,{first,third})).toBe(String(best));}});
 it("checks each bounded power of two including zero",()=>{for(let x=0;x<=63;x++)expect(last(boundedPowerOfTwo,{x})).toBe([1,2,4,8,16,32].includes(x)?"1":"0");});
});
