import assert from "node:assert/strict";
import test from "node:test";
import {assertPythonReadyProfile,summarizePythonWarm,PYTHON_WARM_PREFIX,pythonWarmInput} from "./python-prime-metrics.mjs";
const ready={pythonReadyAtRun:1,pythonPendingAtRun:0,pythonColdAtRun:0,runtimeInitializationMs:0,pythonInitializationTotalMs:900,pythonLoaderImportMs:20,pythonLoadPyodideMs:880};
const rows=()=>Array.from({length:20},(_,i)=>({label:PYTHON_WARM_PREFIX+(i+1),language:"python",pass:true,browserRunMs:10*(i+1),
 profile:{...ready},result:{success:true,exit_code:0,stdout:String(pythonWarmInput(i+1)+1)}}));
test("exact changed-input samples and actual readiness qualify only complete cohort",()=>{
 const report=summarizePythonWarm(rows(),20);assert.equal(report.complete,true);assert.equal(report.p50Ms,100);assert.equal(report.p95Ms,190);assert.equal(report.speedPass,true);
 assert.equal(summarizePythonWarm(rows(),20,190).speedPass,false);
 for(const mut of [
  a=>a.pop(),a=>a.push(a[0]),a=>a[0].profile.pythonPendingAtRun=1,a=>delete a[0].profile.pythonReadyAtRun,
  a=>a[0].result.stdout="42",a=>a[0].pass=false,a=>a[0].browserRunMs=NaN,a=>a[0].profile.runtimeInitializationMs=-1
 ]){const a=rows();mut(a);const result=summarizePythonWarm(a,20);assert.equal(result.complete,false);assert.equal(result.p95Ms,null);assert.equal(result.speedPass,false);}
});
test("a started but pending initialization never qualifies as prepared",()=>{
 for(const state of [{...ready,pythonReadyAtRun:0,pythonPendingAtRun:1},{...ready,pythonReadyAtRun:0,pythonColdAtRun:1},null])assert.throws(()=>assertPythonReadyProfile(state));
});
