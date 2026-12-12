# Golden learning standard — December 12, 2026

Status: approved teaching direction, implementation and content review in progress. Preserve the six-section shell and canonical learning engine; no separate mastery writer. Reference: founder-approved HashMap prototype and subsequent feedback.

## Teaching and presentation
- Kestrel is the existing bird, not DOOM. Do not make a chatbot or speech bubbles the primary teaching surface. Keep optional assistance and accessible narration.
- Onboarding may collect a preferred starting mode once; each lesson exposes Learn from zero, Deep dive, Quick revision, switchable without resetting learner evidence. Do not treat self-reported experience as mastery.
- Begin with why the concept matters; explain all unfamiliar prerequisites in context. Provide explicitly labeled, accurate interview definitions with high-contrast dark text on light surfaces. Provide worked examples, narrate causal changes, then let the student predict and manipulate independently.
- Beginners see just the necessary state. Deep dive reveals relevant actual logical memory/state transitions, representation, complexity and implementation tradeoffs. Use language-specific semantics, explicitly label illustrative addresses, avoid pretending object sizes or layouts are portable. Quick revision condenses explanations and adds fresh, more demanding independent assessment. No mandatory memory view for non-memory topics.
- Use MemoryCell detailLevel basic, bytes, address where useful. Existing callers default to address for compatibility. New beginner lessons explicitly request basic; show byte sizes only when valid and relevant.
- GSAP timelines must animate real causes: curved key routing, token movement, synchronized code, changes in ownership or state, not decorative boxes. Prefer thin 1–2 px strokes, restrained curves, clear text, meaningful colors, stable objects, smooth easing and deliberate pauses. Keep semantic state authoritative; animation does not grade. Clean up timelines on replay/unmount. Seek/replay should reproduce identical snapshots; reduced motion shows the same final state and explanation.
- White shell, dark readable foreground, semantic color in teaching worlds. Test 360px mobile and desktop, keyboard controls, 44px touch targets, zoom, reduced motion, speed/replay, long strings and empty/invalid input. Avoid relying on color alone. Do not force every lesson into the same number of steps or graphics.

## Sequence and checkpoints
Start computational thinking, programming, expressions, control flow, functions, arrays/memory, DSA patterns, OOP, then CS fundamentals; aptitude, reasoning, verbal and further specialization remain planned. The presentation order is not a replacement for canonical prerequisite IDs.
- Every lesson has a formative prediction/experiment and an independent check where appropriate; do not reuse a guided answer as independent evidence.
- Every ten concepts insert a cumulative checkpoint; shorter five-concept checkpoints may be added at natural boundaries. Beginners need not be timed. Experienced students may take a fresh diagnostic and revise weak skills rather than repeat mastered material.
- On a failed checkpoint, use skill-specific evidence to route to repair and a distinct retest. Do not automatically reset all ten concepts. Timed placement OAs are appropriate after foundations; avoid asserting employer provenance without sources.
- Keep answer keys on the server for scored items. Authoring drafts are never public runtime data. Release requires canonical skill/assessment bindings, distinct question-family checks, independent review, versioned TRUSTED + PUBLISHED status, backend validation, frontend typecheck/build/test and actual browser/mobile inspection. Kestrel and visualization components do not write mastery.

## Batch 001
batch-001.json contains 100 concept-specific authoring cards and ten cumulative checkpoint drafts. These are intentionally not canonical lesson packages, have no assessment references, and must not be served to students. The deep-dive/revision requirements are briefs, not completed advanced assessments. Map to existing canonical skills rather than inventing duplicate IDs. Develop each card into a real lesson with authored prerequisite material, deterministic trace, experiment, language variants where applicable, fresh private assessment and misconception-specific retest before release.

## Integration status
CaptainConcept: optional Kestrel in explanation, larger dark teaching text.
MemoryCell: opt-in progressive detail; existing behavior retained.
HashTableLab: local depth selector, clear definition, string-hash explanation and real GSAP route primitive; get actually compares stored keys within computed bucket. Logical simulation only; not Java or native memory execution.
Remaining: shared persisted mode and diagnostic, explicit mode-aware call sites, richer domain animations, full language-aware deep-dive traces, fresh advanced assessments, runtime wiring of all 100 drafts and all checkpoint assessments, browser/CI verification. Do not publish or deploy merely because the authoring batch exists.

## Founder release requirement — production readiness, not draft volume

Stop expanding the draft backlog until existing batches are implemented and verified. Authoring IDs, storyboards, formative previews and structural checks do not establish release readiness. Track each concept separately through implementation, canonical binding, assessment, review, and release; no count may combine draft and released lessons.

For a release candidate, run the existing canonical package validator with explicit registry and strict inputs from the backend directory:
```sh
python -m app.tools.validate_curriculum app/content/lesson_packages --skills app/content/skill_contract.json --release-check
```
This command is a structural gate only. It must not substitute for content trust/publication checks, private assessment resolution, question-family independence, real compiler execution, frontend build, mobile/desktop browser tests or learning-effectiveness review. Failures block release. Never mark a missing or unexecuted test as passing.

Prioritize completing a small end-to-end vertical slice using existing lesson/assessment/planner contracts, then convert the remaining authored records in verified batches. Retain the existing branch workflow; do not merge or deploy solely on the basis of authored volume. 
