import test from "node:test";
import assert from "node:assert/strict";
import {summarizeCcWarmSpeed,validateCcWarmSample} from "./cc-warm-metrics.mjs";
const sample=(language,kind,i)=>({language,label:`cc:warm-speed-${kind}:${i}`,pass:true,browserRunMs:i*10,result:{success:true,exit_code:0},profile:{
 programCacheHit:kind==="cache"?1:0,runtimePreparationMs:0,...(kind==="compile"?{browserccCompileAndLinkMs:10}:{})
},stages:[]});
test("separate complete cache and edited-source cohorts, nearest-rank latency",()=>{
 const rows=["c","cpp"].flatMap(l=>["compile","cache"].flatMap(k=>Array.from({length:20},(_,i)=>sample(l,k,i+1))));
 const report=summarizeCcWarmSpeed(rows,["c","cpp"],20);
 assert.equal(report.c.compile.p95Ms,190);assert.equal(report.cpp.cache.p50Ms,100);
 assert.ok(report.c.compile.speedPass&&report.cpp.cache.speedPass);
});
test("incomplete, duplicate, failed, cold or wrong cache evidence never qualifies",()=>{
 const rows=Array.from({length:20},(_,i)=>sample("c","cache",i+1));
 for(const changed of [
  rows.slice(1),[...rows,rows[0]],rows.map((x,i)=>i?x:{...x,pass:false}),
  rows.map((x,i)=>i?x:{...x,profile:{...x.profile,programCacheHit:0}}),
  rows.map((x,i)=>i?x:{...x,stages:[{stage:"sysroot:fetch"}]}),
 ]){
  const r=summarizeCcWarmSpeed(changed,["c"],20).c.cache;
  assert.equal(r.complete,false);assert.equal(r.p95Ms,null);assert.equal(r.speedPass,false);
 }
 assert.throws(()=>validateCcWarmSample({...rows[0],profile:{...rows[0].profile,browserccCompileAndLinkMs:1}},"cache"));
});
