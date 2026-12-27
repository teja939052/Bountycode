import {describe,it,expect} from "vitest";
import {gitWorkflowLabs,gitWorkflowBindings} from "./gitWorkflowLabs";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
const out=(id:string,v:Record<string,number>)=>{const f=gitWorkflowLabs.find(d=>d.id==="git-workflow-"+id)!.trace(v);return f[f.length-1].output};
describe("Git and software-engineering learning models",()=>{
 it("binds 28 exact lessons",()=>{expect(Object.keys(gitWorkflowBindings)).toHaveLength(28);expect(new Set(gitWorkflowLabs.map(d=>d.id)).size).toBe(28);for(const [slug,id] of Object.entries(gitWorkflowBindings))expect(demoForLesson(slug)?.id).toBe(id)});
 it("handles bounded inputs",()=>{for(const d of gitWorkflowLabs){const walk=(i:number,v:Record<string,number>)=>{if(i===d.controls.length){const f=d.trace(v);expect(f.length).toBeGreaterThan(2);expect(f[f.length-1].output).toBeDefined();return}const c=d.controls[i];for(const x of new Set([c.min,c.initial,c.max]))walk(i+1,{...v,[c.key]:x})};walk(0,initialValues(d))}});
 it("checks staged and unstaged state, bisect and merge boundaries",()=>{expect(out("working-diff",{index:2,work:2})).toBe("empty");expect(out("staged-diff",{head:1,index:2,work:3})).toBe("1→2");for(let bad=1;bad<=16;bad++)expect(out("bisect",{bad})).toBe(String(bad));expect(out("fast-forward",{option:1})).toBe("rejected");expect(out("tag",{release:2,advance:5})).toBe("2")});
 it("checks modeled test failures and recovery",()=>{expect(out("boundary-test",{low:4,width:5,option:1})).toBe("1");expect(out("fake",{id:2,query:3})).toBe("missing");expect(out("contract",{option:0})).toBe("fail");expect(out("migration",{rows:4,option:1})).toBe("fail");expect(out("rollback",{balance:20,amount:5,option:1})).toBe("20,10");expect(out("flaky",{ready:6,sleep:4,option:1})).toBe("pass");expect(out("flaky",{ready:6,sleep:4,option:0})).toBe("fail")});
});
