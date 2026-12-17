import test from "node:test";
import assert from "node:assert/strict";
import {withinStorageBudget} from "./storage-budget.mjs";
test("returns successful storage result",async()=>assert.equal(await withinStorageBudget(()=>Promise.resolve(42)),42));
test("rejecting storage is optional",async()=>assert.equal(await withinStorageBudget(()=>Promise.reject(Error("denied"))),undefined));
test("synchronous exceptions are optional",async()=>assert.equal(await withinStorageBudget(()=>{throw Error("denied")}),undefined));
test("never-settling storage does not block",async()=>assert.equal(await withinStorageBudget(()=>new Promise(()=>{}),10),undefined));
test("late rejection is consumed",async()=>{assert.equal(await withinStorageBudget(()=>new Promise((_,reject)=>setTimeout(()=>reject(Error("late")),25)),5),undefined);await new Promise(r=>setTimeout(r,40));});
