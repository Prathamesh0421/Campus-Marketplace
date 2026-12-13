# Local ID → Jira key mapping

Created in Jira project **CM** on 2026-12-06. Claude Code uses this table for branch names, commit messages, and PR titles
(e.g. local `S3-04` → branch `feat/CM-35-listing-state-machine`).

| Local ID | Jira key | Summary | Points | Sprint |
|---|---|---|---|---|
| E1 | [CM-1](https://sawantprathamesh21041999.atlassian.net/browse/CM-1) | **Epic: Foundations & team setup** | | CM Sprint 1 |
| S1-01 | [CM-9](https://sawantprathamesh21041999.atlassian.net/browse/CM-9) | Set up Jira board, sprints, GitHub repo, branch protection, GitHub for Jira | 2 | CM Sprint 1 |
| S1-02 | [CM-10](https://sawantprathamesh21041999.atlassian.net/browse/CM-10) | Tooling primer: Git, terminal, Python/uv, Node, Docker basics | 3 | CM Sprint 1 |
| S1-03 | [CM-11](https://sawantprathamesh21041999.atlassian.net/browse/CM-11) | Docker Compose stack: Postgres+pgvector, Redis, MinIO, Mailpit + Makefile | 5 | CM Sprint 1 |
| S1-04 | [CM-12](https://sawantprathamesh21041999.atlassian.net/browse/CM-12) | Django project skeleton with split settings and custom User model | 5 | CM Sprint 1 |
| S1-05 | [CM-13](https://sawantprathamesh21041999.atlassian.net/browse/CM-13) | DRF, OpenAPI, error envelope, correlation IDs, JSON logging | 5 | CM Sprint 1 |
| S1-06 | [CM-14](https://sawantprathamesh21041999.atlassian.net/browse/CM-14) | Health endpoints /healthz and /readyz | 2 | CM Sprint 1 |
| S1-07 | [CM-15](https://sawantprathamesh21041999.atlassian.net/browse/CM-15) | Celery worker and beat wiring with a demo task | 3 | CM Sprint 1 |
| S1-08 | [CM-16](https://sawantprathamesh21041999.atlassian.net/browse/CM-16) | React + Vite + TypeScript shell with router, Tailwind, TanStack Query, generated API client | 5 | CM Sprint 1 |
| S1-09 | [CM-17](https://sawantprathamesh21041999.atlassian.net/browse/CM-17) | CI workflow (backend, frontend, contract) and Dependabot | 5 | CM Sprint 1 |
| S1-10 | [CM-18](https://sawantprathamesh21041999.atlassian.net/browse/CM-18) | ADR 0001 tech stack, README bootstrap, CLAUDE.md commands | 2 | CM Sprint 1 |
| S1-11 | [CM-19](https://sawantprathamesh21041999.atlassian.net/browse/CM-19) | Testing foundations: pytest-django, factory_boy, Vitest, coverage | 3 | CM Sprint 1 |
| S1-12 | [CM-20](https://sawantprathamesh21041999.atlassian.net/browse/CM-20) | Engineering standards and automated quality gates | 3 | CM Sprint 1 |
| S1-13 | [CM-92](https://sawantprathamesh21041999.atlassian.net/browse/CM-92) | Per-slice study notes + backfill (S1-01..S1-04) | 2 | CM Sprint 1 |
| E2 | [CM-2](https://sawantprathamesh21041999.atlassian.net/browse/CM-2) | **Epic: Identity & campus accounts** | | CM Sprint 2 |
| S2-01 | [CM-21](https://sawantprathamesh21041999.atlassian.net/browse/CM-21) | Campuses and email-domain allowlist | 3 | CM Sprint 2 |
| S2-02 | [CM-22](https://sawantprathamesh21041999.atlassian.net/browse/CM-22) | Register with a university email | 5 | CM Sprint 2 |
| S2-03 | [CM-23](https://sawantprathamesh21041999.atlassian.net/browse/CM-23) | Verify email and resend verification | 3 | CM Sprint 2 |
| S2-04 | [CM-24](https://sawantprathamesh21041999.atlassian.net/browse/CM-24) | Login, rotating refresh cookie, logout, CSRF | 8 | CM Sprint 2 |
| S2-05 | [CM-25](https://sawantprathamesh21041999.atlassian.net/browse/CM-25) | Refresh-token reuse detection | 3 | CM Sprint 2 |
| S2-06 | [CM-26](https://sawantprathamesh21041999.atlassian.net/browse/CM-26) | Password reset request and confirm | 3 | CM Sprint 2 |
| S2-07 | [CM-27](https://sawantprathamesh21041999.atlassian.net/browse/CM-27) | Current user, profile update, public profile | 3 | CM Sprint 2 |
| S2-08 | [CM-28](https://sawantprathamesh21041999.atlassian.net/browse/CM-28) | Redis rate-limiting helper applied to auth endpoints | 3 | CM Sprint 2 |
| S2-09 | [CM-29](https://sawantprathamesh21041999.atlassian.net/browse/CM-29) | Frontend authentication flows | 8 | CM Sprint 2 |
| S2-10 | [CM-30](https://sawantprathamesh21041999.atlassian.net/browse/CM-30) | Permission helpers and campus-scoped querysets | 3 | CM Sprint 2 |
| S2-11 | [CM-31](https://sawantprathamesh21041999.atlassian.net/browse/CM-31) | Playwright setup and auth end-to-end test | 3 | CM Sprint 2 |
| E3 | [CM-3](https://sawantprathamesh21041999.atlassian.net/browse/CM-3) | **Epic: Listings & keyword search** | | CM Sprint 3 |
| S3-01 | [CM-32](https://sawantprathamesh21041999.atlassian.net/browse/CM-32) | Categories model, seed, and API | 2 | CM Sprint 3 |
| S3-02 | [CM-33](https://sawantprathamesh21041999.atlassian.net/browse/CM-33) | Create and view listings | 5 | CM Sprint 3 |
| S3-03 | [CM-34](https://sawantprathamesh21041999.atlassian.net/browse/CM-34) | Edit listing with optimistic concurrency | 5 | CM Sprint 3 |
| S3-04 | [CM-35](https://sawantprathamesh21041999.atlassian.net/browse/CM-35) | Listing status state machine | 5 | CM Sprint 3 |
| S3-05 | [CM-36](https://sawantprathamesh21041999.atlassian.net/browse/CM-36) | Soft delete and 'my listings' | 3 | CM Sprint 3 |
| S3-06 | [CM-37](https://sawantprathamesh21041999.atlassian.net/browse/CM-37) | Browse with filters, sorting, and cursor pagination | 5 | CM Sprint 3 |
| S3-07 | [CM-38](https://sawantprathamesh21041999.atlassian.net/browse/CM-38) | Keyword search with PostgreSQL full-text search | 5 | CM Sprint 3 |
| S3-08 | [CM-39](https://sawantprathamesh21041999.atlassian.net/browse/CM-39) | Frontend marketplace page: browse, search, filters | 5 | CM Sprint 3 |
| S3-09 | [CM-40](https://sawantprathamesh21041999.atlassian.net/browse/CM-40) | Frontend listing create/edit/detail and status controls | 8 | CM Sprint 3 |
| S3-10 | [CM-41](https://sawantprathamesh21041999.atlassian.net/browse/CM-41) | Development seed data (200 demo listings) | 2 | CM Sprint 3 |
| E4 | [CM-4](https://sawantprathamesh21041999.atlassian.net/browse/CM-4) | **Epic: Images, offers & notifications** | | CM Sprint 4 |
| S4-01 | [CM-42](https://sawantprathamesh21041999.atlassian.net/browse/CM-42) | Image upload slot with presigned POST | 5 | CM Sprint 4 |
| S4-02 | [CM-43](https://sawantprathamesh21041999.atlassian.net/browse/CM-43) | Finalize upload and image-processing worker | 5 | CM Sprint 4 |
| S4-03 | [CM-44](https://sawantprathamesh21041999.atlassian.net/browse/CM-44) | Staged-image cleanup job and presigned GET URLs | 2 | CM Sprint 4 |
| S4-04 | [CM-45](https://sawantprathamesh21041999.atlassian.net/browse/CM-45) | Frontend image uploader | 5 | CM Sprint 4 |
| S4-05 | [CM-46](https://sawantprathamesh21041999.atlassian.net/browse/CM-46) | Create offers | 5 | CM Sprint 4 |
| S4-06 | [CM-47](https://sawantprathamesh21041999.atlassian.net/browse/CM-47) | Offer transitions: accept, decline, withdraw, cancel | 5 | CM Sprint 4 |
| S4-07 | [CM-48](https://sawantprathamesh21041999.atlassian.net/browse/CM-48) | Auto-close offers when a listing is sold or deleted | 3 | CM Sprint 4 |
| S4-08 | [CM-49](https://sawantprathamesh21041999.atlassian.net/browse/CM-49) | Notifications API and email notifications | 5 | CM Sprint 4 |
| S4-09 | [CM-50](https://sawantprathamesh21041999.atlassian.net/browse/CM-50) | Frontend offers and notifications | 5 | CM Sprint 4 |
| S4-10 | [CM-51](https://sawantprathamesh21041999.atlassian.net/browse/CM-51) | Blocks and reports | 3 | CM Sprint 4 |
| S4-11 | [CM-52](https://sawantprathamesh21041999.atlassian.net/browse/CM-52) | Incident drill #1: worker killed during image processing + postmortem | 2 | CM Sprint 4 |
| E5 | [CM-5](https://sawantprathamesh21041999.atlassian.net/browse/CM-5) | **Epic: Conversations & real-time chat** | | CM Sprint 5 |
| S5-01 | [CM-53](https://sawantprathamesh21041999.atlassian.net/browse/CM-53) | Design doc: real-time messaging + ADR for per-user socket | 3 | CM Sprint 5 |
| S5-02 | [CM-54](https://sawantprathamesh21041999.atlassian.net/browse/CM-54) | Conversations: get-or-create, inbox, detail | 5 | CM Sprint 5 |
| S5-03 | [CM-55](https://sawantprathamesh21041999.atlassian.net/browse/CM-55) | Messages over REST with sequences and read cursors | 5 | CM Sprint 5 |
| S5-04 | [CM-56](https://sawantprathamesh21041999.atlassian.net/browse/CM-56) | Concurrency test: parallel sends produce gap-free sequences | 2 | CM Sprint 5 |
| S5-05 | [CM-57](https://sawantprathamesh21041999.atlassian.net/browse/CM-57) | WebSocket ticket auth and connection lifecycle | 5 | CM Sprint 5 |
| S5-06 | [CM-58](https://sawantprathamesh21041999.atlassian.net/browse/CM-58) | send_message over the socket with ack and fan-out | 5 | CM Sprint 5 |
| S5-07 | [CM-59](https://sawantprathamesh21041999.atlassian.net/browse/CM-59) | sync, read cursors, typing, and live notifications | 5 | CM Sprint 5 |
| S5-08 | [CM-60](https://sawantprathamesh21041999.atlassian.net/browse/CM-60) | Frontend realtime client (connection, recovery, dedupe) | 8 | CM Sprint 5 |
| S5-09 | [CM-61](https://sawantprathamesh21041999.atlassian.net/browse/CM-61) | Frontend chat UI | 5 | CM Sprint 5 |
| S5-10 | [CM-62](https://sawantprathamesh21041999.atlassian.net/browse/CM-62) | End-to-end chat test with reconnect | 3 | CM Sprint 5 |
| E6 | [CM-6](https://sawantprathamesh21041999.atlassian.net/browse/CM-6) | **Epic: AI-assisted hybrid search & evaluation** | | CM Sprint 6 |
| S6-01 | [CM-63](https://sawantprathamesh21041999.atlassian.net/browse/CM-63) | Design doc: assistant and hybrid retrieval + ADR for embedding model | 3 | CM Sprint 6 |
| S6-02 | [CM-64](https://sawantprathamesh21041999.atlassian.net/browse/CM-64) | Gemini adapter with timeouts, retries, fakes, and recorded fixtures | 5 | CM Sprint 6 |
| S6-03 | [CM-65](https://sawantprathamesh21041999.atlassian.net/browse/CM-65) | Embedding pipeline with version guard and backfill | 5 | CM Sprint 6 |
| S6-04 | [CM-66](https://sawantprathamesh21041999.atlassian.net/browse/CM-66) | Vector and hybrid (RRF) retrieval | 5 | CM Sprint 6 |
| S6-05 | [CM-67](https://sawantprathamesh21041999.atlassian.net/browse/CM-67) | SearchPlan, assistant endpoint, fallback, and quota | 5 | CM Sprint 6 |
| S6-06 | [CM-68](https://sawantprathamesh21041999.atlassian.net/browse/CM-68) | Grounded explanations and prompt-injection tests | 3 | CM Sprint 6 |
| S6-07 | [CM-69](https://sawantprathamesh21041999.atlassian.net/browse/CM-69) | Evaluation corpus generator: 10,000 frozen listings | 5 | CM Sprint 6 |
| S6-08 | [CM-70](https://sawantprathamesh21041999.atlassian.net/browse/CM-70) | Intents, 600 queries, labels, splits, and label audit | 5 | CM Sprint 6 |
| S6-09 | [CM-71](https://sawantprathamesh21041999.atlassian.net/browse/CM-71) | Evaluator, dev tuning, and frozen test run | 5 | CM Sprint 6 |
| S6-10 | [CM-72](https://sawantprathamesh21041999.atlassian.net/browse/CM-72) | Frontend assistant mode | 3 | CM Sprint 6 |
| E7 | [CM-7](https://sawantprathamesh21041999.atlassian.net/browse/CM-7) | **Epic: Reliability, performance & evidence** | | CM Sprint 7 |
| S7-01 | [CM-73](https://sawantprathamesh21041999.atlassian.net/browse/CM-73) | Transactional outbox and dispatcher | 5 | CM Sprint 7 |
| S7-02 | [CM-74](https://sawantprathamesh21041999.atlassian.net/browse/CM-74) | Idempotency keys for create commands | 5 | CM Sprint 7 |
| S7-03 | [CM-75](https://sawantprathamesh21041999.atlassian.net/browse/CM-75) | Audit log, dead-letter records, admin diagnostics | 5 | CM Sprint 7 |
| S7-04 | [CM-76](https://sawantprathamesh21041999.atlassian.net/browse/CM-76) | Redis caching with versioned keys and measurement | 3 | CM Sprint 7 |
| S7-05 | [CM-77](https://sawantprathamesh21041999.atlassian.net/browse/CM-77) | Observability: metrics, dashboards, correlation through Celery | 5 | CM Sprint 7 |
| S7-06 | [CM-78](https://sawantprathamesh21041999.atlassian.net/browse/CM-78) | HA profile and recovery harness with 4 fault scenarios | 8 | CM Sprint 7 |
| S7-07 | [CM-79](https://sawantprathamesh21041999.atlassian.net/browse/CM-79) | k6 WebSocket load test and ramp test | 5 | CM Sprint 7 |
| S7-08 | [CM-80](https://sawantprathamesh21041999.atlassian.net/browse/CM-80) | Security test suite | 3 | CM Sprint 7 |
| S7-09 | [CM-81](https://sawantprathamesh21041999.atlassian.net/browse/CM-81) | Runbooks and incident drills #2 and #3 | 3 | CM Sprint 7 |
| E8 | [CM-8](https://sawantprathamesh21041999.atlassian.net/browse/CM-8) | **Epic: Cloud deployment & v1.0 release** | | CM Sprint 8 |
| S8-01 | [CM-82](https://sawantprathamesh21041999.atlassian.net/browse/CM-82) | Cloud primer, AWS account hardening, and cloud design doc | 3 | CM Sprint 8 |
| S8-02 | [CM-83](https://sawantprathamesh21041999.atlassian.net/browse/CM-83) | Production Docker images and settings | 3 | CM Sprint 8 |
| S8-03 | [CM-84](https://sawantprathamesh21041999.atlassian.net/browse/CM-84) | Terraform bootstrap (state) and network module | 5 | CM Sprint 8 |
| S8-04 | [CM-85](https://sawantprathamesh21041999.atlassian.net/browse/CM-85) | Terraform data module: RDS, ElastiCache, S3, Secrets Manager | 5 | CM Sprint 8 |
| S8-05 | [CM-86](https://sawantprathamesh21041999.atlassian.net/browse/CM-86) | Terraform compute and edge: ECR, ECS services, ALB, ACM, Route 53, IAM | 8 | CM Sprint 8 |
| S8-06 | [CM-87](https://sawantprathamesh21041999.atlassian.net/browse/CM-87) | Deploy workflow with migrations, smoke tests, and rollback | 5 | CM Sprint 8 |
| S8-07 | [CM-88](https://sawantprathamesh21041999.atlassian.net/browse/CM-88) | SES email, CloudWatch alarms, log retention | 3 | CM Sprint 8 |
| S8-08 | [CM-89](https://sawantprathamesh21041999.atlassian.net/browse/CM-89) | Cloud evidence run and teardown record | 3 | CM Sprint 8 |
| S8-09 | [CM-90](https://sawantprathamesh21041999.atlassian.net/browse/CM-90) | v1.0.0 release, README, demo video, evidence index, resume bullets | 3 | CM Sprint 8 |
| S8-10 | [CM-91](https://sawantprathamesh21041999.atlassian.net/browse/CM-91) | Final retrospective and whole-system explain-back | 2 | CM Sprint 8 |
