import {describe,it,expect} from "vitest";
import {dsaStoryLabs,dsaStoryBindings} from "./dsaStoryLabs";
import {demoForLesson} from "./registry";
const oracle=(id:string,v:Record<string,number>):string=>{
 switch(id){
 case "story-array-traversal":return String(v.a+v.b+v.d+2*v.extra);
 case "story-prefix-range":return String([2,5,v.middle,4].slice(Math.min(v.left,v.right),Math.max(v.left,v.right)+1).reduce((s,x)=>s+x,0));
 case "story-hash-frequency":return String([4,1,4,2,4,...(v.extra?[4]:[])].filter(x=>x===v.target).length);
 case "story-factorial":return String(Array.from({length:v.n},(_,i)=>i+1).reduce((a,b)=>a*b,1));
 case "story-tree-inorder":return [v.left,v.root,v.right].join(" ");
 case "story-graph-bfs":return String(v.isolated?-1:v.direct?1:2);
 case "story-fib-memo":{const rec=(n:number):number=>n<2?n:rec(n-1)+rec(n-2);return String(rec(v.n));}
 case "story-greedy-intervals":{const a=[[0,v.longEnd],[0,2],...(v.omit?[]:[[2,3]]),[3,5]];let best=0;for(let mask=0;mask<2**a.length;mask++){const s=a.filter((_,i)=>mask>>i&1).sort((x,y)=>x[0]-y[0]);if(s.every((x,i)=>!i||s[i-1][1]<=x[0]))best=Math.max(best,s.length);}return String(best);}
 default:throw Error("Missing oracle");
 }
};
describe("DSA story models",()=>{
 it("binds every lesson and checks the reference output",()=>{
  for(const [slug,id] of Object.entries(dsaStoryBindings))expect(demoForLesson(slug)?.id).toBe(id);
  expect(dsaStoryLabs.map(d=>d.trace(Object.fromEntries(d.controls.map(c=>[c.key,c.initial]))).at(-1)?.output)).toEqual(["8","4","3","24","2 5 8","2","8","3"]);
 });
 it("checks all combinations of default and endpoint controls against an independent oracle",()=>{
  for(const d of dsaStoryLabs){
   let cases:Record<string,number>[]=[{}];
   for(const c of d.controls)cases=cases.flatMap(v=>[...new Set([c.min,c.initial,c.max])].map(n=>({...v,[c.key]:n})));
   for(const v of cases){const snapshot={...v};const frames=d.trace(v);expect(frames.at(-1)?.output,d.id).toBe(oracle(d.id,v));expect(frames).toEqual(d.trace(v));expect(frames.length).toBeLessThan(100);expect(v).toEqual(snapshot);}
  }
 });
});
