import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readVerifiedRuntimeAsset} from './runtime-asset-read.mjs';
const good = new Uint8Array([1,2,3]);
const entry = {size:good.length,sha256:createHash('sha256').update(good).digest('hex')};
const base={entry,url:'https://runtime.example/asset',cacheBudgetMs:20,idleMs:25,totalMs:100};
const hanging=()=>new Response(new ReadableStream({pull(){return new Promise(()=>{});}}));
test('verified cache avoids network',async()=>{
 // Exercise the production cache budget here. Only the stall cases need
 // accelerated deadlines, which can race Node's first crypto initialization.
 const r=await readVerifiedRuntimeAsset({entry,url:base.url,cachedResponse:new Response(good),fetchImpl:()=>assert.fail('network')});
 assert.equal(r.cached,true);assert.deepEqual(r.bytes,good);
});
test('stuck cache body falls back to verified network',async()=>{
 const r=await readVerifiedRuntimeAsset({...base,cachedResponse:hanging(),fetchImpl:async()=>new Response(good)});
 assert.equal(r.cached,false);assert.deepEqual(r.bytes,good);
});
test('corrupt cache body retries network; corrupt network rejects',async()=>{
 const r=await readVerifiedRuntimeAsset({...base,cachedResponse:new Response(new Uint8Array([4,5,6])),fetchImpl:async()=>new Response(good)});
 assert.equal(r.cached,false);assert.deepEqual(r.bytes,good);
 await assert.rejects(readVerifiedRuntimeAsset({...base,fetchImpl:async()=>new Response(new Uint8Array([4,5,6]))}),/integrity/);
});
test('stalled network stream fails instead of blocking the frame',async()=>{
 await assert.rejects(readVerifiedRuntimeAsset({...base,fetchImpl:async()=>hanging()}),/deadline|aborted/);
});
test('oversized asset fails before copying',async()=>{
 await assert.rejects(readVerifiedRuntimeAsset({...base,fetchImpl:async()=>new Response(new Uint8Array(4))}),/declared size/);
});
