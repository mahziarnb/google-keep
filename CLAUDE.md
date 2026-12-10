> **MANDATORY: Before doing anything in this repository, run the `keep-project-workflow` skill** (`.claude/skills/keep-project-workflow/SKILL.md`). If skills are not available in your environment, open that file and follow it step by step.

# CLAUDE.md

Guidance for Claude (and any contributor) working in this repository.

## Project

"برگ" (Barg): a Persian, RTL, Google Keep-like note app. This repo is the **MVP**: clean, bug-free, presentable, and deliberately simple.

Stack: FastAPI + SQLAlchemy 2 Async + Alembic + PostgreSQL 16 (backend), Vue 3 + Vite + TypeScript + Pinia + Tailwind (frontend), Docker Compose with Caddy, a separate worker, and a one-shot migrate service.

## Sources of truth (in priority order)

1. `docs/NoteApp_MVP_SRS_v1.2 (3).docx`: requirements (FR, NFR, BR, UC). **Highest authority.**
2. `docs/noteapp_mvp_postgresql14_ddl.sql`: database schema (11 tables, 35 CHECK constraints).
3. `docs/noteapp_mvp_database_concurrency_documentation.md`: design for data, security, concurrency, files and jobs (revision 4).
4. `docs/adr/`: architecture decisions (ADR-001 to ADR-013). Start with `docs/adr/README.md`.
5. `docs/design/`: approved UI mockups, renders and the design review (`ui-design-review.md`).

If two sources conflict, the higher one wins. If something is ambiguous or missing, **ask; do not guess.**

## Rules

- **Never change the SRS.** Do not edit the SRS, the DDL file or the design document. The DDL becomes Alembic migrations; the file itself stays as is.
- **No features outside the SRS.** Not even small ones the mockups seem to suggest. If a mockup and the SRS differ, the SRS wins.
- **MVP simplicity.** No Kubernetes, Redis, Celery or message queues, S3/MinIO, i18n, external monitoring, or heavy UI component libraries. Any new dependency not listed in ADR-011 needs a clear reason and the owner's approval.
- **Phase by phase.** Work on one phase at a time. Don't start the next phase until the current one is complete, tested and merged. Don't write code, install tools or change the database without the owner's go-ahead for that phase.
- **Tests.** Every implemented FR/BR gets at least one automated test that names it (e.g. `test_fr017_version_conflict`). Backend tests run against real PostgreSQL `16.16` with `pg_trgm`, never SQLite.
- **Architecture constraints that must hold** (see ADRs):
  - Exactly one `api` container with one Uvicorn worker (in-memory rate limiting, ADR-007).
  - Migrations run only in the `migrate` service, never on api/worker startup (ADR-001).
  - User files are served only through authenticated API endpoints; Caddy never serves the storage volume (ADR-003).
  - The database stores only relative storage keys, never absolute paths (ADR-005).
  - Session expiry and revocation are checked on every request, not left to the worker (ADR-006).
  - `/api` is proxied with `handle`, not `handle_path`; FastAPI routes include the `/api` prefix (ADR-003).
- **Language.** Code, identifiers, comments and commit messages are in English. All user-facing UI text is Persian. API errors return `{"code": ..., "detail": ...}`, and Persian messages live in the frontend keyed by `code` (ADR-013).
- **UI.** RTL, light mode only, Vazirmatn, equal-width card grid (not masonry), long-press reordering on mobile, ⋮ card menu on mobile, Undo only for archive, no OTP resend (ADR-012).
- **Secrets.** Never commit `.env` or real secrets. Keep `.env.example` up to date.

## Repository layout

```
backend/    FastAPI app, worker, Alembic migrations, tests
frontend/   Vue 3 app
docs/       SRS, DDL, design document, ADRs, UI design
```

## Run and test

All checks in one command (from the repository root, in bash or Git Bash; needs
Docker and `uv`): `scripts/check`. It runs ruff, mypy, pytest on a throwaway
PostgreSQL 16.16 container, and the frontend unit tests, type check and build.
GitHub Actions runs the same checks on every pull request and push to `main`
(`.github/workflows/ci.yml`, ADR-010); its PostgreSQL image must stay identical
to the `db` image in `compose.yaml` (the workflow fails otherwise).

Backend (from `backend/`, needs `uv`; Python 3.12):

```
uv sync                                   # install locked dependencies
export APP_ENV=development DATABASE_URL=postgresql+asyncpg://USER:PASS@HOST:PORT/DB
uv run uvicorn --factory app.main:create_app --reload
uv run alembic upgrade head              # migrations (Compose runs them in `migrate`)
TEST_DATABASE_URL=postgresql+asyncpg://USER:PASS@HOST:PORT/NAME_test uv run pytest
docker build -t barg-backend ./backend    # from the repository root
```

`TEST_DATABASE_URL` must point to a throwaway PostgreSQL 16.16 database whose name
ends in `_test` (the fixtures refuse anything else; for example
`docker run --rm -d -e POSTGRES_PASSWORD=... -p 127.0.0.1::5432 postgres:16.16`).
Frontend (from `frontend/`, Node 22; see `.nvmrc`):

```
npm ci                 # install locked dependencies
npm run dev            # Vite dev server
npm test               # Vitest unit tests (components and lib)
npm run typecheck      # vue-tsc --noEmit
npm run build          # type check, then vite build into dist/
```

Without Node 22 installed, run the same commands in `node:22.23.5-bookworm-slim`
with `frontend/` mounted at `/app`.

Whole stack in Development (from the repository root; copy `.env.example` to
`.env` first and fill in the values):

```
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose -f compose.yaml -f compose.dev.yaml ps
docker compose -f compose.yaml -f compose.dev.yaml down   # add -v to also delete data
```

The app is at `https://localhost`. Full steps, including trusting Caddy's local
CA, are in `docs/dev-setup.md`.
The database is published only on `127.0.0.1:${DB_HOST_PORT}`; set
`DB_HOST_PORT=5433` when PostgreSQL already runs on 5432 (ADR-014).

End-to-end tests (UC-001 to UC-006 and the responsive/accessibility checks,
Playwright in `e2e/`, needs the Development stack running and Node 22+):
`scripts/e2e`. It runs Chromium, Firefox, WebKit and Edge one after another
(`E2E_BROWSERS` picks some) and restarts the `api` container before each to
clear the in-memory rate-limit counters (A-44); see `docs/dev-setup.md`,
section 7.

Production: `docker compose -f compose.yaml -f compose.prod.yaml up -d --build`.
There is no `web` service; the proxy image (`docker/caddy/Dockerfile`) builds
the frontend and serves it. Running it locally next to Development is
described in `docs/dev-setup.md`, section 5.
