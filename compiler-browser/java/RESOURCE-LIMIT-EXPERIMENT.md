# Java resource-limit experiment and package hardening

Enable BOUNTYFORGE_JAVA_RESOURCE_LIMITS=true with split configuration B and the pinned bbdaa31 revision, in a disposable staging build checkout. This is opt-in; the baseline is unchanged except for package and host hardening. Reuse the verified JDK image, not the previous WASM build (Rust changes require recompilation).

Candidate managed budgets: compiler 256 MiB heap / 128 MiB metaspace, execution 64 MiB heap / 32 MiB metaspace. These are experimental choices, not measured mobile-safe limits or limits on all WASM, native or browser allocations. Do not deploy until normal fixtures, GC behavior and recovery are verified. No external execution fallback.

Run verify-package.mjs on the emitted package. It now rejects oversized, unlisted and non-regular files. Do not put certification reports in the package directory. The portable static host checks decoded URL segments and realpath containment under the approved subtree.

For staging resource checks use smoke.mjs with BOUNTYFORGE_MODE=java-security, BOUNTYFORGE_LANGUAGES=java, BOUNTYFORGE_JAVA_SPLIT_WORKERS=true and BOUNTYFORGE_JAVA_RESOURCE_LIMITS=true. Match other feature flags. Five tests cover controlled Java OOM, recovery, output bound, recovery and real execution timeout. If the VM hangs, traps or does not report OOM, the heap test fails. This is only a resource-limit subset; network/CSP enforcement, malicious-origin rejection, filesystem isolation, multi-tab memory and physical mobile certification are separate required gates. The runtime remains NO-GO.
