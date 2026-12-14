# Diagnose the remaining 20 failed fixtures without rebuilding

Reported commit 6d52f114 results: static JS build passed, strict CSP fresh/reuse smoke 16/16, 230/250 positive native-reference executions, all ten Stream and ten Optional variants unavailable, zero CSP violations. These are browser compilation plus native execution results, not Ristretto browser execution or measured latency.

First read the existing failed parity report:
    node compiler-browser/alternatives/summarize-teavm-failures.mjs /path/to/results/parity.json

Then run the 18-case lambda isolation matrix on the already built, verified candidate directory. No Gradle needed:
    unset BOUNTYFORGE_NATIVE_ORACLE BOUNTYFORGE_TEAVM_SDK
    export BOUNTYFORGE_TEAVM_DIST=/path/to/results/candidate
    export BOUNTYFORGE_TEAVM_BACKEND=js
    export BOUNTYFORGE_TEAVM_COMPILE_ONLY=false
    export BOUNTYFORGE_TEAVM_LAMBDA_DIAGNOSTIC=true
    export BOUNTYFORGE_TEAVM_REUSE=false
    export BOUNTYFORGE_REPORT=/tmp/lambda-fresh.json
    node compiler-browser/alternatives/teavm-probe.mjs

Repeat with reuse=true and a new report path. Exit 1 is expected if any failing path reproduces. Preserve the report. The matrix distinguishes lambda expressions, typed/block/captured lambdas, custom functional interfaces, anonymous classes, method references, direct library APIs, and the two original chained expressions. All expected outputs are independent of the browser compiler. If only lambda expression fixtures fail, diagnose javac lowering or inference; if no-lambda controls fail, inspect platform API loading instead. If only reuse fails, inspect compiler reset semantics. Do not rewrite student source or bypass library operations. Do not patch until the actual exception/stack and matrix point to a cause.

The original suite already contains a passing Integer::sum method reference in linked-map fixtures, so broad claims of missing invokedynamic support are premature. No source-semantic change, production deployment, external compiler, or main merge.
