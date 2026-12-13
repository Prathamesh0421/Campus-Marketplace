# Learning Journal — Campus Marketplace

Claude appends a short entry after every slice; you add your own notes and questions underneath.
Newest entries at the top.

---

<!-- Entry template
## YYYY-MM-DD — S?-?? <ticket summary> (Jira CM-__)
**Built:** what exists now that didn't before
**Concepts:** the 2–4 ideas this slice taught
**Request path:** e.g. browser → /api/v1/listings → ListingViewSet.create → listings.services.create_listing → DB
**Gotchas:** surprises, mistakes, debugging lessons
**My notes:** (human)
**Open questions:** (human)
-->

## 2026-12-07 — S1-01 + S1-02 Jira/GitHub setup and tooling primer (Jira CM-9, CM-10)
**Built:** Local git repo linked to github.com/Prathamesh0421/Campus-Marketplace (made public). `.gitignore` added before the first commit.
`main` protected (PR required, linear history, no force push, no admin bypass, squash-only merge, auto-delete branch).
Sprint 1 plan in `docs/process/sprint-plans/sprint-01.md` (43 pts, ~52 h). Practice PR #1 fixed example ticket keys (CM-23 → CM-35/34/24) and merged.
GitHub for Jira connected and CM-9 shows the branch/PR; board has the 4 columns.
**Tools recorded:** git 2.52.0, gh 2.96.0, uv 0.11.21, Python 3.14.2, Node v26.5.0 / npm 11.17.0, Docker 29.1.2 / Compose v2.40.3, GNU Make 3.81.
**Concepts:** commit vs push; branch vs PR; squash merge changes the commit ID; image vs container, volume, port mapping; lock files (`uv.lock`, `package-lock.json`); server-side branch protection.
**Request path:** n/a (no application code yet). Workflow path: branch → commit → push → PR → CI (later) → squash merge → protected `main`.
**Five commands used:**
- `git init -b main` — create a repo with `main` as first branch
- `git add -A` — stage all changes for the next commit
- `git commit -m "…"` — save a local snapshot
- `git remote add origin <url>` + `git push -u origin main` — link GitHub and upload, remember the upstream
- `gh pr create` — open a pull request from the terminal
**Gotchas:** Branch protection returns 403 on a free-plan *private* repo (public repo or Pro needed). Python 3.14 is new: check library support and pin the Python version in ADR 0001; verify Node v26 is the current LTS line. Apple's make is 3.81 (old): keep the Makefile simple.
**Handoff / next:** S1-02 explain-back not done yet (3 questions: commit vs push; image vs container; why a DB container needs a volume). Next slice: **S1-03 (CM-11) Docker Compose stack** (Postgres+pgvector, Redis, MinIO + bucket init, Mailpit, Makefile, `.env.example`). Recommended model: Sonnet. Required status checks on `main` are added in S1-09 once CI exists.
**My notes:** (human)
**Open questions:** (human)

## 2026-12-07 — S1-03 Docker Compose stack + Makefile (Jira CM-11)
**Built:** `docker-compose.yml` with postgres (pgvector pg18, health check, init SQL enabling vector/pg_trgm/citext), redis (no volume), rustfs + one-shot bucket init, mailpit. `.env.example` (13 vars, checked against the compose file), `Makefile` (up/down/logs/ps/psql/help). SPEC fix to replace MinIO landed first as PR #3.
**Concepts:** compose service, named volume vs container layer, health check vs "started", `depends_on` conditions (`service_healthy`, `service_completed_successfully`), init scripts run only on an empty data directory, one-shot containers, `$$` escaping, binding ports to 127.0.0.1.
**Request path:** `make up` → compose → postgres health check → init SQL (first boot only) → rustfs-perms → rustfs healthy → `rc bucket create --ignore-existing` → `make psql` → `\dx`.
**Gotchas:** `minio/minio` image is gone, so we use RustFS (UID 10001 needs a perms helper; `rc mb` is deprecated for `rc bucket create`). `up --wait` fails on exited one-shot containers, so bucket init is in the `tools` profile and run explicitly. Port 5432 clashed with another project's container (stopped on request; `POSTGRES_PORT` is configurable). Branched from the wrong base once; fixed before any commit.
**Break-it results:** (1) down/up keeps data: predicted correctly. (2) `down -v` wipes the row and bucket contents, init SQL recreates extensions: predicted wrongly. (3) Changing `POSTGRES_PASSWORD` after first boot does nothing; old password still works: predicted wrongly.
**Explain-back:** S1-02 questions (commit vs push, image vs container) answered correctly; volume answer was right on "what", missing "why" (container layer is deleted with the container; Redis is rebuildable). Health-check question: not known yet, explained; **re-ask at the start of next session**.
**Handoff / next:** S1-04 (CM-12) Django skeleton with split settings and custom User. Recommended model: Sonnet, medium. Pin Python 3.14 compatibility and record versions in ADR 0001 (not written yet; add the Compose image tags: pgvector pg18, redis 8.8.5, rustfs 1.0.7, rc v0.1.38, mailpit v1.34.1). Stopped container `task-management-platform-db-1` still stopped; `docker start` it when needed. Required status checks on `main` come with S1-09.
**My notes:** (human)
**Open questions:** (human)

## 2026-12-07 — S1-04 Django skeleton, split settings, custom User (Jira CM-12)
**Built:** `backend/` with uv + pinned deps; `config/settings/{env,base,local,test,prod}.py` (env-driven, fail fast); `common` abstract UUID/timestamp model; `accounts.User` (UUID PK, email login, `Lower(email)` unique constraint, no campus yet) with manager and admin; first migration; `backend/Dockerfile` + `api` compose service (uvicorn/ASGI, healthcheck); `make migrate` and `make test`; ADR 0001 with pinned versions. 14 tests, ruff and strict mypy clean.
**Concepts:** project vs app, split settings and 12-factor config, `AUTH_USER_MODEL` before first migration, manager (`create_user`, `get_by_natural_key`), abstract models, ASGI vs WSGI, defense in depth (`unique=True` plus a functional constraint), two Postgres addresses (`localhost` on host, `postgres` in Compose).
**Request path:** curl → uvicorn → `config.asgi.application` → middleware (session, CSRF) → `config/urls.py` → admin login view → `authenticate` → `UserManager.get_by_natural_key` → `check_password` → session → 302.
**Decisions:** Django 5.2 LTS, not 6.1 (SPEC asks for LTS; see ADR 0001). User ships **without campus**; a later ticket adds the FK once `Campus` exists (human decision, "don't build ahead"). Migrations are explicit (`make migrate`), never run at container start.
**Gotchas:** Django's stock admin forms assume `username`, so custom forms are needed. `USERNAME_FIELD` needs `unique=True` for the system check, which is case-sensitive; the `Lower()` constraint is what enforces the real rule. Venv lives in `/opt/venv` so the dev bind mount cannot hide it. Throwaway superuser `admin@campus.test` exists in the local dev DB only.
**Break-it results:** (1) missing `DATABASE_URL`: predicted it starts; wrong, it fails at import with a message naming the variable. (2) `User(...).save()` bypassing the manager: predicted plaintext, correct; predicted login succeeds, wrong, `check_password` returns False because the stored value is not a hash. (3) mixed-case duplicate: predicted `unique=True` fires and the insert succeeds, wrong; `users_email_lower_uniq` fired.
**Explain-back:** SKIPPED at the human's request. Re-ask next session: why custom user before first migration; trace of `POST /admin/login/`; why two uniqueness rules on email. Health-check question (S1-03 carry-over) answered correctly, including started vs healthy; the "why" (`depends_on: service_healthy`) was explained.
**Handoff / next:** S1-05 (CM-13) DRF, OpenAPI, error envelope, correlation IDs, JSON logging. Needs SPEC §7.1 and §14. Recommended model: Sonnet, medium (the exception handler is routine; use Opus only if logging redaction gets tricky). Add DRF, drf-spectacular, structlog to ADR 0001 when introduced. No CI exists yet (S1-09), so this PR was opened without status checks.
**My notes:** (human)
**Open questions:** (human)

## 2026-12-13 — S1-05 DRF, error envelope, correlation IDs, JSON logging (Jira CM-13)
**Built:** DRF + drf-spectacular + structlog. `common/errors.py` (ErrorCode, AppError), `exception_handler.py` (SPEC §7.1 envelope, fail-safe 500), `middleware.py` (X-Request-ID validate/generate, contextvar, `request_finished` log), `logging.py` (JSON for structlog and stdlib, redaction), `views.py` (JSON 404 catch-all for `/api/`), `openapi.py` (`ErrorResponse`). `/api/schema/` + `/api/docs/` only when `EXPOSE_API_DOCS` (local). 44 tests, ruff + strict mypy clean.
**Study note:** `docs/learning/slices/S1-05-drf-errors-logging.md` (concepts, file by file, request trace, break-it results, model answers, glossary).
**Gotchas:** `docker compose build api` needed after adding deps. mypy needs `.env` loaded. A real-uvicorn run found Django's `Not Found:` line missing the ID (context cleared too early). Fixed, with a regression test. Health check logs `admin/login/` every 5 s.
**Break-it:** done during the file-by-file walkthrough (results in the study note). **Explain-back:** skipped by choice; model answers in the study note.
**Process change (approved):** code is explained one file at a time; per-slice study notes in `docs/learning/slices/`; explain-back optional (skipped means model answers get written).
**Handoff / next:** (1) CM-92 (docs/CM-92 branch): add a CM-92 row to `docs/jira/mapping.md`, update CLAUDE.md §2 Step 6/7, add a note template, backfill S1-01..S1-04 notes. (2) Then S1-06 (CM-14) health endpoints: switch the compose health check to `/healthz` and don't log health-check requests. Recommended model: Sonnet. Pace: about 2 slices behind the week plan.
**Decisions:** 405 now returns `METHOD_NOT_ALLOWED` (ADR 0002, SPEC §7.1 updated); 406/415 unchanged. Docs ticket is **CM-92**.
**Open questions:** (human)
**My notes:** (human)

## 2026-12-13 — S1-13 Per-slice study notes + backfill (Jira CM-92)
**Built:** CLAUDE.md §1/§2/§7 updated: file-by-file walkthrough (4 questions, a probe per file, pause between files), edited files opened in the editor, real-system run before trusting tests, optional explain-back with model answers, study note + journal handoff in the same PR. Template `docs/process/templates/slice-note.md`. CM-92 added to the Jira mapping.
**Study notes (backfilled):** `docs/learning/slices/S1-01-02-git-github-tooling.md`, `S1-03-docker-compose-stack.md`, `S1-04-django-skeleton-custom-user.md` (model answers for all explain-back questions that were skipped or partly answered). S1-05's note was already in the CM-13 PR.
**Gotchas:** line numbers in the backfilled notes match `main` as of CM-13, not the original PRs (`base.py` shifted when S1-05 added DRF settings).
**Handoff / next:** S1-06 (CM-14) health endpoints `/healthz` + `/readyz` (SPEC §7.2 Operations). Switch the compose `api` health check to `/healthz` and don't log health-check requests (proposed in S1-05). Recommended model: Sonnet. Pace: about 2 slices behind; consider shrinking S1-10 (ADR/README already partly done).
**My notes:** (human)
**Open questions:** (human)
