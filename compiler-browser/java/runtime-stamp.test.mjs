import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {matchCachedRunner,addNoJshellGuard} from "./runtime-stamp.mjs";
const source='fn runner() {\n    if request.action == Action::Jshell {\n        if request.language != Language::Java {\n        }\n    }\n}\n';
const hash=bytes=>createHash("sha256").update("upstream-ref").update(bytes).update("additional-config").digest("hex");
test("exact cached compile/run-only source can be reconstructed",()=>{
 const target=Buffer.from(addNoJshellGuard(source));
 const match=matchCachedRunner(Buffer.from(source),hash(target),hash);
 assert.deepEqual(match.bytes,target);
 assert.equal(hash(match.bytes),hash(target));
});
test("line-ending variants must match the exact original hash",()=>{
 const target=Buffer.from(addNoJshellGuard(source).replaceAll("\n","\r\n"));
 assert.deepEqual(matchCachedRunner(Buffer.from(source),hash(target),hash).bytes,target);
});
test("unknown stamp or configuration cannot be reused",()=>{
 assert.equal(matchCachedRunner(Buffer.from(source),"0".repeat(64),hash),null);
 assert.equal(matchCachedRunner(Buffer.from(source),hash(Buffer.from(addNoJshellGuard(source))),hash,{allowGuard:false}),null);
 assert.equal(matchCachedRunner(Buffer.from(source),"invalid",hash),null);
});
