# Java standard file-manager reuse (experimental)

Ristretto's embedded CompilerBridge creates and closes a StandardJavaFileManager for every compile even when the compiler VM is reused. JDK 21's JavaCompiler API recommends sequential reuse to allow archive caching. This is an A/B candidate, not a claim that file-manager initialization is the measured dominant subphase.

Use a **separate disposable pinned Ristretto checkout**; the build restores its bridge source/classes. Never point this experiment at a personal upstream worktree.

Native parity (clean upstream source, JDK 21):
~~~sh
node compiler-browser/java/file-manager-probe.mjs /path/to/clean/ristretto
~~~

Candidate build: use existing configuration B flags, pinned bbdaa31 and the verified cached JDK image, plus BOUNTYFORGE_JAVA_REUSE_FILE_MANAGER=true. A Rust rebuild is required because the bridge class files are embedded. BOUNTYFORGE_BRIDGE_JAVAC may point to the JDK 21 javac. The runtime cache stamp incorporates the modified bridge source and class bytes. Unset the flag to restore the original bridge; rebuild the WASM if the stamp differs.

The patch only retains the standard manager for the exact fixed browser options (-proc:none, -g). New compilation tasks, source objects and output maps are created for every request. Failed compilation, different options, or 20 uses discard the retained manager. Student execution remains in disposable workers. Nothing is enabled in production.

Compare candidate against configuration B on identical distinct sources, not class-cache hits. Record cold/warm latency, failure rate, memory, invalid syntax recovery and isolation. Require a measured improvement and unchanged correctness before adoption. Run the normal security and browser matrix; native parity alone does not certify WASM.

## Native evidence (2026-12-13)

OpenJDK 21.0.12.1 (Linux): compiled baseline and candidate bridges using `javac --release 8`, then ran the same Java parity driver in separate native JVMs. Both produced 31 result records; a byte-for-byte comparison of the status/class-byte records passed. The upstream source and patch used in the native check match Git blob hashes `c9d5fbe7d0f2287c331333ef8a1cd1eec60260ea` and `ea326a62fa8383193bdcdd4d59eefc865ea3ba77`. Coverage: 25 changed-source compiles, removed nested-class output, invalid syntax, recovery, changed options and restored options. The driver was copied to the local test environment because repository cloning was unavailable. This is not browser parity, WASM build certification or performance evidence.
