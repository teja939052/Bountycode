import {describe,it,expect} from "vitest";
import {quantClosureLabs,quantClosureBindings} from "./quantClosureLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(n:number,v:Record<string,number>)=>{const d=quantClosureLabs.find(d=>d.id==="quant-closure-"+n)!;const f=d.trace(v);return f[f.length-1].output};
describe("Quantitative closure learning traces",()=>{
 it("binds all 116 exact identities",()=>{expect(Object.keys(quantClosureBindings)).toHaveLength(116);expect(new Set(quantClosureLabs.map(d=>d.id)).size).toBe(116);for(const [slug,id] of Object.entries(quantClosureBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles default and boundary combinations without nonfinite results",()=>{for(const d of quantClosureLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(2);expect(f[f.length-1].output).toBeDefined();for(const frame of f)for(const cell of frame.cells)expect(cell.value).not.toMatch(/NaN|Infinity/);return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("checks new arithmetic scenarios",()=>{expect(out(38,{a:4,b:5})).toBe("0,9");expect(out(42,{n:30})).toBe("7");expect(out(44,{a:6,b:8})).toBe("24");expect(out(50,{p:20,start:50})).toBe("-4");expect(out(70,{inlet:3,outlet:3,capacity:60})).toBe("cannot fill");expect(out(87,{n:4})).toBe("1/4");expect(out(92,{l:3,w:4})).toBe("5");expect(out(94,{a:8,b:12,x:2,y:8})).toBe("66.666667")});
 it("checks signed remainder, fraction and percentage bases",()=>{expect(out(95,{a:3,b:8,m:7})).toBe("2");expect(out(103,{a:2,b:3,d:1,e:4})).toBe("11/12");expect(out(104,{block:27})).toBe("3/11");expect(out(107,{first:20,total:8})).toBe("-10");expect(out(110,{price:80,discount:20,tax:10})).toBe("70.4")});
 it("checks discrete, rate and geometry boundaries",()=>{expect(out(118,{l:10,gap:10,offset:40})).toBe("3/2");expect(out(123,{a:6,b:12})).toBe("4");expect(out(131,{a:1,b:4,d:4})).toBe("1");expect(out(133,{a:2,r:1,n:7})).toBe("14");expect(out(135,{n:7})).toBe("35");expect(out(136,{n:5})).toBe("48");expect(out(139,{onlyA:4,onlyB:5,both:3,neither:8})).toBe("3/5");expect(out(144,{l:5,w:4,h:3})).toBe("94")});
});
