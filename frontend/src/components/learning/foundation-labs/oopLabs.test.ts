import {describe,it,expect} from "vitest";
import {oopLabs,oopBindings,javaAccessible} from "./oopLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(id:string,v:Record<string,number>)=>{const f=oopLabs.find(d=>d.id==="oop-"+id)!.trace(v);return f[f.length-1].output};
describe("OOP reusable learning models",()=>{
 it("binds 35 exact lesson identities",()=>{expect(Object.keys(oopBindings)).toHaveLength(35);expect(new Set(oopLabs.map(d=>d.id)).size).toBe(35);for(const [slug,id] of Object.entries(oopBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles all boundary combinations",()=>{for(const d of oopLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(1);expect(f[f.length-1].output).toBeDefined();return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("distinguishes object state and defensive copying",()=>{expect(out("state-instance",{first:4,second:7,delta:3,option:1})).toBe("4,10");expect(out("state-static",{first:4,delta:3,option:1})).toBe("7");expect(out("encapsulation-copy",{old:4,next:9,option:0})).toBe("9");expect(out("encapsulation-copy",{old:4,next:9,option:1})).toBe("4");expect(out("encapsulation-invariant",{balance:4,amount:9})).toBe("4")});
 it("checks Java protected receiver restrictions and dispatch",()=>{expect(javaAccessible("protected",false,false,true,false)).toBe(false);expect(javaAccessible("protected",false,false,true,true)).toBe(true);expect(javaAccessible("package",false,false,true,true)).toBe(false);expect(out("dispatch-overload",{option:0})).toBe("show(Animal)");expect(out("dispatch-dynamic",{option:1})).toBe("Dog.sound");expect(out("dispatch-static",{option:0})).toBe("Animal.info");expect(out("dispatch-downcast",{option:0})).toBe("ClassCastException")});
 it("checks behavioral patterns and builder validation",()=>{expect(out("construct-builder",{width:0,height:2})).toBe("rejected");expect(out("pattern-strategy",{price:50,option:1})).toBe("40");expect(out("pattern-observer",{subscribers:3,option:1})).toBe("2");expect(out("pattern-proxy",{option:0})).toBe("denied")});
});
