import {describe,it,expect} from "vitest";
import {demos,demoForLesson} from "./registry";
import {initialValues,updateControl,LANGUAGES} from "./contracts";
const last=(id:string,v:Record<string,number>)=>demos[id].trace(v).slice(-1)[0].output;
describe("foundation lab traces",()=>{
 it("covers every language and bounded control defaults",()=>{for(const d of Object.values(demos)){const v=initialValues(d);expect(d.trace(v).length).toBeGreaterThan(0);if(d.code)for(const l of LANGUAGES)expect(d.code(v,l).trim()).not.toBe("");for(const c of d.controls){expect(updateControl(d,v,c.key,Infinity)).toEqual(v);expect(updateControl(d,v,c.key,c.max+100)[c.key]).toBe(c.max);}}});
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
