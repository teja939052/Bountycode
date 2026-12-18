# BountyCode

An interactive placement-preparation platform for engineering students, from beginner programming to independently demonstrated placement readiness.

## Current direction
Cresnel teaches through visual stories and experiments. BountyForge supports browser-first programming practice. A shared question, hint and solution runtime connects to diagnostic repair, mastery, spaced retrieval, progressive difficulty and company preparation. Targets: 2,000 structured lessons, 10,000 unique trusted questions and 20 company lenses. These are targets, not released inventory counts.

## Architecture
React/Vite frontend; FastAPI modular monolith; PostgreSQL/Supabase; Cloudflare delivery and lightweight edge where appropriate; isolated browser practice and trusted official judging. The modular-monolith, shared visual engine and global experience-control migration are in progress.

## Source of truth
Start with [founder vision](docs/FOUNDER_VISION_IMPLEMENTATION_CONTRACT.md) and [repository instructions](AGENTS.md). See [contributing](CONTRIBUTING.md) and [release controller](engineering/RELEASE_CONTROLLER.md). Historical instructions and reports are not current deployment configuration.

## Development
Use an isolated branch, the dependency manifests and current environment templates. Configure local/test PostgreSQL and auth without production credentials. The backend entry point is `app.main:app` under `backend/`; install dependencies from `backend/requirements.txt`. Frontend commands (from `frontend/`): `npm ci`, `npm run dev`, `npm run typecheck`, `npm test`, `npm run build`. Backend tests live in `backend/tests/`; follow the current CI workflow for database and integration requirements. Consult active deployment configuration and security/release docs before deployment. Do not expose credentials or run untrusted student code in the API process.
