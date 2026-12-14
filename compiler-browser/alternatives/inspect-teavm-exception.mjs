// Offline inspection of the actual generated JS, never executes the bundle.
import {readFileSync} from "node:fs";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [candidate,reportPath]=process.argv.slice(2);
if(!candidate||!reportPath)throw Error("Usage: node inspect-teavm-exception.mjs CANDIDATE_DIR REPORT.json");
const file=resolve(candidate,"compiler.js");
const bytes=readFileSync(file),text=bytes.toString("utf8"),lines=text.split(/\r?\n/);
const manifest=JSON.parse(readFileSync(join(candidate,"probe-inventory.json"),"utf8"));
const digest=createHash("sha256").update(bytes).digest("hex");
assert.equal(manifest.assets.find(e=>e.path==="compiler.js")?.sha256,digest,"Candidate compiler hash mismatch");
const report=JSON.parse(readFileSync(reportPath,"utf8"));
const inventoryDigest=createHash("sha256").update(readFileSync(join(candidate,"probe-inventory.json"))).digest("hex");
assert.equal(report.inventorySha256,inventoryDigest,"Report refers to a different candidate");
const failed=report.evidence.filter(e=>!e.pass), frames=[], seen=new Set();
for(const e of failed){
 for(const m of String(e.stack||"").matchAll(/(?:https?:\/\/[^\s()]+\/)?compiler\.js:(\d+):(\d+)/g)){
  const line=Number(m[1]),column=Number(m[2]),key=line+":"+column;
  if(seen.has(key)||!lines[line-1])continue;
  seen.add(key);
  const offset=column-1,start=Math.max(0,offset-320);
  frames.push({line,column,source:lines[line-1].slice(start,offset+320),offsetInSnippet:offset-start});
  if(frames.length>=30)break;
 }
 if(frames.length>=30)break;
}
const names=new Set();
for(const e of failed){
 const match=String(e.message||"").match(/(?:\b[\w$]+\.)+([\w$]+) is not a function/);
 if(match)names.add(match[1]);
}
const slots=[];
for(const name of names){
 if(!/^[\w$]{1,60}$/.test(name))continue;
 // Search actual generated dispatch/metadata references, including quoted names.
 const patterns=["."+name+"(", "."+name+"=", "."+name+" =", '"'+name+'"', "'"+name+"'"];
 for(const pattern of patterns){
  let start=0,count=0;
  while(count<12){
   const i=text.indexOf(pattern,start);if(i<0)break;
   slots.push({name,pattern,offset:i,source:text.slice(Math.max(0,i-180),i+180)});
   start=i+pattern.length;count++;
  }
 }
}
console.log(JSON.stringify({compilerSha256:digest,buildProfile:manifest.profile||"baseline",failureCount:failed.length,firstFailure:failed[0]&&{case:failed[0].case,message:failed[0].message,stack:failed[0].stack},frames,slots},null,2));
