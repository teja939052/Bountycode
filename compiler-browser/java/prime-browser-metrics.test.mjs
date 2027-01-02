import assert from "node:assert/strict";
import test from "node:test";
import {assertPreparedRunEvidence,summarizePrimeSpeed,PRIME_SPEED_PREFIX} from "./prime-browser-metrics.mjs";
const sample=(i,ms=i*10)=>({language:"java",label:PRIME_SPEED_PREFIX+i+" ready",pass:true,browserRunMs:ms,
  result:{success:true,class_cache_hit:1},profile:{guestVmPrepared:1,guestVmPrepareMs:3000,"executionStage_execution-vm-prepared":3}});
test("requires the trusted Rust marker from runtime profile, not a stage label",()=>{
  assert.doesNotThrow(()=>assertPreparedRunEvidence(sample(1)));
  assert.throws(()=>assertPreparedRunEvidence({...sample(1),profile:{guestVmPrepared:1,guestVmPrepareMs:3},stages:[{stage:"execution-vm-prepared"}]}),/Missing trusted/);
  assert.throws(()=>assertPreparedRunEvidence({...sample(1),browserRunMs:undefined}),/monotonic/);
});
test("uses nearest-rank p50/p95 only for a complete 20-sample schedule",()=>{
  const rows=Array.from({length:20},(_,i)=>sample(i+1)).reverse();
  const report=summarizePrimeSpeed(rows,20);
  assert.equal(report.p50Ms,100);
  assert.equal(report.p95Ms,190);
  assert.equal(report.maxMs,200);
  assert.equal(report.speedPass,true);
  assert.equal(summarizePrimeSpeed(rows,20,190).speedPass,false);
});
test("missing, duplicated, incorrect or fallback samples cannot pass a speed gate",()=>{
  const rows=Array.from({length:20},(_,i)=>sample(i+1));
  for(const invalid of [rows.slice(1),[...rows,rows[0]],[...rows.slice(1),rows[1]],
    [{...rows[0],pass:false},...rows.slice(1)],
    [{...rows[0],result:{success:true,class_cache_hit:0}},...rows.slice(1)],
    [{...rows[0],profile:{guestVmPrepared:0}},...rows.slice(1)]]){
    const r=summarizePrimeSpeed(invalid,20);
    assert.equal(r.complete,false);assert.equal(r.speedPass,false);assert.equal(r.p95Ms,null);
  }
});
