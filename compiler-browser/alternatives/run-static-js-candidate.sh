#!/usr/bin/env bash
# Local research only; never deploys or changes CSP.
set -euo pipefail
if [[ $# -ne 4 ]]; then
  echo "Usage: bash $0 PINNED_TEAVM_CHECKOUT VERIFIED_JAVA21_SDK NATIVE_ORACLE NEW_RESULTS_DIR" >&2
  exit 2
fi
repo=$(cd "$(dirname "$0")/../.." && pwd)
checkout=$(realpath "$1")
sdk=$(realpath "$2")
oracle=$(realpath "$3")
out=$(realpath -m "$4")
[[ ! -e "$out" && -f "$sdk" && -f "$oracle" && -x "$checkout/gradlew" ]] || { echo "Invalid build inputs or output already exists" >&2; exit 2; }
[[ "$(git -C "$checkout" rev-parse HEAD)" == "87a3a42e47e593bf8f2e8dd5aea341df157a04df" ]] || { echo "Wrong TeaVM revision" >&2; exit 2; }
[[ -z "$(git -C "$checkout" status --porcelain --untracked-files=no)" ]] || { echo "Use a clean isolated checkout" >&2; exit 2; }
expected=$(printenv BOUNTYFORGE_TEAVM_SDK_SHA256) || { echo "Supply previously verified SDK SHA-256" >&2; exit 2; }
[[ "$(sha256sum "$sdk" | cut -d' ' -f1)" == "$expected" ]] || { echo "SDK checksum mismatch" >&2; exit 2; }
cd "$repo"
(cd "$repo/compiler-browser" && node --input-type=module -e 'await import("playwright")')
node --input-type=module -e 'import {readFileSync} from "node:fs";import {validateOracle} from "./compiler-browser/java/java-parity-fixtures.mjs";console.log("Native oracle fixtures:",validateOracle(JSON.parse(readFileSync(process.argv[1],"utf8"))).length)' "$oracle"
mkdir -p "$out"
exec > >(tee "$out/session.log") 2>&1
echo "Research branch $(git rev-parse HEAD)"
node compiler-browser/alternatives/build-teavm-js-probe.mjs "$checkout" "$sdk" "$out/candidate"
export BOUNTYFORGE_TEAVM_DIST="$out/candidate"
export BOUNTYFORGE_TEAVM_BACKEND=js BOUNTYFORGE_TEAVM_COMPILE_ONLY=false BOUNTYFORGE_BROWSER=chromium BOUNTYFORGE_REPETITIONS=2
unset BOUNTYFORGE_TEAVM_SDK BOUNTYFORGE_NATIVE_ORACLE
export BOUNTYFORGE_TEAVM_REUSE=false BOUNTYFORGE_REPORT="$out/fresh-smoke.json"
node compiler-browser/alternatives/teavm-probe.mjs
export BOUNTYFORGE_TEAVM_REUSE=true BOUNTYFORGE_REPORT="$out/reuse-smoke.json"
node compiler-browser/alternatives/teavm-probe.mjs
node --input-type=module -e '
import {readFileSync} from "node:fs";import assert from "node:assert/strict";
const [a,b]=process.argv.slice(1).map(p=>JSON.parse(readFileSync(p,"utf8")));
for(const r of [a,b]){
 assert.equal(r.complete,true);assert.equal(r.backend,"js");assert.equal(r.strictCsp,true);assert.equal(r.compileOnly,false);
 assert.equal(r.evidence.length,8);assert.ok(r.evidence.every(e=>e.pass&&!e.phases?.some(p=>p.name==="csp-violation")));
 assert.equal(r.evidence.filter(e=>e.nativeVerified).length,6);
}
assert.equal(a.inventorySha256,b.inventorySha256);assert.equal(a.sdkSha256,b.sdkSha256);
assert.ok(a.evidence.every(e=>e.sessionReused!==true));
assert.ok(b.evidence.some(e=>e.nativeVerified&&e.sessionReused===true),"No actual compiler reuse");
console.log("Strict-CSP smoke and reuse gates passed");
' "$out/fresh-smoke.json" "$out/reuse-smoke.json"
# Fail quickly on the known regression family before the full differential run.
export BOUNTYFORGE_TEAVM_LAMBDA_DIAGNOSTIC=true
export BOUNTYFORGE_TEAVM_REUSE=false BOUNTYFORGE_REPORT="$out/lambda-fresh.json"
node compiler-browser/alternatives/teavm-probe.mjs
export BOUNTYFORGE_TEAVM_REUSE=true BOUNTYFORGE_REPORT="$out/lambda-reuse.json"
node compiler-browser/alternatives/teavm-probe.mjs
unset BOUNTYFORGE_TEAVM_LAMBDA_DIAGNOSTIC
export BOUNTYFORGE_NATIVE_ORACLE="$oracle" BOUNTYFORGE_PARITY_OFFSET=0 BOUNTYFORGE_PARITY_COUNT=250 BOUNTYFORGE_REPORT="$out/parity.json"
node compiler-browser/alternatives/teavm-probe.mjs
node --input-type=module -e '
import {readFileSync,writeFileSync} from "node:fs";import assert from "node:assert/strict";
const r=JSON.parse(readFileSync(process.argv[1],"utf8"));
assert.equal(r.complete,true);assert.equal(r.selected,250);assert.equal(r.evidence.length,250);
assert.ok(r.evidence.every(e=>e.pass&&e.nativeVerified&&Number.isFinite(e.elapsedMs)&&!e.phases?.some(p=>p.name==="csp-violation")));
assert.equal(new Set(r.evidence.map(e=>e.fixtureSha256)).size,250);
const warm=r.evidence.filter(e=>e.sessionReused===true).map(e=>e.elapsedMs).sort((a,b)=>a-b);
assert.ok(warm.length>0);
const summary={scope:"browser compilation plus native reference execution only",nativeParity:250,inventorySha256:r.inventorySha256,sdkSha256:r.sdkSha256,oracleSha256:r.oracleSha256,warmSamples:warm.length,warmP50Ms:warm[Math.ceil(warm.length*.5)-1],warmP95Ms:warm[Math.ceil(warm.length*.95)-1],productionApproved:false};
writeFileSync(process.argv[2],JSON.stringify(summary,null,2)+"\n");console.log(summary);
' "$out/parity.json" "$out/summary.json"
echo "Candidate compile-only gates passed. Ristretto browser execution certification still required."
