import assert from "node:assert/strict";
import test from "node:test";
import {extractColdSample,summarizeColdSamples} from "./cold-benchmark-metrics.mjs";
const hash="a".repeat(64),app="https://127.0.0.1:8443",host="https://127.0.0.1:9443";
function fixture(language="java") {
 return {inventorySha256:hash,app,host,browser:"chromium",mode:"correctness",complete:true,repetitions:1,languages:[language],loopbackHarness:true,splitJava:true,staticJava:false,expectCcSplit:true,
   evidence:[{language,label:"stdin and standard libraries",repetition:1,pass:true,browserRunMs:23, durationMs:34,phases:[{phase:"handshake",ms:4}],result:{success:true,stdout:"42\n",exit_code:0,class_cache_hit:0},profile:{programCacheHit:0}}]};
}
const options=language=>({language,inventorySha256:hash,app,host});
test("extracts independent first run measured by existing smoke oracle",()=>{
 for(const language of ["java","c","cpp","python"])assert.equal(extractColdSample(fixture(language),options(language)).browserRunMs,23);
});
test("rejects cold artifacts with cache hits, mixed inventory, wrong output, missing timing or extra samples",()=>{
 for(const mutate of [
   r=>{r.inventorySha256="b".repeat(64)},r=>{r.complete=false},r=>{r.evidence[0].result.class_cache_hit=1},
   r=>{r.evidence[0].result.stdout="43"},r=>{delete r.evidence[0].browserRunMs},r=>{r.evidence.push(r.evidence[0])},
   r=>{r.evidence[0].profile.guestVmPrepared=1},r=>{r.evidence[0].phases=[]},r=>{r.staticJava=true}
 ]){const r=fixture();mutate(r);assert.throws(()=>extractColdSample(r,options("java")));}
 const native=fixture("cpp");native.evidence[0].profile.programCacheHit=1;
 assert.throws(()=>extractColdSample(native,options("cpp")));
});
test("AOT requires actual fresh source compilation and independent compiler timing",()=>{
 const r=fixture();
 r.staticJava=true;
 const opts={...options("java"),expectedStaticJava:true};
 assert.throws(()=>extractColdSample(r,opts));
 r.evidence[0].profile.staticCompileMs=12;
 r.evidence[0].profile.staticCompileBeforeRuntime=1;
 assert.equal(extractColdSample(r,opts).profile.staticCompileMs,12);
 r.splitJava=false;
 assert.throws(()=>extractColdSample(r,opts));
 r.splitJava=true;
 r.evidence[0].profile.staticCompileBeforeRuntime=2;
 assert.throws(()=>extractColdSample(r,opts));
});
test("only complete 20-sample schedule yields nearest-rank percentiles and speed pass",()=>{
 const rows=Array.from({length:20},(_,i)=>({sample:i+1,pass:true,browserRunMs:(i+1)*10,frameAndRunMs:(i+1)*20}));
 const s=summarizeColdSamples(rows,20);assert.equal(s.p50Ms,100);assert.equal(s.p95Ms,190);assert.equal(s.frameAndRunP95Ms,380);assert.equal(s.speedPass,true);
 assert.equal(summarizeColdSamples(rows,20,190).speedPass,false);
 for(const invalid of [rows.slice(1),[...rows,rows[0]], [...rows.slice(1),rows[1]], [{...rows[0],pass:false},...rows.slice(1)]]){
  const report=summarizeColdSamples(invalid,20);
  assert.equal(report.complete,false);assert.equal(report.p95Ms,null);assert.equal(report.speedPass,false);
 }
});

test("instrumented method-entry evidence cannot qualify as a cold latency sample",()=>{
 for(const mutate of [
  r=>{r.diagnosticOnly=true},r=>{r.qualification=false},r=>{r.expectMethodProfile=true},
  r=>{r.evidence[0].executionProfile={diagnosticOnly:true}},r=>{r.evidence[0].compilerProfile={diagnosticOnly:true}},
 ]){const r=fixture();mutate(r);assert.throws(()=>extractColdSample(r,options("java")));}
 const r=fixture();r.evidence[0].executionProfile=null;r.evidence[0].compilerProfile=null;
 assert.equal(extractColdSample(r,options("java")).browserRunMs,23);
});
