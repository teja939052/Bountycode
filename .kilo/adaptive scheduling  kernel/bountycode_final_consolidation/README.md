# BountyCode — final curriculum consolidation (closed-preview edition)

**Baseline:** repository `teja939052/Bountycode`, `plus-work`, commit `cf222067` inspected via GitHub. This package is a complete local draft workspace, not a production release, not 3,900 full lessons, and not a guarantee of job placement. No changes were pushed to the repository by the author of this package.

## What is included

- All 327 target topics from the earlier 16-domain coverage inventory have at least one explicit executable or authored activity binding. 410 mapped activity visits in a complete pass through the inventory (some resources recur across related topics). This is initial coverage, not comprehensive mastery of each topic.
- 162 model families (all original 151 plus 11 new deeper experiments). New: MST, LCS, edit distance, trie prefix search, Fenwick range sum, modular exponentiation, monotonic deque, binary search on a feasible answer, permutation backtracking, lost-update/locking, read-committed transaction visibility. All have bounded inputs and server-computed frames; selected new laboratories have specialized SVG scenes; others use animated state tables.
- 209 authored scenario lessons (36 retained and 173 newly authored) with two questions each, explanations, shuffled choices, contextual feedback, two hints, assisted repair and a second application question. These are draft micro-lessons, not independently expert-reviewed full courses. Some retries revisit the same question and are explicitly assisted; not all second questions are validated transfer items.
- 32 retained construction workshops with shuffled fragments and debugging activities. Authored sequence checking is not arbitrary-code compilation.
- Single preview workspace: Today, Journey, Practice, Progress; searchable subject catalog, activity path, embedded labs, scenario and construction screens, timed original practice, company lenses, compiler practice, project briefs, interview rehearsal. Progress is local to the current browser visit; active server sessions are temporary. The preview does not replace the canonical navigation, planner, Captain Byte service, mastery, SRS, XP or readiness systems.
- 12 programming problem specifications, public examples and C/C++/Python/Java starter editors. Repo adapter calls the existing `/api/v1/compiler/execute` gateway. Standalone demo disables code execution. The live gateway was not tested; queued results are labeled queued, not graded. No hidden-test or automatic job-readiness claim.
- Seven project briefs with manual acceptance checks; eight interview rehearsals with authored follow-up questions and self-review rubrics. No arbitrary text scoring or LLM requirement.
- 20 company research targets; only two source-backed records: TCS's 2024–2026 cohort notice, and Accenture's general recruitment-process information. Remaining 18 are explicitly research-required. No invented past questions, guaranteed employer eligibility or company-specific exam duration beyond the scoped official source. The timed practice uses original questions and a generic 90-second-per-item budget.
- Preserves the optional Three.js cuboid lab and Anime.js v4 transition code from the earlier package, plus existing SVG and Web Animations API renderers. New CSS is scoped, responsive and includes reduced-motion handling. Browser behavior and actual premium visual quality still require inspection.
- `review_only/`: previous four draft question files, 10,940 records in total, 10,892 exact whitespace/case-normalized distinct prompts, 48 duplicate occurrences. Original records preserved, no semantic dedup or human review claim. Also includes 78 earlier draft manifests. Keep these outside public assets and production serving.

## Local preview (no dependencies for backend)

Python 3.10+:

```
python demo.py
# open http://127.0.0.1:8772 in a normal local browser
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/http_journey.py
# Optional, after installing Playwright and its browser:
PYTHONPATH=. python tests/browser_e2e.py
```

The loopback demo has a deliberately local-only test identity header, no production authentication, no arbitrary code execution, no payment handling, no PostgreSQL. Never deploy it or expose it to other machines. Browser bare module imports for Three.js and Anime.js gracefully fall back to SVG/table and Web Animations; actual bundled integration needs installed packages. The demo serves only an explicit frontend file allowlist. Do not serve the source directory or `review_only`.

## Integration into `plus-work` (merge, do not blindly overwrite)

See `INTEGRATION.md` for exact file destinations and the release gate. The `backend/` directory contains the complete tested reference implementation with all earlier models and workshops; compare with the live branch and merge only intended changes. The new API is feature-flagged and authenticated using the existing `identity()` gate and owner-scoped `WorkshopStore`. Do not turn the flag on globally to test.

## Reproduction and tests

`build_content.py` regenerates `backend/lessons.json` and `backend/curriculum.json` from the original scenario file, human-readable topic binding inventory and newly authored draft lesson text. `generate_registry.py` regenerates the frontend executable registry directly from backend FAMILIES. Regenerate both after changing content/models. Source files remain reviewable and versionable.

`verification/` contains actual local unit, HTTP and browser-attempt logs. Final run: 47 unittest methods passed; 327 topic flows and 410 activity visits passed both state-machine and loopback HTTP integration; 2,567 HTTP requests passed (including 17 assessment selections, seven project and eight interview flows). New algorithm tests include 11 fixed fixtures and 800 independent comparison checks across seven model types. All 24 public coding examples checked against reference calculations. JS syntax and Python compilation passed. Browser navigation failed with `net::ERR_BLOCKED_BY_ADMINISTRATOR`; no browser test, repository typecheck/build, PostgreSQL, live compiler, or production auth pass is claimed. State-machine tests use known private answers in the harness, not learner solutions. No human content approval has been performed.

## Source-backed company records

Checked 2026-12-04. Official pages: https://www.tcs.com/careers/india/tcs-all-india-nqt-hiring (cohort-specific); https://www.accenture.com/in-en/careers/explore-careers/area-of-interest/journey-to-accenture (general). See `backend/company_lenses.py` for scoped facts and limitations. All other company entries are research candidates, not assertions of current vacancies or test patterns. Other original educational design ideas retain earlier benchmark attribution from the job curriculum package; no third-party lessons are copied.

**Important:** the coverage map closes unbound target rows, not all pedagogical or production gaps. Read `RELEASE_GATES.md` before any release decision. Every activity and question remains UNVERIFIED/UNPUBLISHED. Do not infer mastery, trust, job readiness or deployment readiness from this package.
