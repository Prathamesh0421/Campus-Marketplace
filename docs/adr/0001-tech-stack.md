# ADR 0001: Pinned tech stack versions

- **Status:** Accepted
- **Date:** 2026-12-07
- **Deciders:** Prathamesh, Claude Code
- **Jira:** CM-12

## Context
SPEC §3 and CLAUDE.md rule 10 require choosing current stable versions at setup, locking them, and recording them.
This ADR starts with what exists after Sprint 1 slice S1-04 and is extended as later tickets add libraries
(DRF, Celery, Channels, frontend, Terraform). Library APIs were checked against current documentation, not memory.

## Decision
Use the versions below. Python dependencies are locked in `backend/uv.lock`.

| Component | Version | Notes |
|---|---|---|
| Python | 3.14.x (`requires-python >=3.14,<3.15`) | Runtime image `python:3.14-slim` |
| uv | 0.11.21 | Dependency manager; also pinned in the Dockerfile |
| Django | **5.2.20 (LTS)** | See "Options considered" |
| psycopg (+ binary) | 3.3.9 | psycopg 3, per SPEC §3 |
| argon2-cffi | 25.1.0 | Primary password hasher |
| uvicorn | 0.56.0 | ASGI server |
| djangorestframework | 3.18.3 | API layer (S1-05) |
| drf-spectacular | 0.30.0 | OpenAPI schema and Swagger UI; docs served only in `local` |
| structlog | 26.1.0 | JSON logs with correlation ID and redaction |
| djangorestframework-stubs | 3.18.2 | Dev only; types for strict mypy |
| pytest / pytest-django | 9.2.0 / 4.14.0 | Dev only |
| ruff / mypy / django-stubs | 0.17.6 / 2.4.1 / 6.1.3 | Dev only |
| PostgreSQL | 18.7 via `pgvector/pgvector:pg18-bookworm` | Local Compose image |
| Redis | `redis:8.8.5-alpine` | Local Compose image |
| RustFS | `rustfs/rustfs:1.0.7` (client `rc` v0.1.38) | Local S3-compatible store |
| Mailpit | `axllent/mailpit:v1.34.1` | Local SMTP catcher |

## Options considered
| Option | Pros | Cons |
|---|---|---|
| Django 5.2 LTS (chosen) | SPEC asks for the latest LTS; security fixes for years; Python 3.14 supported since 5.2.8 | Misses 6.x features we do not need |
| Django 6.1 (latest release) | Newest features | Short support window; third-party packages (DRF, Channels) lag behind new majors |

## Consequences
- Upgrading to the next LTS is a planned, separate ticket, not a drive-by change.
- Every new dependency must be added here when it is introduced.
- Moving from `5.2.x` patch releases is safe and expected (security fixes); `uv.lock` records the exact one.

## How to explain this in an interview
We pinned an LTS Django and recorded every version so a fresh clone builds the same system. We chose long-term
support over the newest release because the project's value is in correctness, and an LTS gives stable APIs and
security patches while the ecosystem (DRF, Channels) catches up.
