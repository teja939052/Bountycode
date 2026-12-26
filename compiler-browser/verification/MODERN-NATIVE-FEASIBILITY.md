# Modern compiler latency experiment (2026-12-24)

## Decision and boundaries

Use a hybrid as the **candidate** architecture: retain the existing
browser-first, verified practice runtime (including all official assessment
boundaries), and evaluate an already-warm, explicitly selected remote native
sandbox for fresh source when browser runtime initialization is the limiting
factor. Do not silently upload student source or stdin. Reuse the existing
compiler service / Piston lane; no new public endpoint, production switch,
remote deployment, or grading authority change is in this checkpoint.

Important: the native proof below is not a sandbox or a service. It accepts
only built-in trusted fixtures. On this executor the independent bubblewrap
namespace probe is blocked by the host (NETLINK_ROUTE operation not
permitted). Never enable a direct host subprocess API to attain a latency
number. A native service requires a separate verified security boundary,
including compile isolation, per-job writable filesystem, no egress, CPU,
memory, PID and output bounds, cancellation, and fresh guest state. Keep
immutable build artifacts in a read-only version-bound image. Use the
existing remote sandbox when certified, not an unverified replacement.

## Browser change

Preview `53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3`
inherits the verified Java SDK preview. The Pyodide loader now starts
instantiating the already verified Wasm module without first waiting for the
pristine image bytes. The expected pinned image length configures memory;
image restoration still requires the complete verified bytes. The ordinary
upstream loader branch is preserved. A corrupted Wasm binary was rejected;
a corrupted pristine snapshot caused a real clean interpreter fallback,
with correct stdout and fresh state on the following edited run.

Same-day parent cold run: 1,413.4 ms; candidate cold runs: 1,254.3 and
1,385.6 ms. Edited repeat p95: 471.9 ms parent; 475.6 and 607.8 ms
candidate (10 and 3 repetitions, respectively). These limited observations
suggest a cold improvement, not a repeat-execution improvement.
This does not make arbitrary browser first runs subsecond. The opt-in
version remains local; 119 inventory entries verified.

## Native compute-only proof

The benchmark builds an actual GCC 14 precompiled iostream header and an
OpenJDK 21 dynamic CDS archive using only trusted toolchain initialization.
It verifies that GCC consumed the PCH (compiler -H output) and that
javac actually loaded compiler classes from the dynamic CDS archive.
Each timed sample creates a new working directory, compiles distinct
source (or runs the fresh CPython interpreter), then starts a separate
native process, reads changing stdin, checks exact stdout and a fresh
static/global-state counter. Two rounds of 15 samples per language
per mode ran with no application-output caching. The second round also
checked real syntax-error diagnostics in each language.

Optimized p95 in milliseconds (round 1 / round 2):
- C: 53.0 / 46.5
- C++: 232.3 / 230.9
- Python: 25.8 / 24.2
- Java: 647.9 / 835.2

All 120 optimized samples across both rounds completed below 1,000 ms.
These are **native compute only**, sequential trusted small programs,
with the filesystem cache and PCH/CDS archives already prepared,
not cold infrastructure, API or network measurements, forced-empty
OS caches, concurrency qualification or full language parity. C++ uses
the same C++17/no-exceptions option as the browser toolchain in this
experiment; the PCH only accelerates matching headers/options. Larger
programs are not expected to have the same bound.

Java uses the real JDK compiler module (source/target 21, no annotation
processing), then a distinct JVM. No student bytecode or Java heap is
stored in the CDS artifact. CPython and C baseline and optimized commands
are identical; their differences are measurement variation, not an
additional optimization. The native PCH and CDS artifacts depend on the
actual installed toolchains and are regenerated during the proof.
Do not treat their recorded SHA-256 values as cross-machine reproducible.

## Reproduction

```sh
python3 compiler-browser/benchmark-native-cds-pch.py
node compiler-browser/repack-python-overlap-instantiation-preview.mjs PARENT CANDIDATE
node compiler-browser/verify-package.mjs CANDIDATE
BOUNTYFORGE_WARM_RUNS=10 BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 BOUNTYFORGE_EDIT_EACH_RUN=true BOUNTYFORGE_SEMANTIC_EDITS=true BOUNTYFORGE_REQUIRE_PYTHON_MODULE_HIT=true node compiler-browser/benchmark-local-runtime.mjs CANDIDATE python
BOUNTYFORGE_TAMPER_PYTHON_WASM=true node compiler-browser/benchmark-local-runtime.mjs CANDIDATE python
BOUNTYFORGE_TAMPER_PYTHON_SNAPSHOT=true BOUNTYFORGE_WARM_RUNS=1 BOUNTYFORGE_EDIT_MS=0 BOUNTYFORGE_FIRST_LEAD_MS=0 node compiler-browser/benchmark-local-runtime.mjs CANDIDATE python
```

The native script exits nonzero when the optimized small-fixture p95
exceeds 1,000 ms. The next acceptance gate must measure the authenticated
student-facing request including sandbox startup/queue, TLS, transit
and browser output, near the user, under concurrency. No security
exception to make the gate pass.

## Technical references

- https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html — dynamic CDS
- https://gcc.gnu.org/onlinedocs/gcc/Precompiled-Headers.html — PCH validity constraints
- https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/instantiateStreaming_static — browser Wasm instantiation
- https://cheerpj.com/compatibility/ — alternative browser JVM, not integrated;
  compatibility claims are not a startup benchmark, and licensing, network and
  guest isolation must be evaluated before consideration.
