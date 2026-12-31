# BountyCode

An interactive placement-preparation platform for engineering students, from beginner programming to independently demonstrated placement readiness.

## Current direction
Cresnel teaches through visual stories and experiments. BountyForge supports browser-first programming practice. A shared question, hint and solution runtime connects to diagnostic repair, mastery, spaced retrieval, progressive difficulty and company preparation. Targets (PRD J1): 2,200 teaching slots, 1,359 outcomes, 15,500 planned unique questions (7,950 formative / 7,550 independent), and 20 company lenses. All learning, DSA, aptitude, SQL, CS, weekly assessments, company mocks, correction, revision and progress are one adaptive learner journey, not isolated pages. These are targets, not released inventory counts.

## Architecture
React/Vite frontend; FastAPI modular monolith; PostgreSQL/Supabase; Cloudflare delivery and lightweight edge where appropriate; isolated browser practice and trusted official judging. The modular-monolith, shared visual engine and global experience-control migration are in progress.

## Source of truth
**Pinned product authority: [Final BountyCode PRD](docs/BOUNTYCODE_FINAL_PRD.md)** — complete A–Z curriculum, module and question system, compiler, DB, student experience, intelligence, Pro and founder tracking.

**Pinned visual authoring reference: [Java Foundations Notebook 01–05](docs/final-sprint/references/java-foundations-notebook.html)** (original blob `f979bf996579f291968d8d9cf2b37ead097a6415`). Follow [repository instructions](AGENTS.md) and [three parallel Codex execution prompts](docs/CODEX_EXECUTION.md). The PRD §0A is the locked connected architecture. See [contributing](CONTRIBUTING.md) and [release controller](engineering/RELEASE_CONTROLLER.md). Historical instructions and reports are not current deployment configuration.

## Development
Use an isolated branch, the dependency manifests and current environment templates. Configure local/test PostgreSQL and auth without production credentials. The backend entry point is `app.main:app` under `backend/`; install dependencies from `backend/requirements.txt`. Frontend commands (from `frontend/`): `npm ci`, `npm run dev`, `npm run typecheck`, `npm test`, `npm run build`. Backend tests live in `backend/tests/`; follow the current CI workflow for database and integration requirements. Consult active deployment configuration and security/release docs before deployment. Do not expose credentials or run untrusted student code in the API process.
