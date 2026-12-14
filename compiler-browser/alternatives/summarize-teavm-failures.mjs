// Read existing reports; no rebuild or browser required.
import {readFileSync} from "node:fs";
import assert from "node:assert/strict";
if(!process.argv[2])throw Error("Usage: node summarize-teavm-failures.mjs REPORT.json");
const report=JSON.parse(readFileSync(process.argv[2],"utf8"));
assert.ok(Array.isArray(report.evidence));
const failed=report.evidence.filter(e=>!e.pass);
const groups=new Map();
for(const e of failed){
 const last=e.phases?.at(-1)?.name??null;
 const key=JSON.stringify([e.type??null,last,e.message??e.error??null,e.stack??null,e.diagnostics??null]);
 const old=groups.get(key)||{type:e.type,lastPhase:last,message:e.message,error:e.error,stack:e.stack,diagnostics:e.diagnostics,fixtures:[]};
 old.fixtures.push(e.case);groups.set(key,old);
}
console.log(JSON.stringify({complete:report.complete,backend:report.backend,passed:report.evidence.length-failed.length,failed:failed.length,groups:[...groups.values()]},null,2));
