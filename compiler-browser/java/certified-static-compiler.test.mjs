import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,dirname} from "node:path";
import {createHash} from "node:crypto";
import {staticCompilerWorkerPath,installCertifiedCompiler} from "./certified-static-compiler.mjs";

test("adapter bytes version the worker URL while preserving certified vendor URLs",()=>{
 const root=mkdtempSync(join(tmpdir(),"bountyforge-static-install-"));
 try{
  const candidate={inventorySha256:"a".repeat(64),assets:new Map([["compiler.js",Buffer.from("vendor")]]),manifestBytes:Buffer.from("{}")};
  const old=Buffer.from("old adapter"),next=Buffer.from("new adapter");
  const a=staticCompilerWorkerPath(candidate,old),b=staticCompilerWorkerPath(candidate,next);
  assert.notEqual(a,b);assert.equal(dirname(a),dirname(b));
  assert.ok(b.endsWith("worker-"+createHash("sha256").update(next).digest("hex")+".mjs"));
  installCertifiedCompiler(candidate,root,next);
  assert.deepEqual(readFileSync(join(root,b)),next);
  assert.equal(readFileSync(join(root,dirname(b),"vendor/compiler.js"),"utf8"),"vendor");
  assert.equal(JSON.parse(readFileSync(join(root,dirname(b),"qualification.json"),"utf8")).workerSha256,createHash("sha256").update(next).digest("hex"));
 }finally{rmSync(root,{recursive:true,force:true});}
});
