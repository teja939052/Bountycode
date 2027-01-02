// Trusted frame telemetry is delivered as a profile, not a runtime-stage
// message. Never qualify a cached class or "ready" label alone.
import assert from "node:assert/strict";

export const PRIME_SPEED_PREFIX="prime:speed prepared ";
export function assertPreparedRunEvidence(run) {
  const profile=run?.profile;
  assert.equal(profile?.guestVmPrepared,1,"Expected real prepared guest; cold fallback does not qualify");
  for(const name of ["guestVmPrepareMs","executionStage_execution-vm-prepared"]){
    assert.ok(Number.isFinite(profile?.[name])&&profile[name]>=0,"Missing trusted Java preparation marker: "+name);
  }
  assert.ok(Number.isFinite(run?.browserRunMs)&&run.browserRunMs>=0,"Missing browser monotonic Run-to-result timing");
}

// Only complete, independently checked samples may yield qualification
// percentiles. Partial, duplicate, fallback and failed runs remain visible.
export function summarizePrimeSpeed(evidence, count, targetMs=250) {
  if(!Number.isSafeInteger(count)||count<20||count>100||!Number.isFinite(targetMs)||targetMs<=0)throw Error("Invalid Java speed sample gate");
  const rows=evidence.filter(r=>r.language==="java"&&r.label?.startsWith(PRIME_SPEED_PREFIX));
  const expected=new Set(Array.from({length:count},(_,i)=>PRIME_SPEED_PREFIX+(i+1)+" ready"));
  const unique=new Set();
  const times=[];
  for(const row of rows){
    if(!expected.has(row.label)||unique.has(row.label))continue;
    unique.add(row.label);
    if(!row.pass||row.result?.success!==true||row.result.class_cache_hit!==1)continue;
    try{assertPreparedRunEvidence(row);times.push(row.browserRunMs);}catch{/* never count missing proof */}
  }
  times.sort((a,b)=>a-b);
  const complete=rows.length===count&&unique.size===count&&times.length===count;
  const q=p=>complete?times[Math.ceil(p*times.length)-1]:null;
  return {metric:"browser-message-run-to-result-ms",scheduler:"prepared Java Scanner exact-source cache / changed stdin",scheduled:count,attempted:rows.length,qualified:times.length,complete,
    p50Ms:q(.5),p95Ms:q(.95),maxMs:complete?times.at(-1):null,targetMs,speedPass:complete&&q(.95)<targetMs};
}
