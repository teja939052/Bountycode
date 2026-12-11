# Student experience consolidation checkpoint

Source redesign: 9e06811059844183ee18a8f64077f5e5c0805a4c.
Staged redesign + main merge: dabbf88152cdc8921c569627374e953938dae94a.
Intelligence base: 150f6c65d3fc3a9a95ebc9e14baa7bce3d2f4e54.

This commit imports reusable concept experiments, the guided trace renderer, badge artwork, offline cognitive catalogue tools and draft research assets. Ordinary lessons can show a formative concept experiment on the first explanation step when the existing foundation lab is not active. No new reward or mastery writer, independent assessment mode, release approval, or compiler dependency is introduced. Imported research documents describe the source branch, not a claim that its runtime is active here.

This is a selective transfer, not a completed three-way merge. The source redesign remains intact. Five shared files require semantic reconciliation before the full integration can be released:
- backend/app/routes/repair.py
- backend/app/services/daily_planner.py
- backend/app/services/released_assessment.py
- frontend/src/pages/IndependentAssessmentPage.tsx
- frontend/src/pages/RepairMission.tsx

Preserve server-owned evidence, reviewed question releases, ownership and fresh-transfer requirements. Reconcile the competing repair protocols before enabling the redesign runtime, and verify canonical reward ownership before enabling rewards. Draft research and lesson content must not be promoted by this merge.

Verification status: static tree and anchor checks only. Full Python/SQL integration, TypeScript, browser and build verification have not been run because repository checkout is unavailable in this environment. Do not deploy this checkpoint as a production release without those checks.
