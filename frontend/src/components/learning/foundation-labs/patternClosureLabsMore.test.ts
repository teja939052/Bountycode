import {describe,it,expect} from "vitest";
import {morePatternLabs,morePatternBindings,remainderPairs,balancePrefix,distinctWindows,blockedPaths,descendingSearch,integerRoot,subsetPartition,weightedPrefix} from "./patternClosureLabsMore";
import {demoForLesson} from "./registry";
import {initialValues,type Demo} from "./contracts";
const last=(d:Demo,v:Record<string,number>)=>d.trace(v).at(-1)?.output;
const ranges=(a:number[])=>a.flatMap((_,i)=>a.slice(i).map((_,j)=>a.slice(i,i+j+1)));
describe("eight additional DSA concept labs",()=>{
 it("binds exact lesson identities",()=>{expect(Object.keys(morePatternBindings)).toHaveLength(8);for(const [slug,id] of Object.entries(morePatternBindings))expect(demoForLesson(slug)?.id).toBe(id);for(const d of morePatternLabs)expect(d.trace(initialValues(d)).length).toBeGreaterThan(1);});
 it("counts divisible signed ranges",()=>{for(let k=2;k<=6;k++)for(let middle=-5;middle<=5;middle++)expect(last(remainderPairs,{k,middle})).toBe(String(ranges([4,2,middle,3,-1]).filter(a=>a.reduce((s,x)=>s+x,0)%k===0).length));});
 it("matches exhaustive balanced ranges",()=>{for(let first=0;first<=1;first++)for(let end=0;end<=1;end++)expect(last(balancePrefix,{first,last:end})).toBe(String(Math.max(0,...ranges([first,1,0,1,0,end]).filter(a=>a.reduce((s,x)=>s+x,0)*2===a.length).map(a=>a.length))));});
 it("matches sets for every window",()=>{for(let k=1;k<=5;k++)for(let middle=1;middle<=3;middle++)expect(last(distinctWindows,{k,middle})).toBe(ranges([1,2,middle,3,2]).filter(a=>a.length===k).map(a=>new Set(a).size).join(" "));});
 it("matches recursive grid enumeration",()=>{for(let start=0;start<=1;start++)for(let center=0;center<=1;center++){const g=[start,0,0,0,center,0,0,0,0];function ways(r:number,c:number):number{if(r>=3||c>=3||g[r*3+c])return 0;if(r===2&&c===2)return 1;return ways(r+1,c)+ways(r,c+1);}expect(last(blockedPaths,{start,center})).toBe(String(ways(0,0)));}});
 it("checks every descending target",()=>{for(let target=0;target<=10;target++)expect(last(descendingSearch,{target})).toBe(String([9,7,4,2,1].indexOf(target)));});
 it("matches floor square root",()=>{for(let x=0;x<=100;x++)expect(last(integerRoot,{x})).toBe(String(Math.floor(Math.sqrt(x))));});
 it("matches exhaustive subsets",()=>{for(let third=1;third<=9;third++){const a=[1,5,third,5],t=a.reduce((s,x)=>s+x,0);let yes=false;for(let mask=0;mask<16;mask++){let n=0;for(let i=0;i<4;i++)if(mask&(1<<i))n+=a[i];if(n*2===t)yes=true;}expect(last(subsetPartition,{third})).toBe(yes?"1":"0");}});
 it("matches direct weighted sums",()=>{for(let left=0;left<=3;left++)for(let right=0;right<=4;right++){const l=Math.min(left,right),r=Math.max(left,right);expect(last(weightedPrefix,{left,right})).toBe(String([2,3,4,5].slice(l,r).reduce((s,x,i)=>s+(i+1)*x,0)));}});
});
