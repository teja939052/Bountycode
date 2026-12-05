import {describe,it,expect} from "vitest";
import {scheduleCpu} from "./cpuScheduling";
describe("CPU scheduling",()=>{
 const input=[{id:"A",arrival:0,burst:5},{id:"B",arrival:1,burst:3},{id:"C",arrival:2,burst:1}];
 it("runs FCFS by arrival",()=>{const r=scheduleCpu(input,"fcfs");expect(r.slices.map(s=>s.id)).toEqual(["A","B","C"]);expect(r.results.map(p=>p.waiting)).toEqual([0,4,6]);});
 it("selects shortest ready job non-preemptively",()=>{expect(scheduleCpu(input,"sjf").slices.map(s=>s.id)).toEqual(["A","C","B"]);});
 it("admits arrivals before requeueing a RR process",()=>{const r=scheduleCpu(input,"rr",2);expect(r.slices.map(s=>s.id)).toEqual(["A","B","C","A","B","A"]);expect(r.results.map(p=>p.completion)).toEqual([9,8,5]);});
 it("includes CPU idle periods",()=>{expect(scheduleCpu([{id:"A",arrival:3,burst:1}],"fcfs").slices[0]).toEqual({id:null,start:0,end:3});});
 it("rejects invalid quantum and burst",()=>{expect(()=>scheduleCpu(input,"rr",0)).toThrow();expect(()=>scheduleCpu([{id:"A",arrival:0,burst:0}],"fcfs")).toThrow();});
});
