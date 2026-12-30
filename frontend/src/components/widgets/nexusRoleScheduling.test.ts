import {describe,it,expect} from "vitest";
import {scheduleCpu} from "./cpuScheduling";
describe("NEXUS late arrivals: actual scheduler fixtures",()=>{
 it("matches the lesson's public trace and metrics",()=>{
 const r=scheduleCpu([{id:"A",arrival:2,burst:3},{id:"B",arrival:3,burst:2},{id:"C",arrival:9,burst:1}],"fcfs");
 expect(r.slices).toEqual([{id:null,start:0,end:2},{id:"A",start:2,end:5},{id:"B",start:5,end:7},{id:null,start:7,end:9},{id:"C",start:9,end:10}]);
 expect(r.results.map(p=>[p.completion,p.waiting,p.turnaround])).toEqual([[5,0,3],[7,2,4],[10,0,1]]);
 });
 it("matches stable tie and idle transfer",()=>{
 const r=scheduleCpu([{id:"X",arrival:1,burst:2},{id:"Y",arrival:6,burst:1},{id:"Z",arrival:6,burst:3}],"fcfs");
 expect(r.slices.map(s=>[s.id,s.start,s.end])).toEqual([[null,0,1],["X",1,3],[null,3,6],["Y",6,7],["Z",7,10]]);
 });
});
