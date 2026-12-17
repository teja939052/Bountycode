import test from "node:test";
import assert from "node:assert/strict";
import {createProgramCache,validProgram} from "./host/bountyforge/cc-program-cache.mjs";
const bytes=()=>new Uint8Array([0,97,115,109,1,0,0,0]);
test("language and exact source discriminate programs",()=>{const c=createProgramCache();c.put("c","x",bytes());assert.deepEqual(c.get("c","x"),bytes());assert.equal(c.get("cpp","x"),null);assert.equal(c.get("c","y"),null);});
test("input and returned bytes cannot mutate retained code",()=>{const c=createProgramCache(),b=bytes();c.put("c","x",b);b[0]=9;c.get("c","x")[0]=9;assert.deepEqual(c.get("c","x"),bytes());});
test("LRU entry and byte budgets",()=>{const c=createProgramCache(2,16);c.put("c","a",bytes());c.put("c","b",bytes());c.get("c","a");c.put("c","c",bytes());assert.equal(c.get("c","b"),null);assert.ok(c.get("c","a"));c.clear();assert.equal(c.get("c","a"),null);});
test("invalid or oversized programs rejected",()=>{const c=createProgramCache(4,7);assert.equal(c.put("c","a",bytes()),false);assert.equal(validProgram(new Uint8Array(8)),false);assert.equal(c.get("c","a"),null);});
