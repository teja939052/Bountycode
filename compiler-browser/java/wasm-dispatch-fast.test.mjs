import test from "node:test";
import assert from "node:assert/strict";
import {compareDispatchInventories} from "./compare-dispatch-inventories.mjs";
import {patchWasmDispatchFast} from "./wasm-dispatch-fast-patch.mjs";
const entry=(path,hash,size=10)=>({path,size,sha256:hash.repeat(64)});
const pkg=(runner="a")=>[
 entry("bountyforge/vendor/browsercc/.gitkeep","0",0),
 entry("ristretto/runtime/jdk-jdk-21.zip","1"),
 entry("ristretto/bountyforge/teavm-c1/vendor/compiler.js","2"),
 entry("ristretto/bountyforge/teavm-c1/vendor/compile-classlib-teavm.bin","3"),
 entry("ristretto/runtime/"+runner+"-runner.core.wasm",runner)
];
const bytes=rows=>Buffer.from(JSON.stringify(rows));
test("paired proof binds matching compiler and JDK bytes and changed actual WASM",()=>{
 const r=compareDispatchInventories(bytes(pkg()),bytes(pkg("b")));
 assert.equal(r.staticCompilerEntries,2);
 assert.equal(r.jdkSha256,"1".repeat(64));
 assert.notEqual(r.baselineInventory,r.fastInventory);
 assert.notEqual(r.baselineRunner.sha256,r.fastRunner.sha256);
});
test("paired proof refuses stale runner, changed JDK or compiler, duplicate and missing inventory entries",()=>{
 assert.throws(()=>compareDispatchInventories(bytes(pkg()),bytes(pkg())));
 for(const index of [1,2,3]){
   const changed=pkg("b");changed[index].sha256="4".repeat(64);
   assert.throws(()=>compareDispatchInventories(bytes(pkg()),bytes(changed)));
 }
 assert.throws(()=>compareDispatchInventories(bytes(pkg()),bytes([...pkg("b"),pkg("b")[0]])));
 assert.throws(()=>compareDispatchInventories(bytes(pkg()),bytes(pkg("b").slice(1,4))));
});
test("WASM dispatch source patch is fail-closed on wrong source or fake anchor",()=>{
 assert.throws(()=>patchWasmDispatchFast(null));
 assert.throws(()=>patchWasmDispatchFast("        let mut monitor_guard = {\n            let arguments = parameters.as_values(caller.as_ref().map(CallerFrame::state))?;"),/exact pinned/);
});
