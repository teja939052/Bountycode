import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {runInNewContext} from "node:vm";

const body = stripTypeScriptTypes(readFileSync(new URL("./split-main.ts",import.meta.url),"utf8")
  .replace(/^import .*$/gm,""));
const origin = "https://student.example";
const main = "public class Main { public static void main(String[] a) {} }";
const changed = main.replace("{}", "{System.out.println(42);}");
function harness(staticCompiler = true, {loadRuntime=async()=>[],memory=8}={}) {
  const messages = [], workers = [];
  const parent = {postMessage(message) {messages.push(message);}};
  let receive;
  class Worker {
    constructor(url) { this.url = String(url); this.requests=[]; workers.push(this); }
    postMessage(message) {this.requests.push(structuredClone(message));}
    terminate() {this.dead=true;}
    emit(data) {this.onmessage({data});}
  }
  runInNewContext(body,{
    __BOUNTYFORGE_PARENTS__:[origin],__BOUNTYFORGE_PARENT_SUFFIXES__:[],
    __BOUNTYFORGE_FRESH_REACTOR__:false,__BOUNTYFORGE_SHARE_MODULES__:false,
    __BOUNTYFORGE_PERSISTENT_ASSETS__:false,__BOUNTYFORGE_RESOURCE_LIMITS__:true,
    __BOUNTYFORGE_STATIC_COMPILER__:staticCompiler?"./static.mjs":null,
    Worker, parent, location:{href:"https://runtime.example/index.html"},navigator:{deviceMemory:memory,hardwareConcurrency:8},
    addEventListener(name,cb){if(name==="message")receive=cb;},
    loadWorker:async()=>"https://runtime.example/executor.mjs",loadRuntime,
    URL, Uint8Array, TextEncoder, crypto, performance, WebAssembly, setTimeout:()=>0, clearTimeout(){}
  });
  const send = (type,id,code=main,stdin="") => receive({origin,source:parent,
    data:{protocol:"bountyforge-v1",language:"java",type,id,code,stdin}});
  const tick = async () => new Promise(resolve=>setImmediate(resolve));
  const compile = async (worker) => {
    const {id}=worker.requests.at(-1);
    worker.emit({id,type:"phase",name:"compile"});
    worker.emit({id,type:"class-files",files:[{name:"Main.class",bytes:new Uint8Array([202,254,186,190,0,0,0,65,0,0])}]});
    await tick();
  };
  return {messages,workers,send,compile,tick};
}
test("Java draft compile never runs student code; exact-source Run uses class cache and fresh executor",async()=>{
  const h=harness();
  await h.send("hello","hello");
  assert.equal(h.messages.at(-1).javaDraftCompile,true);
  await h.send("precompile","draft");
  const compiler=h.workers[0];
  assert.equal(compiler.requests[0].source,main);
  await h.compile(compiler);
  assert.equal(h.messages.at(-1).type,"precompiled");
  assert.equal(h.workers.length,1);
  await h.send("precompile","same");
  assert.equal(compiler.requests.length,1);
  assert.equal(h.messages.at(-1).type,"precompiled");
  await h.send("run","run",main,"42");
  assert.equal(compiler.requests.length,1);
  const guest=h.workers[1], request=guest.requests[0].request;
  assert.equal(request.action,"run");
  assert.equal(request.stdin,"42");
  guest.emit({id:request.id,type:"phase",phase:"running"});
  guest.emit({id:request.id,type:"output",stream:"stdout",text:"42"});
  guest.emit({id:request.id,type:"done",exitCode:0});
  assert.equal(h.messages.at(-1).result.stdout,"42");
  assert.equal(h.messages.at(-1).result.class_cache_hit,1);
  assert.ok(guest.dead);
  await h.send("precompile","changed",changed);
  assert.equal(compiler.requests.length,2);
  assert.equal(compiler.requests.at(-1).source,changed);
  await h.compile(compiler);
  assert.equal(h.messages.at(-1).type,"precompiled");
});
test("compiler diagnostics cannot create a successful draft or invoke execution",async()=>{
  const h=harness();
  await h.send("precompile","invalid");
  const compiler=h.workers[0],{id}=compiler.requests[0];
  compiler.emit({id,type:"phase",name:"compile"});
  compiler.emit({id,type:"compile-error",diagnostics:[{severity:"error",line:1,message:"syntax"}]});
  assert.equal(h.messages.at(-1).type,"result");
  assert.equal(h.messages.at(-1).result.success,false);
  assert.match(h.messages.at(-1).result.compile_error,/syntax/);
  assert.equal(h.workers.length,1);
  await h.send("run","retry");
  assert.equal(compiler.requests.length,2);
});
test("legacy Java runtime does not advertise or accept static draft preparation",async()=>{
  const h=harness(false);
  await h.send("hello","hello");
  assert.equal(h.messages.at(-1).javaDraftCompile,false);
  await h.send("precompile","draft");
  assert.equal(h.workers.length,0);
});

test("static compiler overlaps verified asset loading but draft success waits for assets",async()=>{
  const assets=Promise.withResolvers();
  const h=harness(true,{loadRuntime:()=>assets.promise});
  await h.send("precompile","overlap");
  assert.equal(h.workers.length,1);
  assert.match(h.workers[0].url,/static\.mjs$/);
  await h.compile(h.workers[0]);
  assert.ok(!h.messages.some(m=>m.type==="precompiled"));
  assets.resolve([]);
  await h.tick();
  assert.equal(h.messages.at(-1).type,"precompiled");
  assert.equal(h.workers.length,1);
});
test("asset failure after parallel class compilation cannot report draft success",async()=>{
  const assets=Promise.withResolvers();
  const h=harness(true,{loadRuntime:()=>assets.promise});
  await h.send("precompile","overlap");
  await h.compile(h.workers[0]);
  assets.reject(new Error("integrity failure"));
  await h.tick();
  assert.equal(h.messages.at(-1).type,"unavailable");
  assert.ok(!h.messages.some(m=>m.type==="precompiled"));
});
test("low memory keeps static compilation sequential",async()=>{
  const assets=Promise.withResolvers();
  const h=harness(true,{memory:2,loadRuntime:()=>assets.promise});
  const request=h.send("precompile","sequential");
  await h.tick();
  assert.equal(h.workers.length,0);
  assets.resolve([]);
  await request;
  assert.equal(h.workers.length,1);
});
