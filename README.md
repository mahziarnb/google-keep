# برگ (Barg)

A Persian, right-to-left note-taking web app in the spirit of Google Keep: notes,
checklists, images, labels, colours, pinning, archive and trash, with an
interface built for phone, tablet and desktop.

**Status:** MVP released as `v1.0.0-mvp` (December 2026). Every functional and
non-functional requirement of the SRS (v1.2) is implemented and covered by
automated tests; see [`project-management/TRACEABILITY.md`](project-management/TRACEABILITY.md).

> [راهنمای سریع فارسی ↓](#راهنمای-سریع-فارسی)

---

## Contents

- [Features](#features)
- [Tech stack](#tech-stack)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Run in Development](#run-in-development)
- [Tests and checks](#tests-and-checks)
- [Production deployment](#production-deployment)
- [Project layout](#project-layout)
- [Documentation](#documentation)
- [License](#license)
- [راهنمای سریع فارسی](#راهنمای-سریع-فارسی)

## Features

**Accounts and sessions**

- Sign up with a mobile number or email, verified by a one-time code. The MVP
  uses a **mock OTP**: any 6-digit code is accepted, no SMS or email is sent.
- Log in, log out, change password and recover a forgotten password.
- Several sessions at once, checked on every request; refresh-token rotation
  with reuse detection. Tokens live only in `HttpOnly`, `Secure` cookies.
- Profile: name, email, phone number and a cropped profile picture.

**Notes**

- Text notes with rich formatting (bold, italic, underline, headings), undo and
  redo, and autosave with a visible save state; unsaved edits survive a reload
  (IndexedDB).
- Single-level checklists, and two-way conversion between text and checklist.
- Images in notes, with a full-screen viewer.
- 12 background colours, pin and unpin, archive (with Undo), trash with restore
  and permanent delete. Trash is emptied automatically after 7 days.
- Make a copy, version history with download, and safe concurrent editing
  (optimistic locking: a conflicting save is detected, not silently overwritten).
- Grid or list view and manual ordering by drag and drop (long press on touch
  screens).

**Labels and search**

- Create, rename and delete labels; assign them in the editor or by typing `#`.
- Partial-match text search (PostgreSQL `pg_trgm`) and filters by content type
  (checklist, image, link), label and colour, alone or combined.

**Interface**

- Persian UI, RTL layout, Vazirmatn font (self-hosted), Jalali dates, Persian
  digits; light mode only.
- Responsive from 320 px phones to desktop, with 44 px touch targets.
- Loading, empty, error and validation states on every screen.

The exact scope is defined by the SRS; nothing outside it is implemented.

## Tech stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.12, FastAPI, SQLAlchemy 2 (async), asyncpg, Alembic, Argon2id, PyJWT, Pillow, nh3 |
| Database | PostgreSQL 16.16 with `pg_trgm` |
| Frontend | Vue 3, Vite, TypeScript, Pinia, Vue Router, Tailwind CSS 4, Tiptap |
| Proxy | Caddy 2 (automatic HTTPS) |
| Runtime | Docker Compose |
| Quality | ruff, mypy, pytest, Vitest, vue-tsc, Playwright, GitHub Actions |

Library choices and the reasons for them are in [ADR-011](docs/adr/0011-libraries.md).

## Architecture

```
                 ┌──────────────── Docker Compose ────────────────┐
 Browser ──HTTPS──► proxy (Caddy) ──/api/*──► api (FastAPI, 1 worker) ──┐
                 │      │                                            │
                 │      └── everything else ──► frontend             ├──► db (PostgreSQL 16)
                 │          (Vite in Dev, static build in Prod)      │
                 │                         worker (cleanup jobs) ────┘
                 │                         migrate (one-shot Alembic)
                 │  storage volume ◄── api, worker only (never Caddy)
                 └────────────────────────────────────────────────┘
```

| Service | Role |
| --- | --- |
| `proxy` | Caddy: HTTPS, security headers and CSP. Sends `/api/*` to `api` unchanged (`handle`, not `handle_path`) and serves the frontend. |
| `api` | FastAPI app. Exactly one container with one Uvicorn worker, so the in-memory rate limiter stays correct ([ADR-007](docs/adr/0007-rate-limiting-single-instance.md)). |
| `worker` | Background cleanup: trash older than 7 days, expired registrations, contact-change requests and sessions, orphaned files. Guarded by a PostgreSQL advisory lock ([ADR-006](docs/adr/0006-worker-and-jobs.md)). |
| `migrate` | Runs `alembic upgrade head` once and exits; `api` and `worker` start only after it succeeds. Migrations never run on app startup ([ADR-001](docs/adr/0001-docker-compose-services.md)). |
| `db` | PostgreSQL 16.16. The app connects as a non-superuser role. In Development it is published only on `127.0.0.1:${DB_HOST_PORT}`. |
| `web` | Development only: the Vite dev server with hot reload. In Production the frontend is built into the `proxy` image (`docker/caddy/Dockerfile`). |
| storage | Host folder (`STORAGE_HOST_PATH`) for user images. The database stores only relative keys; files are served only through authenticated API endpoints ([ADR-003](docs/adr/0003-caddy-reverse-proxy.md), [ADR-005](docs/adr/0005-storage-service.md)). |

API errors always have the shape `{"code": "...", "detail": ...}`; the
frontend maps each `code` to a Persian message ([ADR-013](docs/adr/0013-conventions.md)).

## Prerequisites

To run the app:

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker
  Engine with Compose v2), running.
- Ports **80** and **443** free on your machine.

To run the checks and tests outside Docker as well:

- [`uv`](https://docs.astral.sh/uv/) (it installs Python 3.12 for the backend).
- Node.js 22 (see `frontend/.nvmrc`).
- Bash: on Windows use **Git Bash** for the scripts in `scripts/`.

## Run in Development

All commands run from the repository root.

**1. Create `.env`**

```bash
cp .env.example .env
```

Fill in the passwords (`POSTGRES_PASSWORD`, `APP_DB_PASSWORD`) and the three
secrets (`SERVER_JWT_SECRET`, `SERVER_RESET_SECRET`, `SERVER_RATELIMIT_SECRET`)
with random values, for example:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

If PostgreSQL already runs on port 5432 on your machine, set
`DB_HOST_PORT=5433`. Never commit `.env`.

**2. Start the stack**

```bash
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose -f compose.yaml -f compose.dev.yaml ps
```

After a short while every service is `healthy` or `running` and `migrate` has
exited with code 0. Open **<https://localhost>**.

**3. Trust Caddy's local certificate (once)**

Caddy issues the `localhost` certificate from its own local CA. Copy the root
certificate out of the container and trust it:

```bash
mkdir -p data
docker compose -f compose.yaml -f compose.dev.yaml cp proxy:/data/caddy/pki/authorities/local/root.crt data/caddy-root.crt
```

On Windows (current user, no admin needed):

```powershell
certutil -user -addstore Root data\caddy-root.crt
```

Restart the browser. macOS and Firefox steps are in
[`docs/dev-setup.md`](docs/dev-setup.md), section 3. Check with:

```bash
curl --ssl-no-revoke https://localhost/api/health   # {"status":"ok"}
```

**4. Optional: demo data**

Creates a demo user with a few notes, a checklist, labels and an archived note
(needs `uv`; use your `.env` values and `DB_HOST_PORT`):

```bash
cd backend
APP_ENV=development DATABASE_URL=postgresql+asyncpg://APP_DB_USER:APP_DB_PASSWORD@127.0.0.1:DB_HOST_PORT/POSTGRES_DB uv run python -m scripts.seed
```

Log in with mobile `09120000000` and password `demoPass2026`. The script refuses
to run unless `APP_ENV=development`.

**Useful while developing**

- Interactive API docs (Development only): <https://localhost/api/docs>
- Backend and frontend code reload on change (polling, so it works on Windows).
- Logs: `docker compose -f compose.yaml -f compose.dev.yaml logs -f api`

**Stop**

```bash
docker compose -f compose.yaml -f compose.dev.yaml down      # keeps the data
docker compose -f compose.yaml -f compose.dev.yaml down -v   # also deletes the database and certificates
```

More (running Production locally, testing on a real phone over Wi-Fi):
[`docs/dev-setup.md`](docs/dev-setup.md).

## Tests and checks

**All checks in one command** (Bash or Git Bash, needs Docker and `uv`):

```bash
scripts/check
```

It runs ruff (lint and format), mypy, Alembic migrations and pytest on a
throwaway PostgreSQL 16.16 container, then the frontend unit tests, type check
and build. The test database lives in its own temporary container and is
removed at the end; your Development data is never touched. GitHub Actions runs
the same checks on every pull request and push to `main`
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

**End-to-end tests** (Playwright, use cases UC-001 to UC-006 plus responsive and
accessibility checks; needs the Development stack running and Node 22+):

```bash
scripts/e2e                                   # Chromium, Firefox, WebKit and Edge
E2E_BROWSERS="chromium webkit" scripts/e2e    # only some browsers
scripts/e2e tests/uc003.spec.ts               # a single scenario
```

Firefox runs inside the official Playwright Docker image. Each browser run
restarts the `api` container first to reset rate-limit counters. Details:
[`docs/dev-setup.md`](docs/dev-setup.md), section 7.

**Running parts by hand**

Backend (from `backend/`):

```bash
uv sync
uv run ruff check .
uv run mypy
TEST_DATABASE_URL=postgresql+asyncpg://USER:PASS@127.0.0.1:PORT/NAME_test uv run pytest
```

`TEST_DATABASE_URL` must point to a throwaway PostgreSQL 16.16 database whose
name ends in `_test`; the fixtures refuse anything else. Tests never use SQLite.

Frontend (from `frontend/`):

```bash
npm ci
npm test            # Vitest unit tests
npm run typecheck   # vue-tsc --noEmit
npm run build       # type check, then vite build
```

Every test that covers a requirement carries its ID in the name, for example
`test_fr017_version_conflict`.

## Production deployment

Production uses `compose.prod.yaml`: no code mounts, no published database
port, no `web` service (Caddy serves the built frontend), `restart:
unless-stopped`, log rotation and a real Let's Encrypt certificate for your
domain.

```bash
docker compose -f compose.yaml -f compose.prod.yaml up -d --build
```

Set `APP_ENV=production`, your domain in `SITE_ADDRESS` and `APP_ORIGIN`, and
strong 32-byte secrets in `.env`; the `api` refuses to start with weak or
default secrets.

Follow the step-by-step VPS guide: **[`docs/deploy-runbook.md`](docs/deploy-runbook.md)**
(DNS, firewall, Docker, first start, data transfer, daily backups, updates).
Related: [`docs/backup-restore.md`](docs/backup-restore.md) (`scripts/backup.sh`,
`scripts/restore.sh`), [`docs/release-checklist.md`](docs/release-checklist.md),
[`docs/security-review.md`](docs/security-review.md),
[`docs/production-test.md`](docs/production-test.md).

## Project layout

```
backend/              FastAPI app, worker, Alembic migrations, tests
  app/api/            HTTP endpoints (all under /api)
  app/services/       business rules
  app/models/         SQLAlchemy models
  app/worker/         background cleanup jobs
  app/storage/        file storage service
  alembic/            database migrations
  scripts/seed.py     demo data (Development only)
  tests/              pytest suite (real PostgreSQL)
frontend/             Vue 3 app
  src/pages/          screens (auth, board, labels, search, archive, trash, profile)
  src/components/     shared and feature components
  src/stores/         Pinia stores
  src/lib/            API client, dates, digits, helpers
e2e/                  Playwright end-to-end tests
docker/caddy/         Caddyfiles and the Production proxy image
docker/db/init/       creates the non-superuser application role
scripts/              check, e2e, backup.sh, restore.sh
docs/                 SRS, DDL, design document, ADRs, UI design, guides
project-management/   roadmap, tasks, traceability, decisions, changelog
compose.yaml          base services
compose.dev.yaml      Development overrides
compose.prod.yaml     Production overrides
.env.example          every setting, with comments
```

## Documentation

| Document | What it is |
| --- | --- |
| [SRS v1.2](docs/srs/NoteApp_MVP_SRS_v1.2.md) ([Word original](docs/NoteApp_MVP_SRS_v1.2%20%283%29.docx)) | Requirements (FR, NFR, BR, UC); the highest authority |
| [DDL](docs/noteapp_mvp_postgresql14_ddl.sql) and [ERD](docs/noteapp_mvp_erd.drawio) | Database schema |
| [Design document](docs/noteapp_mvp_database_concurrency_documentation.md) | Data, security, concurrency, files and jobs |
| [ADRs](docs/adr/README.md) | Architecture decisions ADR-001 to ADR-014 |
| [UI design](docs/design/README.md) | Approved mockups, renders and the design review |
| [Development guide](docs/dev-setup.md) | Full local setup |
| [Deployment runbook](docs/deploy-runbook.md) | Going live on a VPS |
| [Traceability](project-management/TRACEABILITY.md) | Each requirement mapped to its tasks and tests |
| [Changelog](project-management/CHANGELOG.md) | History of changes and releases |
| [CLAUDE.md](CLAUDE.md) | Rules for contributors |

## License

No license has been chosen yet. Until one is added, all rights are reserved by
the project owner.

---

<div dir="rtl">

## راهنمای سریع فارسی

«برگ» یک برنامه یادداشت‌برداری فارسی و راست‌به‌چپ شبیه Google Keep است: یادداشت متنی و چک‌لیست، تصویر، برچسب، رنگ، پین، آرشیو و سطل زباله، با ظاهر مناسب گوشی، تبلت و دسکتاپ. نسخه فعلی `v1.0.0-mvp` است.

### پیش‌نیاز

- Docker Desktop روشن باشد.
- پورت‌های 80 و 443 کامپیوتر آزاد باشند.
- برای اجرای تست‌ها: `uv`، Node 22 و Git Bash (روی ویندوز).

### اجرا

همه دستورها از ریشه مخزن اجرا می‌شوند.

۱. فایل تنظیمات را بسازید و رمزها و سه `SERVER_*_SECRET` را با مقدار تصادفی پر کنید (اگر PostgreSQL دیگری روی 5432 دارید، `DB_HOST_PORT=5433` بگذارید):

</div>

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

<div dir="rtl">

۲. برنامه را بالا بیاورید:

</div>

```bash
docker compose -f compose.yaml -f compose.dev.yaml up -d --build
docker compose -f compose.yaml -f compose.dev.yaml ps
```

<div dir="rtl">

۳. نشانی **https://localhost** را باز کنید. برای اینکه مرورگر هشدار گواهی ندهد، یک بار گواهی محلی Caddy را Trust کنید:

</div>

```bash
mkdir -p data
docker compose -f compose.yaml -f compose.dev.yaml cp proxy:/data/caddy/pki/authorities/local/root.crt data/caddy-root.crt
```

```powershell
certutil -user -addstore Root data\caddy-root.crt
```

<div dir="rtl">

بعد مرورگر را کامل ببندید و دوباره باز کنید. کد تأیید (OTP) در این نسخه آزمایشی است و هر کد ۶ رقمی پذیرفته می‌شود.

۴. خاموش کردن (`-v` داده‌ها را هم پاک می‌کند):

</div>

```bash
docker compose -f compose.yaml -f compose.dev.yaml down
```

<div dir="rtl">

### تست‌ها (در Git Bash)

</div>

```bash
scripts/check   # همه بررسی‌ها: ruff، mypy، pytest روی PostgreSQL موقت، تست‌ها و build فرانت‌اند
scripts/e2e     # تست‌های End-to-End در چهار مرورگر (برنامه باید بالا باشد)
```

<div dir="rtl">

### راهنماهای کامل

- اجرای کامل Development، اجرای Production روی همین کامپیوتر و آزمون با گوشی: [`docs/dev-setup.md`](docs/dev-setup.md)
- استقرار روی سرور (VPS): [`docs/deploy-runbook.md`](docs/deploy-runbook.md)
- Backup و Restore: [`docs/backup-restore.md`](docs/backup-restore.md)

</div>
