import {describe,it,expect} from "vitest";
import {safeSequence,osStateLabs,osStateBindings} from "./osStateLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(id:string,v:Record<string,number>)=>{const f=osStateLabs.find(d=>d.id==="os-state-"+id)!.trace(v);return f[f.length-1].output};
describe("Operating-system state labs",()=>{
 it("binds all 32 exact lessons",()=>{expect(Object.keys(osStateBindings)).toHaveLength(32);expect(new Set(osStateLabs.map(d=>d.id)).size).toBe(32);for(const [slug,id] of Object.entries(osStateBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles all bounded input combinations",()=>{for(const d of osStateLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(2);expect(f[f.length-1].output).toBeDefined();return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("distinguishes blocked, ready, process replacement and preemption",()=>{expect(out("process-blocked",{option:1})).toBe("ready");expect(out("process-exec",{pid:42,option:0})).toBe("A");expect(out("process-preemption",{remaining:6,quantum:3})).toBe("preempted");expect(out("process-preemption",{remaining:3,quantum:3})).toBe("completed")});
 it("checks scheduler choices and safe sequences",()=>{expect(out("schedule-srtf",{burst:8,elapsed:2,new:3})).toBe("B");expect(out("schedule-quantum",{burst:8,q:2,switch:1})).toBe("23");expect(safeSequence(1,[2,1],[4,2])).toEqual([1,0]);expect(safeSequence(0,[2,1],[4,2])).toBeNull();expect(out("deadlock-order",{option:1})).toBe("no cycle")});
 it("checks race, predicate, lock and permit boundaries",()=>{expect(out("sync-atomic",{start:5,option:0})).toBe("6");expect(out("sync-atomic",{start:5,option:1})).toBe("7");expect(out("sync-condition",{option:0})).toBe("wait");expect(out("sync-semaphore",{capacity:2,requests:4})).toBe("2");expect(out("sync-rw",{readers:2,option:1})).toBe("wait");expect(out("sync-rw",{readers:2,option:0})).toBe("grant")});
});
