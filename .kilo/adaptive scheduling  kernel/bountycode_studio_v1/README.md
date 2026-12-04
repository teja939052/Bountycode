# BountyCode Learning Studio — batch 01

A portable reference implementation written for the existing BountyCode React/FastAPI architecture. It is **not a production drop-in replacement**. It does not modify the GitHub repository, use the production database, or call an AI provider.

## Run

Python 3.10+; no third-party dependencies for the preview.

```sh
python demo.py
```

Open http://127.0.0.1:8766 in your browser. The preview uses ephemeral in-memory sessions bound to loopback. Do not expose it publicly. Restart loses progress. The six families are Stack, Queue, Binary search, Insertion sort, BFS and Successive percentages.

```sh
python -m unittest discover -s tests -v
python tests/http_smoke.py  # stop demo.py first
node --input-type=module --check < frontend/studio.js
```

Optional browser smoke (start demo first): `pip install playwright`, `python -m playwright install chromium`, `python tests/browser_smoke.py`. This was attempted in the authoring environment but Chromium navigation was blocked by administrator policy; no browser pass or screenshot is claimed.

## File ownership

- `backend/engine.py`: pure simulation transitions, public scene projection, seeded practice generation, exact integer answers, modeled error predictions, discriminating probes.
- `backend/session.py`: reference teaching policy. Exploration, challenge, probe, repair, fresh unassisted challenge, review. Assistance is tracked; an assisted correct answer cannot increment the independent success count. Difficulty increases on unassisted success. It is **not** the canonical BKT/mastery/SRS/orchestrator.
- `frontend/studio.js`: shared SVG scene renderer, controls, focus workspace, contextual coach and state-driven Web Animations API. No external JS packages. `StudioBridge.tsx` is a React lifecycle adapter with injected transport. CSS is scoped to `.bc-studio`.
- `content/draft_variants.json`: 1,060 unique prompt strings across six activity families. They are generated variants, not distinct conceptual objectives, not company-sourced questions. No trust promotion. Do not ship this file in the browser bundle: it contains private answers. `skill_hint` is advisory and must be mapped to existing canonical IDs.
- `content/pattern_backlog.json`: planned 30 pattern families; only listed implemented sub-capabilities are actually included. Not an implemented curriculum.

## Integration into plus-work (source inspected during authoring)

Copy `backend/engine.py` and `backend/session.py` into an isolated package under `backend/app/services/learning_studio/` (include `__init__.py`); copy frontend JS, CSS, declaration and React bridge into `frontend/src/components/learning/studio/`. Do not overwrite existing files wholesale. Keep `demo.py` and private question data outside deployed frontend. Start with a feature-flagged preview route, then embed the canvas in the existing lesson workspace instead of adding a second primary navigation.

Current source findings: `InteractiveLaboratoryPage.tsx` shows a placeholder for `publicView`; its controls submit generic `submit` payloads. `lessonRuntime.ts` currently exposes startSession, submitInteraction, getSimulationView, getContent. The backend `InteractRequest` has a fixed field list and cannot accept arbitrary studio commands as-is. `lesson_runtime.py` puts public simulation state in `private_data` and then strips that field. These are concrete adapter boundaries, not a reason to replace the canonical runtime.

### Transport contract

The supplied React bridge accepts `transport(path, body)`; pass a stable memoized function. The preview paths `/api/start` and `/api/action` are logical commands, not production URLs. The transport must map them to authenticated canonical lesson-runtime operations. The expected response is `session` plus `backend.session.view(state)`. The UI never receives private task answers, hypotheses' predicted answers, or history of hidden tasks. `session` must be the existing durable session identifier in production. Do not accept a client user ID. Resolve family from the trusted lesson definition, not arbitrary student-selected metadata.

Use an explicit validated command schema (action enum, typed payload, current step/session revision, idempotency key). Keep the private studio state under the current lesson session's simulation state, with transactional ownership and concurrency checks. Use `act` only after validating the current server-owned phase and activity. Return `view` in a dedicated public DTO, not private_data. Treat a duplicate command as replay of the original result; reject stale or conflicting commands. Do not count exploration as assessment attempts. Store server-generated seeds, encounter IDs, and content versions. Use existing trusted fixture policies for testing; production requires TRUSTED + PUBLISHED. For scored independent answers, call the canonical evidence writer once in the same transaction, using its existing score scale and assistance/novelty rules. Never translate the preview difficulty or success count into mastery or readiness. The canonical orchestrator remains the sole next-action owner; the reference policy proposes within-lesson activities, not cross-domain recommendations.

The React bridge is not compiled against the repository here. Use the existing `requestWithRetry` transport only after defining the backend contract. Do not retry mutations without durable idempotency. The preview intentionally has no auth, database, rewards, company mocks, or arbitrary natural-language chat. Captain Byte is a bounded coach that derives explanations from current activity values; arbitrary doubts need a separate grounded tutor capability, optionally using the existing provider.

### Release acceptance

- Render all six scenes in the actual React lesson player, no placeholder text or fake controls.
- Test keyboard, touch, reduced motion, mobile, desktop, network failure and resume.
- Verify unauthorized access, stale revision, retry after rollback, duplicate commands, hidden answers, and durable evidence.
- Validate every generated family against an independent oracle and review the educational quality. Existing unit tests check internal task consistency, not independent verification of all generated questions.
- Keep the 1,060 draft variants out of student serving until mapped, reviewed and approved.

## Known limitations

The SVG renderer uses a fixed set of six scene types, not a general-purpose scene compiler. It animates entry and position changes; not every operation has a dedicated exit animation. Insertion sort uses adjacent swaps and displays magnitude bars (negative values are labeled but not plotted on a signed axis). BFS uses two small connected graph topologies; its draft bank contains only 60 distinct prompts. The three difficulty levels do not increase complexity uniformly across all families. Hints have two levels (nudge, worked explanation); the second is explicitly assisted. The error models cover only known alternatives; an unmatched answer remains uncertain. The reference teaching policy is intentionally bounded and cannot infer arbitrary student intent. No claim of production readiness, full curriculum, or 30 completed patterns is made.
