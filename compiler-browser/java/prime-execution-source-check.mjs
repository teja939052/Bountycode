// Validate and optionally write the exact pinned runner used by build-host.
// Run in a disposable upstream checkout only; never mutates Runtime/R2 assets.
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,writeFileSync} from "node:fs";
import {patchRunnerStdin,patchRunnerSplit,patchRunnerLimits,patchRunnerStages} from "./split-runner-patch.mjs";
import {patchPrimeExecution} from "./prime-execution-patch.mjs";
import {patchGuestExecutionProfile} from "./guest-execution-profile-patch.mjs";
import {addNoJshellGuard} from "./runtime-stamp.mjs";

const [input,out]=process.argv.slice(2);
if(!input)throw Error("Usage: node prime-execution-source-check.mjs <pinned runner lib.rs> [output path]");
const sha=s=>createHash("sha256").update(s).digest("hex");
const original=readFileSync(input,"utf8").replace(/\r\n/g,"\n");
assert.equal(sha(original),"63e17ca410e474415b6ec736e048283c3c90f5917d9158a03d63e9dd589eba79","Only the exact bbdaa31 upstream runner is qualified");
const split=source=>patchRunnerStages(patchRunnerLimits(patchRunnerSplit(patchRunnerStdin(source))));
const cold=split(original);
// Digest compared with the original inline build-host patches before extracting
// the shared functions. No change to normal split runner bytes.
assert.equal(sha(cold),"06c132bf564a284dd9c868c8847eff666469c26ff6f9e79a7cd76f1b58c2bfa8");
const prepared=patchPrimeExecution(cold);
const guarded=patchPrimeExecution(split(addNoJshellGuard(original)));
for(const source of [prepared,guarded]){
  const preparation=source.slice(source.indexOf("if request.action == Action::PrepareExecution {"),source.indexOf("if PREPARED_EXECUTION.with"));
  assert.ok(preparation.includes("VM::new(config).await?"));
  assert.ok(preparation.includes('Memory::new("bountyforge-execution")'));
  assert.ok(preparation.includes("request.class_bytes.is_empty()"));
  assert.ok(!preparation.includes("invoke_main")&&!preparation.includes("add_class("));
  assert.ok(source.indexOf("let prepared = PREPARED_EXECUTION.with(|cell| cell.borrow_mut().take());")<source.indexOf("prepared.memory.add_class(bytecode)"));
  assert.ok(source.includes("prepared.stdin.lock().await"));
  assert.ok(source.includes("prepared.output_id.store(id, Ordering::Relaxed)"));
  assert.notEqual(sha(source),sha(cold));
}
assert.throws(()=>patchPrimeExecution(cold.replace("enum Action {","enum NotAction {")),/anchor changed/);
assert.throws(()=>patchPrimeExecution(prepared),/anchor changed/);
// Opt-in diagnostic may change only the split invocation interval, not the
// pristine preparation, compilation, second legacy invocation or result path.
const diagnostic=patchGuestExecutionProfile(guarded);
const start=guarded.indexOf('        emit(&json!({"id": id, "type": "phase", "phase": "running"}))?;\n        if let Err(error) = vm.invoke_main');
const end=guarded.indexOf('        emit(&json!({"id": id, "type": "worker-stage", "stage": "execution-complete"}))?;',start);
assert.ok(start>=0&&end>start);
assert.equal(diagnostic.slice(0,start),guarded.slice(0,start));
assert.ok(diagnostic.endsWith(guarded.slice(end)));
assert.equal(diagnostic.split("vm.invoke_main(&[] as &[&str]).await").length,guarded.split("vm.invoke_main(&[] as &[&str]).await").length);
assert.equal(diagnostic.split('execution_profile_checkpoint("bountyforge-guest-main")').length,2);
assert.ok(diagnostic.indexOf('execution_profile_since(checkpoint)')>diagnostic.indexOf('let execution_result = vm.invoke_main'));
assert.ok(diagnostic.includes('if let Err(error) = execution_result {\n            return report_vm_error(id, &vm, error).await;'));
assert.throws(()=>patchGuestExecutionProfile(diagnostic),/anchor changed/);
assert.throws(()=>patchGuestExecutionProfile(guarded.slice(0,start)+guarded.slice(end)),/anchor changed/);
if(out)writeFileSync(out,guarded);
console.log(JSON.stringify({pin:"bbdaa31e1c0761cb10c019d67e80d3484429f4e0",coldSha256:sha(cold),primeSha256:sha(prepared),guardedPrimeSha256:sha(guarded),guestDiagnosticSha256:sha(diagnostic),sourceChecks:"passed",wasmCompiled:false},null,2));
