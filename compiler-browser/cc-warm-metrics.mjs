import assert from "node:assert/strict";
export const CC_WARM_SPEED_PREFIX="cc:warm-speed-";
export function validateCcWarmSample(r,kind){
 assert.equal(r.result?.success,true);assert.equal(r.result.exit_code,0);
 assert.ok(Number.isFinite(r.browserRunMs)&&r.browserRunMs>=0);
 assert.equal(r.profile?.programCacheHit,kind==="cache"?1:0);
 if(kind==="cache")assert.equal(r.profile?.browserccCompileAndLinkMs,undefined);
 else assert.ok(Number.isFinite(r.profile?.browserccCompileAndLinkMs)&&r.profile.browserccCompileAndLinkMs>=0);
 assert.ok(Number.isFinite(r.profile?.runtimePreparationMs)&&r.profile.runtimePreparationMs>=0,"Missing retained runtime preparation evidence");
 assert.ok(Array.isArray(r.stages),"Missing actual stage evidence");
 assert.ok(!r.stages?.some(s=>/^(sysroot:fetch|(?:clang|lld)\.wasm:wasm-(?:compile|streaming))$/.test(s.stage)),"Runtime reinitialized during warm sample");
}
export function summarizeCcWarmSpeed(evidence,languages,samples,targetMs=1000){
 assert.ok(Number.isInteger(samples)&&samples>=20&&samples<=100);
 assert.ok(Number.isFinite(targetMs)&&targetMs>0);
 return Object.fromEntries(languages.map(language=>[language,Object.fromEntries(["compile","cache"].map(kind=>{
  const selected=evidence.filter(r=>r.language===language&&r.label.startsWith(CC_WARM_SPEED_PREFIX+kind+":"));
  const qualified=[];
  const seen=new Set();
  for(const r of selected){
   const seq=Number(r.label.slice((CC_WARM_SPEED_PREFIX+kind+":").length));
   if(!Number.isInteger(seq)||seq<1||seq>samples||seen.has(seq))continue;
   seen.add(seq);
   if(r.pass!==true)continue;
   try{validateCcWarmSample(r,kind);qualified.push(r.browserRunMs);}catch{/* failed evidence is not qualified */}
  }
  qualified.sort((a,b)=>a-b);
  const complete=selected.length===samples&&qualified.length===samples;
  const q=p=>complete?qualified[Math.ceil(samples*p)-1]:null;
  const p95=q(.95);
  return [kind,{scheduled:samples,attempted:selected.length,qualified:qualified.length,complete,
   metric:"browser-message-run-to-result-ms",p50Ms:q(.5),p95Ms:p95,maxMs:complete?qualified.at(-1):null,targetMs,speedPass:complete&&p95<targetMs}];
 }))]));
}
