import {test} from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {mkdtempSync,rmSync,existsSync,readFileSync,readdirSync,mkdirSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {restoreRuntime} from "./fetch-runtime-package.mjs";
const origin="https://runtime.example.com";
const hash=b=>createHash("sha256").update(b).digest("hex");
const bytes=Buffer.from("runtime asset");
const entry={path:"bountyforge/worker.mjs",size:bytes.length,sha256:hash(bytes)};
const fixture=(entries=[entry],asset=bytes)=>{
  const inventory=Buffer.from(JSON.stringify(entries)+"\n");
  const version=hash(inventory);
  const fetchImpl=async(url,options)=>{
    assert.equal(options.redirect,"error");
    assert.ok(url.startsWith(origin+"/versions/"+version+"/"));
    return new Response(url.endsWith("/runtime-inventory.json")?inventory:asset);
  };
  return {version,fetchImpl};
};
function temporary(t){const d=mkdtempSync(join(tmpdir(),"bc-fetch-test-"));t.after(()=>rmSync(d,{recursive:true,force:true}));return d;}
test("restores the pinned inventory and exact bytes",async t=>{
  const d=temporary(t),out=join(d,"restored"),f=fixture();
  assert.equal(await restoreRuntime(origin,f.version,out,f.fetchImpl),1);
  assert.deepEqual(readFileSync(join(out,entry.path)),bytes);
});
test("rejects an inventory with the wrong hash",async t=>{
  const d=temporary(t),out=join(d,"restored");
  await assert.rejects(restoreRuntime(origin,"a".repeat(64),out,async()=>new Response("[]")),/Inventory SHA/);
  assert.deepEqual(readdirSync(d),[]);
});
test("rejects traversal, duplicate paths and file-directory collisions",async t=>{
  const d=temporary(t),out=join(d,"restored");
  for(const entries of [[{...entry,path:"../outside"}],[entry,{...entry,path:entry.path.toUpperCase()}],[entry,{...entry,path:entry.path+"/child"}],[{...entry,path:"C:/file"}]]){
    const f=fixture(entries);
    await assert.rejects(restoreRuntime(origin,f.version,out,f.fetchImpl));
    assert.deepEqual(readdirSync(d),[]);
  }
});
test("corrupt asset does not leave a completed or partial restore",async t=>{
  const d=temporary(t),out=join(d,"restored"),f=fixture([entry],Buffer.alloc(bytes.length));
  await assert.rejects(restoreRuntime(origin,f.version,out,f.fetchImpl),/Integrity mismatch/);
  assert.equal(existsSync(out),false);
  assert.deepEqual(readdirSync(d),[]);
});
test("oversized response is rejected and output remains absent",async t=>{
  const d=temporary(t),out=join(d,"restored"),f=fixture([entry],Buffer.alloc(bytes.length+1));
  await assert.rejects(restoreRuntime(origin,f.version,out,f.fetchImpl),/Oversized response/);
  assert.deepEqual(readdirSync(d),[]);
});
test("never writes into an existing destination",async t=>{
  const d=temporary(t),out=join(d,"restored"),f=fixture();mkdirSync(out);
  await assert.rejects(restoreRuntime(origin,f.version,out,f.fetchImpl),/already exists/);
  assert.deepEqual(readdirSync(out),[]);
});
