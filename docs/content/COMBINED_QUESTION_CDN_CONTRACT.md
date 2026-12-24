# Combined question CDN contract — 2026-12-24

Selective integration of recovery HEAD `c152e9b0` and quality HEAD `ebaad81e`.
This is not a full history merge or a promotion to main.

## Public wire contract

- Legacy single-choice: common identity, prompt, difficulty, options.
- Coding: same common fields, `format: "code"`, no options.
- Both accept optional legacy `neutral` and, with explicit independent
  `neutral_sequence_approved: true`, one to sixteen reviewed neutral frames.
  The first frame must match the legacy neutral projection, ignoring only
  independently approved bounded coordinates or clock geometry.
- Private V2 bundles retain hint and solution sequences; only authorized
  formative encounter responses expose unlocked hints and post-answer solutions.
  Public pack fields, nested frames and shard identity are checked again by
  the browser. The existing coding editor requires server confirmation.
- Immutable objects, canonical topics, paged discovery, bounded caching
  and no-store manifest behavior remain in place.
- Shared playback: manual step, jump, play/pause/replay, 1.5× default speed,
  changed-cell highlighting, responsive diagrams and reduced-motion styling.

## Verification

`backend/tests/test_public_visual_sequence.py` exercises both formats,
negative cases, the actual exporter-to-HTTP-to-JavaScript loader boundary,
and a synthetic mixed 10,000-question / 2,000-lesson pack. It never writes
fixtures into the deployed public directory. Frontend tests exercise both
pages and the visual player while waiting for server confirmation.
The deployed verifier checks exact bytes, immutable cache policy and manifest
stability, and refuses redirects and non-HTTPS origins.

Run from backend when independently reviewed release sources exist:

```sh
python -m scripts.verify_public_content_release --min-questions 10000 \
  --min-lessons 2000 --min-visual-percent 100 \
  --origin https://bountycode-staging.pages.dev
```

Current real release check: NOT_VERIFIED, approval_manifest, 0 approved
questions and 0 approved lessons. Do not upload the synthetic test pack.
No public approvals, staging/production deployments, live database changes,
or private question content promotion are implied by this integration.
Quality-branch private draft archives are not merged by this contract patch;
they require source reconciliation and independent review before distribution.
