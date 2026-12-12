import test from "node:test";
import assert from "node:assert/strict";
import {driveGuest} from "./guest-scheduler.mjs";
test("batching preserves polls and reduces host yields",async()=>{
 let count=0,t=0,stats;
 await driveGuest(async()=>{t++;return ++count===17;},()=>false,async()=>{t+=4;},()=>t,{batch:8,budgetMs:12,report:s=>stats=s});
 assert.equal(count,17); assert.equal(stats.yields,2);assert.equal(stats.pollMs,17);assert.equal(stats.yieldMs,8);
});
test("time budget forces a real yield before batch limit",async()=>{
 let count=0,t=0,stats;
 await driveGuest(async()=>{t+=7;return ++count===5;},()=>false,async()=>{t++;},()=>t,{batch:8,budgetMs:12,report:s=>stats=s});
 assert.equal(stats.yields,2);assert.equal(stats.polls,5);
});
test("stop condition ends polling",async()=>{
 let count=0,stats;
 await driveGuest(async()=>{count++;return false;},()=>count===3,async()=>{},()=>0,{batch:8,report:s=>stats=s});
 assert.equal(count,3);assert.equal(stats.polls,3);
});
test("poll exception retains telemetry and propagates",async()=>{
 let stats;
 await assert.rejects(driveGuest(async()=>{throw Error("guest trap");},()=>false,async()=>{},()=>0,{report:s=>stats=s}),/guest trap/);
 assert.equal(stats.polls,0);
});
