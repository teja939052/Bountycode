import {describe,it,expect} from "vitest";
import {closure,dbmsLabs,dbmsBindings} from "./dbmsLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(id:string,v:Record<string,number>)=>{const f=dbmsLabs.find(d=>d.id==="dbms-"+id)!.trace(v);return f[f.length-1].output};
describe("DBMS learning models",()=>{
 it("binds all 30 exact lessons",()=>{expect(Object.keys(dbmsBindings)).toHaveLength(30);expect(new Set(dbmsLabs.map(d=>d.id)).size).toBe(30);for(const [slug,id] of Object.entries(dbmsBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles default and bounded input combinations",()=>{for(const d of dbmsLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(1);expect(f[f.length-1].output).toBeDefined();return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("closure requires all determinant attributes and reaches a fixed point",()=>{const fds=[{left:"AB",right:"C"},{left:"C",right:"D"},{left:"D",right:"A"}];expect(closure("A",fds)).toBe("A");expect(closure("AB",fds)).toBe("ABCD");expect(closure("D",fds)).toBe("AD")});
 it("shows anomaly removal, stale updates and compatible locks",()=>{expect(out("anomaly-spurious",{separate:0})).toBe("2");expect(out("anomaly-spurious",{separate:1})).toBe("0");expect(out("tx-lost",{protected:0})).toBe("13");expect(out("tx-lost",{protected:1})).toBe("15");expect(out("tx-shared",{requested:0})).toBe("grant");expect(out("tx-exclusive",{requested:0})).toBe("wait");expect(out("tx-read-committed",{protected:0})).toBe("10")});
 it("checks recovery and logical implication",()=>{expect(out("recovery-wal",{old:5,delta:3,flushed:0})).toBe("wait");expect(out("recovery-redo",{old:5,delta:3,flushed:0})).toBe("8");expect(out("recovery-undo",{old:5,delta:3,flushed:1})).toBe("5");expect(out("inference-lossless",{enabled:0})).toBe("no");expect(out("inference-lossless",{enabled:1})).toBe("yes")});
});
