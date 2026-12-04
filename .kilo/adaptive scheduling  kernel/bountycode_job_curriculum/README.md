# BountyCode job curriculum — research and scenario extension

This is an original draft extension, not a finished curriculum. 36 authored scenario lessons, 72 questions, shared React interaction page, server-side pure state machine, and curriculum_targets.json (coverage targets, not audited existing coverage). All draft lessons UNVERIFIED/UNPUBLISHED. No company question provenance or job guarantee.

## Integration
Copy runtime.py as scenario_runtime.py and lessons.json alongside it into backend/app/services/learning_studio; copy ScenarioPage.tsx and scenario.css into the existing studio component folder. The runtime locates lessons.json relative to itself. Integrate with the existing authenticated closed-preview workshop transport/store, not a new canonical evidence writer. The existing WorkshopStore currently imports fixed start/act/view functions; parameterize those three callables with defaults preserving workshop behavior, instantiate for scenario runtime only, and reuse existing owner/TTL/idempotency protections. Expose a separate explicit scenario catalog/start/action under the same disabled learning_studio feature flag, with server seeds and public view only. Wire ScenarioPage's view/send to this transport, retaining a stable idempotency key for retry and rejecting stale responses. Do not send private lesson JSON to the browser. Do not replace existing lesson renderers. No production publish or mastery. Integration code for routes/transport is not included and must be tested in repo.

## Research basis (accessed 2026-12-04)
- https://brilliant.org/ — visual guided tutoring, adaptive review; use original content and visuals.
- https://cs50.harvard.edu/x/syllabus/ — algorithmic thinking, assignments and capstone.
- https://exercism.org/ — language-specific practice and feedback.
- https://leetcode.com/studyplan/top-interview-150/ — organized interview practice.
- https://fullstackopen.com/en/ — practical web development; noncommercial license, do not copy materials into paid product.
- https://prepinsta.com/ — Indian company-specific preparation and broader placement domains.
- https://csed.acm.org/knowledge-areas/ — broad CS knowledge coverage.
- https://www.tcs.com/careers/india/tcs-all-india-nqt-hiring — 2026 hiring pattern, not universal future blueprint.
- https://www.accenture.com/in-en/careers/explore-careers/area-of-interest/journey-to-accenture — applied technical assessments; no invented fixed test format.

## Verification and gaps
Run python -m unittest -v in this directory. Tests cover wrong prediction, repair, hint cap, correct prediction, transfer and review for each lesson across 10 seeds. Tests are state-machine checks, not independent expert validation of content. ScenarioPage uses Web Animations API, not Three.js; no frontend build or browser test performed. These are fixed authored scenarios, not compiler-backed or dynamic dialogue; Captain Byte feedback is contextual authored text. The second question is a distinct authored transfer item, not necessarily psychometrically validated transfer. Full curriculum mapping, lesson writing, projects, real code execution, canonical skill mapping, durable sessions, interview scoring, company provenance and human review remain outstanding. Existing 151 engines and 32 workshops are not included or replaced. No GitHub edits made.
