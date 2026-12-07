# Week 1 — Foundations & Team Setup (CM Sprint 1)

**Sprint goal:** A fresh clone starts the whole local stack with one command, Django and React talk to each other through
a generated API client, and every PR is checked by CI and tracked in Jira.

| | |
|---|---|
| Epic | E1 Foundations & team setup |
| Estimated effort | ~52 hours (43 points + learning time) |
| Release at end | `v0.1.0` |
| Spec sections | §2, §3, §4, §7.1, §13.1, §14, §16 · SDLC §3–6 |

---

## Concept primers (Step 1 of the teaching loop)

Claude explains each of these right before the slice that needs it. Official docs to skim afterwards are listed.

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Git & GitHub Flow | commit, branch, merge, rebase, PR, why `main` is protected, squash merge | git-scm.com/book (ch. 1–3) |
| Agile/Scrum basics | epic vs story vs task, story points, sprint, velocity, burndown | Atlassian Agile Coach (atlassian.com/agile) |
| Containers | image vs container, Dockerfile layers, volumes, ports, networks, Compose services, health checks | docs.docker.com/get-started |
| Python packaging | virtual environment, dependencies vs lock file, why `uv` | docs.astral.sh/uv |
| How Django works | project vs app, settings, URL routing, views, models, ORM, migrations, admin, middleware | docs.djangoproject.com (tutorial parts 1–2) |
| WSGI vs ASGI | why we need ASGI (WebSockets later) | Django docs: "How to deploy with ASGI" |
| Custom user model | why it must exist before the first migration | Django docs: "Customizing authentication" |
| REST & DRF | resources, HTTP verbs, status codes, serializers, views/viewsets, exception handlers | django-rest-framework.org tutorial |
| OpenAPI | a machine-readable API contract; generating a typed client from it | swagger.io/specification |
| Structured logging & correlation IDs | why JSON logs; following one request across logs | structlog docs |
| Celery basics | broker, worker, task, beat, `on_commit`, at-least-once delivery, `acks_late` | docs.celeryq.dev "First steps" |
| React fundamentals | components, props, state, hooks, rendering, JSX | react.dev/learn |
| TypeScript basics | types, interfaces, unions, generics (just enough) | typescriptlang.org handbook |
| Vite, React Router, TanStack Query | dev server & proxy, client-side routing, server-state caching | vitejs.dev, reactrouter.com, tanstack.com/query |
| CI | what a pipeline is, jobs, service containers, required status checks | docs.github.com/actions |
| Testing pyramid | unit vs integration vs e2e; fixtures and factories | pytest-django docs |
| Clean code & design principles | SOLID, KISS/YAGNI, DRY (rule of three), layering: views → services/selectors → models, adapters | `docs/ENGINEERING_STANDARDS.md`; HackSoft Django Styleguide |
| Quality gates | pre-commit hooks, linters vs formatters vs type checkers, import contracts, complexity limits | pre-commit.com, import-linter docs |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S1-01 | Task | Set up Jira board, sprints, GitHub repo, branch protection, GitHub for Jira | 2 | process, learning |
| S1-02 | Task | Tooling primer: Git, terminal, Python/uv, Node, Docker basics | 3 | learning |
| S1-03 | Task | Docker Compose stack: Postgres+pgvector, Redis, RustFS, Mailpit + Makefile | 5 | infra |
| S1-04 | Task | Django project skeleton with split settings and custom User model | 5 | backend |
| S1-05 | Task | DRF, OpenAPI, error envelope, correlation IDs, JSON logging | 5 | backend |
| S1-06 | Task | Health endpoints /healthz and /readyz | 2 | backend, infra |
| S1-07 | Task | Celery worker and beat wiring with a demo task | 3 | backend, infra |
| S1-08 | Task | React + Vite + TypeScript shell with router, Tailwind, TanStack Query, generated API client | 5 | frontend |
| S1-09 | Task | CI workflow (backend, frontend, contract) and Dependabot | 5 | infra, process |
| S1-10 | Task | ADR 0001 tech stack, README bootstrap, CLAUDE.md commands | 2 | docs |
| S1-11 | Task | Testing foundations: pytest-django, factory_boy, Vitest, coverage | 3 | testing |
| S1-12 | Task | Engineering standards and automated quality gates | 3 | process, quality |
| | | **Total** | **43** | |

### Acceptance criteria

**S1-01 — Set up Jira board, sprints, GitHub repo, branch protection, GitHub for Jira** (2 pts · spec: SDLC §3–4)
- [ ] Jira CM board has To Do / In Progress / In Review / Done columns and Sprints 1–8
- [ ] Backlog imported; docs/jira/mapping.md filled with local ID → Jira key
- [ ] GitHub repo created; main protected (PR required, status checks, linear history)
- [ ] GitHub for Jira connected; a test branch with a CM key shows on the ticket

**S1-02 — Tooling primer: Git, terminal, Python/uv, Node, Docker basics** (3 pts · spec: CLAUDE.md §2)
- [ ] Human can explain: commit vs push, branch vs PR, image vs container, volume, port mapping
- [ ] uv, Node LTS, Docker installed and versions recorded
- [ ] Journal entry written with 5 commands the human used and what they do

**S1-03 — Docker Compose stack: Postgres+pgvector, Redis, RustFS, Mailpit + Makefile** (5 pts · spec: SPEC §16.1)
- [ ] make up starts postgres, redis, rustfs (+bucket init), mailpit with health checks
- [ ] Postgres init enables vector, pg_trgm, citext extensions
- [ ] make down / make logs / make psql targets exist
- [ ] .env.example documents every variable; .env is git-ignored

**S1-04 — Django project skeleton with split settings and custom User model** (5 pts · spec: SPEC §4, §6.1)
- [ ] config/settings/{base,local,test,prod}.py read config from environment
- [ ] accounts app with custom User model (UUID PK, email as username) in the first migration
- [ ] common app with UUID/timestamp base model mixin
- [ ] ASGI server runs the app in the api container; Django admin reachable

**S1-05 — DRF, OpenAPI, error envelope, correlation IDs, JSON logging** (5 pts · spec: SPEC §7.1, §14)
- [ ] All errors use the SPEC error envelope (custom exception handler) with tests
- [ ] X-Request-ID generated or propagated and present in every log line
- [ ] structlog JSON logs; sensitive fields redacted
- [ ] /api/schema/ and /api/docs/ served (docs local only)

**S1-06 — Health endpoints /healthz and /readyz** (2 pts · spec: SPEC §7.2 Operations)
- [ ] /healthz returns 200 without touching dependencies
- [ ] /readyz checks DB and Redis with 1 s timeout; returns 503 when either is down (tested)

**S1-07 — Celery worker and beat wiring with a demo task** (3 pts · spec: SPEC §13.1)
- [ ] worker and beat compose services start from the backend image
- [ ] Demo task enqueued via transaction.on_commit runs in the worker (visible in logs)
- [ ] acks_late, reject_on_worker_lost, time limits configured
- [ ] Test runs tasks eagerly; one integration test uses a real worker

**S1-08 — React + Vite + TypeScript shell with router, Tailwind, TanStack Query, generated API client** (5 pts · spec: SPEC §3, §16)
- [ ] Vite dev server proxies /api and /ws to the backend
- [ ] App layout, React Router routes (placeholder pages), Tailwind configured
- [ ] make api-types generates TS types + openapi-fetch client from /api/schema/
- [ ] Home page calls /healthz through the generated client and shows status

**S1-09 — CI workflow (backend, frontend, contract) and Dependabot** (5 pts · spec: SDLC §6)
- [ ] ci.yml runs backend (ruff, mypy, makemigrations --check, pytest with Postgres+Redis services)
- [ ] frontend job runs eslint, prettier --check, tsc, vitest, build
- [ ] contract job fails if the generated client is stale
- [ ] Branch protection requires these checks; dependabot.yml for pip, npm, actions, docker

**S1-10 — ADR 0001 tech stack, README bootstrap, CLAUDE.md commands** (2 pts · spec: SPEC §3, §16.2)
- [ ] ADR 0001 lists chosen versions and why
- [ ] README: prerequisites, bootstrap steps, common commands, troubleshooting
- [ ] CLAUDE.md §6 commands verified to work

**S1-11 — Testing foundations: pytest-django, factory_boy, Vitest, coverage** (3 pts · spec: SPEC §15)
- [ ] make test runs backend and frontend suites
- [ ] User factory and API client fixtures exist
- [ ] Coverage reported in CI (no threshold yet)
- [ ] Human can explain unit vs integration vs e2e tests

**S1-12 — Engineering standards and automated quality gates** (3 pts · spec: ENGINEERING_STANDARDS §2, §7)
- [ ] pre-commit with ruff, ruff-format, mypy, eslint, prettier, gitleaks, commitlint (Conventional Commits + Jira key)
- [ ] mypy --strict for apps/, tsc strict, complexity limit 10 (ruff C901, eslint complexity)
- [ ] import-linter contracts for layers and app boundaries run in CI
- [ ] Base app layout (services/selectors/adapters), DomainError hierarchy and its single error mapping in place
- [ ] Human can explain SOLID, KISS/YAGNI, and the services/selectors layering with one example each

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S1-02 tooling primer → S1-01 Jira/GitHub setup → first branch & PR (README stub) to practice the workflow end to end |
| 2 | S1-03 Docker Compose stack (postgres, redis, rustfs, mailpit) → `make` targets |
| 3 | S1-04 Django skeleton + custom User + api container → S1-06 health endpoints |
| 4 | S1-05 DRF, error envelope, correlation IDs, logging → S1-07 Celery + beat |
| 5 | S1-08 React shell + generated client → S1-11 testing foundations |
| 6 | S1-12 engineering standards + quality gates → S1-09 CI + Dependabot → S1-10 ADR 0001 + README |
| 7 | Buffer · sprint review demo · retro · tag `v0.1.0` · refine Week 2 tickets |

---

## Break-it exercises

1. **Port clash:** start a second Postgres on 5432 locally, run `make up`, read the error, fix it. *Predict first:* which
   container fails and what message appears?
2. **Missing env var:** remove `DATABASE_URL` from `.env`. What does Django do on startup? Make it fail fast with a clear
   message.
3. **Migration drift:** change a model without creating a migration and push. Watch CI's `makemigrations --check` fail.
4. **Container restart:** `docker compose restart postgres` while `/readyz` is polled in a loop. Observe 200 → 503 → 200.
5. **Broken contract:** rename a field in a serializer without regenerating the TS client. Watch the `contract` job fail.
6. **Task before commit:** enqueue a Celery task *without* `on_commit` inside a transaction that then rolls back. The
   task still runs against data that doesn't exist. Then fix it with `on_commit`.
7. **Layer violation:** import another app's model into a view and write to it. Watch import-linter fail CI, then move
   the write into a service.

---

## Explain-back quiz

1. What is the difference between a Docker image and a container? Between a bind mount and a named volume?
2. Why does Django need a custom user model *before* the first migration?
3. Walk through what happens when the browser calls `GET /api/v1/healthz` — from Vite proxy to Django view to response.
4. What is a correlation ID and how would you use it to debug a slow request?
5. Why do we schedule Celery tasks with `transaction.on_commit`?
6. What does `acks_late=True` change about when a task can be lost or run twice?
7. What is OpenAPI, and what problem does a generated TypeScript client solve?
8. What does CI protect you from that "it works on my machine" doesn't?
9. What's the difference between `/healthz` and `/readyz`, and who uses each one?
10. Explain a story point. Why do we estimate in points instead of hours?
11. Why do views stay thin and business rules live in services? What does import-linter protect?
12. Give one example each of SOLID's Single Responsibility and Dependency Inversion from this week's code.

---

## Sprint review demo script
1. Fresh clone → `cp .env.example .env` → `make up` → `make migrate`.
2. Open the React app; show the health status fetched through the generated client.
3. Open Django admin, Mailpit UI, RustFS console.
4. Show a PR with all CI checks green and the Jira ticket showing the branch and PR.
5. Show a JSON log line with a correlation ID matching the response header.

## Exit criteria
- [ ] All Week 1 tickets Done in Jira; `v0.1.0` tagged
- [ ] Quiz answered; journal and retro written
- [ ] You can run the stack and tests without Claude's help
