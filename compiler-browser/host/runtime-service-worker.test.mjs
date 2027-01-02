import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {test} from "node:test";
import {runInNewContext} from "node:vm";

const candidate = readFileSync(new URL("./runtime-service-worker.js", import.meta.url), "utf8");
const tick = () => new Promise(resolve => setImmediate(resolve));
const deferred = () => {
  let resolve, reject;
  const promise = new Promise((yes, no) => {resolve=yes; reject=no;});
  return {promise, resolve, reject};
};
const origin = "https://runtime.example";
const defaultRequest = {method:"GET",mode:"cors",url: origin+"/ristretto/runtime/runner.wasm"};
function harness(source, options={}) {
  const handlers = new Map();
  const stats = {open:0, match:0, fetch:0, put:0};
  const cache = {
    async match() {stats.match++; if (options.matchError) throw Error("disk"); return options.matchPending ?? options.hit;},
    put(_request, response) {stats.put++; return options.write ? options.write(response) : Promise.resolve();}
  };
  const fetch = async () => {stats.fetch++; if (options.networkError) throw Error("network"); return options.response ?? new Response("payload", {headers:{"Content-Type":"application/wasm"}});};
  runInNewContext(source, {URL, Promise, setTimeout, clearTimeout, self:{location:{origin}, addEventListener:(name,fn)=>handlers.set(name,fn)}, caches:{async open(){stats.open++; if(options.openError) throw Error("quota"); return options.openPending ?? cache;}}, fetch});
  return {
    stats,
    request(request=defaultRequest) {
      const results={responses:[], lifetimes:[]};
      handlers.get("fetch")({request,respondWith:p=>results.responses.push(p),waitUntil:p=>results.lifetimes.push(p)});
      return results;
    }
  };
}



test("candidate forwards response and body before a slow cache write finishes", async()=>{
  const gate=deferred();
  const h=harness(candidate,{write:()=>gate.promise});
  const {responses,lifetimes}=h.request();
  assert.equal(lifetimes.length,1);
  let lifetimeComplete=false; lifetimes[0].then(()=>lifetimeComplete=true);
  const response=await responses[0];
  assert.equal(await response.text(),"payload");
  assert.equal(h.stats.put,1); assert.equal(lifetimeComplete,false);
  gate.resolve(); await lifetimes[0]; assert.equal(lifetimeComplete,true);
});

test("candidate forwards streaming first chunk before cache clone consumes remainder",async()=>{
  const tail=deferred();
  const stream=new ReadableStream({async start(controller){
    controller.enqueue(new Uint8Array([1,2,3]));
    await tail.promise; controller.enqueue(new Uint8Array([4])); controller.close();
  }});
  const response=new Response(stream,{headers:{"Content-Type":"application/wasm"}});
  const h=harness(candidate,{response,write:async clone=>{await clone.arrayBuffer();}});
  const {responses,lifetimes}=h.request();
  const original=await responses[0];
  const reader=original.body.getReader();
  assert.deepEqual((await reader.read()).value,new Uint8Array([1,2,3]));
  tail.resolve(); assert.deepEqual((await reader.read()).value,new Uint8Array([4]));
  assert.equal((await reader.read()).done,true); await lifetimes[0];
});

test("cache hits return without network or writes",async()=>{
  const hit = new Response("cached");
  const h=harness(candidate,{hit});
  const result=h.request(); assert.equal(await result.responses[0],hit);
  await result.lifetimes[0]; assert.equal(h.stats.fetch,0); assert.equal(h.stats.put,0);
});
test("async and sync cache write failures never replace successful response",async()=>{
  for (const write of [()=>Promise.reject(Error("quota")),()=>{throw Error("quota");}]){
    const h=harness(candidate,{write}); const r=h.request();
    assert.equal(await (await r.responses[0]).text(),"payload");
    await r.lifetimes[0]; assert.equal(h.stats.fetch,1);
  }
});
test("cache open/match failures fetch once without write",async()=>{
  for(const options of [{openError:true},{matchError:true}]){
    const h=harness(candidate,options); const r=h.request();
    assert.equal(await (await r.responses[0]).text(),"payload");
    await r.lifetimes[0]; assert.equal(h.stats.fetch,1);assert.equal(h.stats.put,0);
  }
});
test("network failure is passed to the caller without a duplicate request",async()=>{
  const h=harness(candidate,{networkError:true}); const r=h.request();
  await assert.rejects(r.responses[0],/network/); await r.lifetimes[0]; assert.equal(h.stats.fetch,1);
});
test("bypasses navigation, foreign origins, non-GET and unrelated assets",()=>{
  const h=harness(candidate);
  for(const r of [
    {...defaultRequest,mode:"navigate"},{...defaultRequest,method:"POST"},
    {...defaultRequest,url:"https://other.example/ristretto/runtime/runner.wasm"},
    {...defaultRequest,url:origin+"/api/secret"},
  ]) assert.equal(h.request(r).responses.length,0);
  assert.equal(h.stats.fetch,0);
});
test("failed and redirected responses are not cached",async()=>{
  for(const response of [
    new Response("bad",{status:503}),
    {ok:true,redirected:true,headers:new Headers({"Content-Type":"application/wasm"})}
  ]){
    const h=harness(candidate,{response});const r=h.request();assert.equal(await r.responses[0],response);
    await r.lifetimes[0];assert.equal(h.stats.put,0);
  }
});


test("candidate reload and no-cache respect explicit recovery and refresh the stored copy",async()=>{
  for(const mode of ["reload","no-cache"]){
    const h=harness(candidate,{hit:new Response("stale")});
    const r=h.request({...defaultRequest,cache:mode});
    assert.equal(await(await r.responses[0]).text(),"payload");
    await r.lifetimes[0];
    assert.equal(h.stats.match,0);
    assert.equal(h.stats.fetch,1);
    assert.equal(h.stats.put,1);
  }
});
test("explicit no-store bypasses service worker cache completely",()=>{
  const h = harness(candidate);
  assert.equal(h.request({...defaultRequest,cache:"no-store"}).responses.length,0);
  assert.deepEqual(h.stats,{open:0,match:0,fetch:0,put:0});
});

test("actual verified Java asset reader recovers past a corrupt service-worker cached body", async()=>{
  const {readVerifiedRuntimeAsset}=await import("../java/runtime-asset-read.mjs");
  const {createHash}=await import("node:crypto");
  const good=new TextEncoder().encode("payload"), bad=new TextEncoder().encode("corrupt");
  const entry={size:good.length,sha256:createHash("sha256").update(good).digest("hex")};
  const build=source=>{
    const h=harness(source,{hit:new Response(bad),response:new Response(good,{headers:{"Content-Type":"application/wasm"}})});
    const pending=[];
    const read=readVerifiedRuntimeAsset({
      entry, url:defaultRequest.url, cachedResponse:new Response(bad),
      fetchImpl:(url,init)=>{
        const r=h.request({...defaultRequest,url,cache:init.cache});
        pending.push(...r.lifetimes);
        return r.responses[0];
      },
    });
    return {h,pending,read};
  };
  const after=build(candidate);
  const repaired=await after.read;
  assert.deepEqual(repaired.bytes,good);
  assert.equal(repaired.cached,false);
  assert.equal(after.h.stats.fetch,1);
  await Promise.all(after.pending);
});


test("a stalled CacheStorage open or match cannot hold the network path",async()=>{
  for(const option of ["openPending","matchPending"]){
    const gate=deferred(),h=harness(candidate,{[option]:gate.promise});
    const r=h.request();
    assert.equal(await(await r.responses[0]).text(),"payload");
    assert.equal(h.stats.fetch,1);
    assert.equal(h.stats.put,0);
    await r.lifetimes[0];
    gate.resolve(undefined);
  }
});

test("verified reader also repairs a stale service-worker body on an application-cache miss",async()=>{
  const {readVerifiedRuntimeAsset}=await import("../java/runtime-asset-read.mjs");
  const {createHash}=await import("node:crypto");
  const good=new TextEncoder().encode("payload"),bad=new TextEncoder().encode("corrupt");
  const h=harness(candidate,{hit:new Response(bad),response:new Response(good,{headers:{"Content-Type":"application/wasm"}})});
  const modes=[],pending=[];
  const read=await readVerifiedRuntimeAsset({
    entry:{size:good.length,sha256:createHash("sha256").update(good).digest("hex")},
    url:defaultRequest.url,
    fetchImpl:(url,init)=>{modes.push(init.cache);const r=h.request({...defaultRequest,url,cache:init.cache});pending.push(...r.lifetimes);return r.responses[0];}
  });
  assert.deepEqual(modes,["default","reload"]);
  assert.deepEqual(read.bytes,good);assert.equal(h.stats.fetch,1);
  await Promise.all(pending);
});
