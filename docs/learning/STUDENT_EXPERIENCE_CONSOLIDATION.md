# Learning branch consolidation — 2026-12-11

Production base: 3cd86fe24de039669aa8db808a1581641d94f1ec (deployed redesign and startup correction).
Previous learning head: 6a8c7b2b8716f27369d6265ad24639ea804380d6.
Reconciled integration: dc3fee3c741f3f8f854ec5ef7c88564fc3bb4c38.

The existing student redesign, security changes, cognitive repair runtime, evidence and reward writers, and the four new topic-specific ordinary lesson experiments now share one development history.

## Integration decisions

- Preserve discriminating probes and targeted guided/transfer/delayed retrieval, along with reviewed context check reservations and exposure history.
- Preserve canonical reward ownership: correct ordinary/context checks use the existing idempotent writer; guided exercises never grant mastery or XP; targeted probe workflow retains its earlier no-reward policy.
- Do not allocate a second repair protocol for an active mission. Targeted repair catalogue excludes ongoing cognitive protocol sessions, and cognitive advance refuses an available or active targeted follow-up. Exhausted targeted pathways may fall back to reviewed cognitive repair if available.
- Present one actionable repair step per mission in today's planner; avoid simultaneous ordinary assessment scheduling for that skill.
- Keep the white/green redesigned LessonPlayer, exact lesson-specific experiments, and generic skill experiments in one renderer.
- Existing release, ownership and fresh evidence gates remain in force. No draft lesson or question is promoted.

## Verification

GitHub tree comparison and guarded merge anchors succeeded. Added isolated-PostgreSQL regression assertions for competing repair paths and no guided XP. These new tests are not yet executed. Repository checkout is unavailable in the assistant environment (DNS failure), so full Python compile/import, PostgreSQL integration, frontend typecheck/build, mobile/browser rendering and end-to-end learning/reward validation remain release blockers. Do not merge this development branch to production until those checks pass.

The locked target remains 2,050 verified, integrated learning units, not the raw draft count. Curriculum semantic review, exact mapping, appropriate visual interaction, independent assessment and production publication still need individual verification.
