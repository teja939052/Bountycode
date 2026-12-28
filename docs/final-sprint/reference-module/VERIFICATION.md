# Reference fixture verification — 2026-12-28

Executed in isolated scratch, Python 3 and OpenJDK 21.0.13. No production application, database, secrets, student data or arbitrary learner code.

```
$ python3 test_reference.py
test_actual_jdk_ast_diagnostics_and_output (__main__.Check.test_actual_jdk_ast_diagnostics_and_output) ... ok
test_authored_reference_contract (__main__.Check.test_authored_reference_contract) ... ok
test_independent_and_repair_families (__main__.Check.test_independent_and_repair_families) ... ok
test_trace_oracle (__main__.Check.test_trace_oracle) ... ok

Ran 4 tests in 27.975s
OK
```

Actual pinned Pydantic schema from 54b9fd89305044c958eb23fb83506d96b73d33eb plus extracted genuine curriculum registry tuples (INSTRUCTIONAL_INTENT, SIMULATION_ENGINE_TYPES, WIDGET_TYPES) was run with pydantic 2.13.4 using an isolated skill subset verified against existing for-loop/nested-loop package files: PASS, 8 activities, no structured validator errors. This is not a full app import or complete curriculum graph check.

JDK test used genuine Trees and JavacTask source positions for nested loop conditions; actual error diagnostic for missing semicolon; actual source-launcher outputs compared against independent Python oracle for normal, off-by-one and five dimensions including empty boundaries. No runtime grade, external submission, production release, or CI certification was made.

Still required: actual repository backend and frontend schema/action contract validation; real runtime integration, browser visual correctness, authentic AST/trace for learner code, official sandbox and hidden-test grading, PostgreSQL ownership/idempotency/repair/retest/mastery/SRS integration, human review and trust approval. The fixture remains reference-only, not a certified lesson.
