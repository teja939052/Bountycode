import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {webcrypto,createHash} from "node:crypto";
import vm from "node:vm";
const source=stripTypeScriptTypes(readFileSync(new URL("./wasm-cache.ts",import.meta.url),"utf8")).replace("export async function","async function");
const bytes=Uint8Array.from([0,97,115,109,1,0,0,0]);
const digest=createHash("sha256").update(bytes).digest("hex");
const module=await WebAssembly.compile(bytes);
function setup({hit,hangOpen=false,hangRead=false}={}){
 const keys=[],budgets=[];
 let compiles=0,closes=0,aborts=0,now=0;
 let nextId=0;
 const timers=new Map();
 const db={
  close(){closes++;},
  transaction(_name,mode){
   const tx={
    abort(){aborts++;tx.onabort?.();},
    objectStore(){return {
     get(key){keys.push(key);const req={result:hit};
       if(!hangRead)queueMicrotask(()=>{req.onsuccess?.();tx.oncomplete?.();});
       return req;
     },
     put(_value,key){keys.push(key);const req={};queueMicrotask(()=>{req.onsuccess?.();tx.oncomplete?.();});return req;}
    };}
   };return tx;
  }
 };
 const idb={open(){const req={result:db};if(!hangOpen)queueMicrotask(()=>req.onsuccess?.());return req;}};
 const context={indexedDB:idb,crypto:webcrypto,Uint8Array,WebAssembly:{Module:WebAssembly.Module,compile:async input=>{compiles++;return WebAssembly.compile(input);}},
  performance:{now:()=>now}, setTimeout:(fn,ms)=>{budgets.push(ms);const id=++nextId;timers.set(id,fn);return id;},clearTimeout:id=>timers.delete(id)};
 const compile=vm.runInNewContext(source+"\ncompileCachedModule",context);
 return {compile,keys,budgets,timers,compiles:()=>compiles,closes:()=>closes,aborts:()=>aborts,advance:ms=>now+=ms,fire(){const first=timers.entries().next().value;if(first){timers.delete(first[0]);first[1]();}}};
}
const tick=()=>new Promise(r=>setImmediate(r));
test("exact verified digest uses the same cached immutable module key as normal byte hashing",async()=>{
 const h=setup({hit:module});
 assert.equal(await h.compile("runner.wasm",bytes,digest),module);
 assert.equal(await h.compile("runner.wasm",bytes),module);
 assert.equal(h.compiles(),0);
 assert.deepEqual(h.keys,["runner.wasm:"+digest,"runner.wasm:"+digest]);
 assert.equal(h.budgets[0],200);
});
test("early compile bypasses stalled open after a single short optional lookup",async()=>{
 const h=setup({hangOpen:true});
 const pending=h.compile("runner.wasm",bytes,digest);
 assert.equal(h.budgets[0],200);
 h.advance(200);h.fire();
 assert.ok(await pending instanceof WebAssembly.Module);
 assert.equal(h.compiles(),1);
});
test("transaction deadline spends only remaining storage budget",async()=>{
 const h=setup({hangRead:true});
 const pending=h.compile("runner.wasm",bytes,digest);
 h.advance(125);
 await tick();
 assert.equal(h.budgets[0],200);
 assert.equal(h.budgets[1],75);
 h.advance(75);h.fire();
 assert.ok(await pending instanceof WebAssembly.Module);
 assert.equal(h.compiles(),1);assert.ok(h.aborts()>=1);assert.ok(h.closes()>=1);
});
