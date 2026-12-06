import {describe,it,expect} from "vitest";
import {weightedMean,fcfs,fifoPages,subnet,sqlNull,sqlHaving,staging,agreement,difference} from "./crossSubject";
import {demoForLesson} from "./registry";
import type {Demo} from "./contracts";
const output=(d:Demo,v:Record<string,number>)=>{const frames=d.trace(v);return frames[frames.length-1]?.output;};
describe("Cross-subject deterministic laboratories",()=>{
 it("binds each staged lesson identity",()=>{
  const pairs=[["quant.016",weightedMean],["os.005",fcfs],["os.022",fifoPages],["cn.008",subnet],["sql.004",sqlNull],["sql.008",sqlHaving],["git_se.002",staging],["verbal.001",agreement],["dsa.007",difference]] as const;
  for(const [slug,lab] of pairs)expect(demoForLesson("kinetic."+slug+".v1")).toBe(lab);
 });
 it("weighted mean respects group size",()=>{
  for(let a=1;a<=20;a++)for(let b=1;b<=20;b++)expect(Number(output(weightedMean,{a,b,x:60,y:75}))).toBeCloseTo((a*60+b*75)/(a+b),3);
 });
 it("FCFS calculates waiting time independent of final burst",()=>{
  for(let p1=1;p1<=10;p1++)for(let p2=1;p2<=10;p2++)for(let p3=1;p3<=10;p3++)expect(Number(output(fcfs,{p1,p2,p3}))).toBeCloseTo((2*p1+p2)/3,3);
 });
 it("FIFO counts page faults without reordering hits",()=>{
  for(let capacity=1;capacity<=4;capacity++)for(let last=1;last<=5;last++){
   const pages=new Map<number,number>();let faults=0;
   [1,2,3,1,last].forEach((v,i)=>{if(pages.has(v))return;faults++;if(pages.size===capacity){const oldest=[...pages].sort((a,b)=>a[1]-b[1])[0][0];pages.delete(oldest)}pages.set(v,i)});
   expect(output(fifoPages,{capacity,last})).toBe(String(faults));
  }
 });
 it("CIDR counts conventional usable IPv4 hosts",()=>{
  for(let prefix=24;prefix<=30;prefix++)for(let host=0;host<256;host++)expect(output(subnet,{prefix,host})).toBe(String(2**(32-prefix)-2));
 });
 it("WHERE excludes NULL and uses strict comparison",()=>{
  for(let threshold=0;threshold<=100;threshold++)for(let score=0;score<=100;score+=10){
   const ids=[...(80>threshold?[1]:[]),...(score>threshold?[3]:[])];
   expect(output(sqlNull,{threshold,score})).toBe(ids.join(",")||"empty");
  }
 });
 it("HAVING filters aggregate totals",()=>{
  for(let threshold=0;threshold<=60;threshold++)for(let a=0;a<=40;a+=5)expect(output(sqlHaving,{threshold,a})).toBe([...(10+a>threshold?["A"]:[]),...(12>threshold?["B"]:[])].join(",")||"empty");
 });
 it("git commit uses staged content",()=>{
  for(let before=1;before<=9;before++)for(let after=1;after<=9;after++)for(let restage=0;restage<=1;restage++)expect(output(staging,{before,after,restage})).toBe(String(restage?after:before));
 });
 it("verb follows head noun",()=>{
  for(let plural=0;plural<=1;plural++)for(let modifier=0;modifier<=1;modifier++)expect(output(agreement,{plural,modifier})).toBe(plural?"are":"is");
 });
 it("difference reconstruction matches naive inclusive range additions",()=>{
  for(let l=0;l<5;l++)for(let r=0;r<5;r++)for(let x=-5;x<=5;x++)expect(output(difference,{l,r,x})).toBe(Array.from({length:5},(_,i)=>i>=Math.min(l,r)&&i<=Math.max(l,r)?x:0).join(","));
 });
});
