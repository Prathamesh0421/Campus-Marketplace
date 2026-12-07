# Sprint Planning — CM Sprint 1 (Week 1)

**Dates:** 2026-12-06 → 2026-12-12
**Sprint goal:** A fresh clone starts the whole local stack with one command, Django and React talk to each other through a
generated API client, and every PR is checked by CI and tracked in Jira.

## Capacity
| Day | Planned hours | Notes |
|---|---|---|
| Sun 12-06 (1) | 8–9 | S1-02 primer, S1-01 Jira/GitHub, practice PR. If the day is short, S1-01 moves to Day 2 morning |
| Mon 12-07 (2) | 8–9 | S1-03 Docker Compose + Makefile |
| Tue 12-08 (3) | 8–9 | S1-04 Django skeleton + custom User, S1-06 health endpoints |
| Wed 12-09 (4) | 8–9 | S1-05 DRF/error envelope/logging, S1-07 Celery. **Mid-week check** |
| Thu 12-10 (5) | 8–9 | S1-08 React shell + generated client, S1-11 testing foundations |
| Fri 12-11 (6) | 8–9 | S1-12 quality gates, S1-09 CI + Dependabot, S1-10 ADR 0001 + README |
| Sat 12-12 (7) | lighter | Buffer, demo, retro, tag `v0.1.0`, refine Week 2 |
| **Total** | **~52** | |

Velocity last sprint: n/a (first sprint).

## Committed tickets
| Local ID | Jira | Summary | Points | Learning focus |
|---|---|---|---|---|
| S1-01 | CM-9 | Jira board, sprints, GitHub repo, branch protection, GitHub for Jira | 2 | Git, GitHub Flow, Scrum |
| S1-02 | CM-10 | Tooling primer: Git, terminal, Python/uv, Node, Docker basics | 3 | Image vs container, venv, lock files |
| S1-03 | CM-11 | Docker Compose stack + Makefile | 5 | Containers, volumes, health checks |
| S1-04 | CM-12 | Django skeleton, split settings, custom User | 5 | Project vs app, ORM, ASGI |
| S1-05 | CM-13 | DRF, OpenAPI, error envelope, correlation IDs, JSON logging | 5 | REST, exception handlers, structlog |
| S1-06 | CM-14 | /healthz and /readyz | 2 | Liveness vs readiness |
| S1-07 | CM-15 | Celery worker and beat, demo task | 3 | Broker, `on_commit`, `acks_late` |
| S1-08 | CM-16 | React + Vite + TS shell, generated API client | 5 | React, Vite proxy, OpenAPI client |
| S1-09 | CM-17 | CI workflow and Dependabot | 5 | Pipelines, service containers |
| S1-10 | CM-18 | ADR 0001, README bootstrap, CLAUDE.md commands | 2 | ADRs |
| S1-11 | CM-19 | Testing foundations | 3 | Test pyramid, factories |
| S1-12 | CM-20 | Engineering standards and quality gates | 3 | SOLID, layering, import-linter |

**Total committed:** 43 points

## Stretch (only if committed work is done)
None. If ahead, pull in refinement of Week 2 tickets.

## Risks and dependencies
- Beginner learning curve on Docker/Django (high): small slices, Day 7 buffer, one slice per session.
- S1-12 (quality gates) depends on the app layout from S1-04/S1-05; keep the order.
- S1-01: the first and only direct commit to `main` (`docs: add project plan`); needs `git init` and a GitHub repo created by the human.
- Mid-week rule (Day 4): if behind by more than ~8 points: use Day 7 buffer, then pre-work from next week, then shorten primers.
  Never cut tests, walkthroughs, or acceptance criteria.

## Carryover from last sprint (and why)
None.

## Housekeeping to do in S1-01
- `CLAUDE.md` and `docs/process/SDLC.md` use `CM-23` as the example for "listing state machine"; per `docs/jira/mapping.md` it is `CM-35`.
