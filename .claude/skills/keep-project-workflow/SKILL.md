---
name: "keep-project-workflow"
description: "Mandatory start-of-session workflow for the Barg (Google Keep-like) MVP repo: derive status only from TASKS.md and CLAUDE.md and enforce task, approval, change and git rules."
---

# keep-project-workflow

This skill governs every work session in the Barg (Google Keep-like note app MVP) repository. Follow it before doing anything else. If any step cannot be completed, stop and report; do not improvise around it.

## 1. Establish status from files only

1. Read `CLAUDE.md` and `project-management/TASKS.md` in full.
2. Derive the current state **only** from these two files. Never use conversation memory, earlier chat messages, PR titles or your own assumptions to decide what is done, approved or next. If the files and the conversation disagree, the files win; point out the difference.
3. Report to the owner, in Persian, in a few lines:
   - the current phase and its gate,
   - if a phase is about to start (or just started), first give the owner a short plain-language Persian summary of that phase: its tasks as a checklist (✓ done, ✱ in progress, ○ not started) kept up to date as work progresses, and what the owner must do at each step (permission to commit, merge, decisions, manual checks). Keep it short (PROJECT-CONTROL.md §9, A-21),
   - any task that is `IN PROGRESS`, `REJECTED` or `BLOCKED` (with the recorded reason),
   - tasks in `REVIEW REQUIRED` waiting for the owner,
   - the next ready task(s): status `NOT STARTED` and **every** dependency `APPROVED` or `CANCELLED`,
   - open decisions in `project-management/DECISIONS.md` that block the next task.

## 2. Choose and start a task

1. Work on the task the owner names. Otherwise propose the continuing task (`IN PROGRESS` or `REJECTED`) or the first ready task in `TASKS.md` order.
2. **Start only a task whose dependencies are all `APPROVED` or `CANCELLED`.** If not, say which dependency is missing and stop.
3. At most one task may be `IN PROGRESS`.
4. A task of size **L** must first be reviewed for splitting: propose smaller tasks with acceptance criteria and wait for the owner's approval before adding them to `TASKS.md`.
5. If the task depends on a pending decision (`D-xx`), present the options, pros and cons and your recommendation, and wait for the owner's choice.
6. Get the owner's go-ahead to start, then set the task to `IN PROGRESS` in `TASKS.md` with a history line (date, old → new, reason).

## 3. Read what the task needs

Read only the references relevant to the task, but always the ones it touches:

- SRS (`docs/NoteApp_MVP_SRS_v1.2 (3).docx`, or its Markdown copy if it exists) for every FR/BR/NFR/UC listed on the task.
- `docs/noteapp_mvp_postgresql14_ddl.sql` for any database work.
- `docs/noteapp_mvp_database_concurrency_documentation.md` for security, sessions, concurrency, files and jobs.
- The ADRs named on the task and `docs/adr/README.md`.
- `docs/design/` (mockup HTML, renders, `ui-design-review.md`) and ADR-012 for any UI work.
- The existing code and tests in the task's related files.

Source priority on conflict: SRS → DDL → design document → ADRs → design. Report conflicts; never resolve them silently.

## 4. Execute under the project rules

- **Scope:** implement only what the SRS and the task require. No features outside the SRS, even if a mockup suggests one.
- **Approved documents are read-only:** never edit the SRS, DDL, ERD, design document or an accepted ADR. Never delete or replace files without explicit approval.
- **Change management:** any change to the SRS, ERD, DDL, an ADR or the architecture requires: identification, reason, impact analysis, the owner's approval, and a **new ADR** (the old one is only marked `Superseded by ADR-XXX`). Then update `DECISIONS.md`, `TASKS.md`, `TRACEABILITY.md` and `CHANGELOG.md`.
- **Important decisions:** before any decision affecting architecture, security, data model, user-visible behavior, new dependencies or API contracts, present options with pros and cons and a recommendation, and let the owner decide. If the owner's choice is technically wrong, disagree explicitly and explain why; record an accepted risk in `DECISIONS.md`.
- **Explainability:** explain the logic of important code in plain language and show how to verify it (which test to run, which request to send, what to look for). Do not implement a solution the owner cannot understand and check; propose a simpler one.
- **Tests:** write tests for every acceptance criterion; each test names its requirement ID (e.g. `test_fr017_version_conflict`). Backend tests run on real PostgreSQL `16.16`, never SQLite.
- **States in the same slice:** UI work includes Loading, Empty, Error, Validation and Responsive states using the shared components (ADR-012).
- **No time estimates.**
- **Language:** management documents in Persian; code, identifiers, comments, commit messages, `CLAUDE.md` and this skill in English; UI text in Persian.

## 5. Git rules

- One branch per task: `task/<ID>-<slug>` (e.g. `task/P3-T04-otp-verify`), created from up-to-date `main`. From phase P2, small related tasks of one phase may be grouped into one branch `batch/<PHASE>-<slug>` and one PR (A-25); list every task ID in the commit message and PR description; each task keeps its own status, acceptance criteria and tests; L tasks and tasks with open decisions or visual approval stay separate.
- Conventional Commits in English, with the task ID (e.g. `feat(auth): verify mock OTP (P3-T04)`).
- **No commit, push or merge without the owner's explicit permission for this task (or batch).** Permission for one task or batch does not carry over to another.
- **Never push to `main`.** Changes reach `main` only through a PR that **the owner merges**. Never force-push or rewrite `main`.

## 6. Finish the session

1. Check the task's Definition of Done (`project-management/PROJECT-CONTROL.md` §4): acceptance criteria met, related tests written and passing, related docs updated (including `TRACEABILITY.md`), report written.
2. Set the status in `TASKS.md` with a history line:
   - `REVIEW REQUIRED` if the DoD is met and the task is ready for the owner's review,
   - `BLOCKED` with the reason and what is needed to unblock, if it cannot be finished in this session.
   - Never set `APPROVED`, `REJECTED` or `CANCELLED`; only the owner does.
3. Post the end-of-task report using the exact template in `PROJECT-CONTROL.md` §8 (in Persian): changed files, important changes, logic and how to verify, tests run and results, technical debt, status update, next task.
4. Add an entry to `project-management/CHANGELOG.md` under `[Unreleased]`.