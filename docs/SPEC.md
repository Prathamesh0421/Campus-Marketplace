# Campus Marketplace — System Specification

*Student-only peer marketplace with hybrid AI search and real-time chat.*

| Field | Value |
|---|---|
| Version | 2.0 (revised from "CampusLoop End-to-End Implementation Plan", 14 Nov 2026) |
| Revision date | 6 December 2026 |
| Jira project | **CM** (Scrum, 1-week sprints) |
| Timeline | 8 weeks; see `docs/ROADMAP.md` |
| Status | Planned. All metrics are **targets** until the evidence gates in Section 18 pass. |

This document is the **source of truth for behavior**. The weekly files in `docs/weeks/` say *when* to build each
part; this file says *what* it must do. Changes to the rules here need an approved ADR (`docs/adr/`).

### What changed from the original plan

| Change | Why |
|---|---|
| Name **CampusLoop → Campus Marketplace**, Jira key **CM** | Product decision |
| **One WebSocket per user** (carries every conversation plus notifications) replaces one socket per conversation | The original could not deliver "real-time notifications" for chats you don't have open or for offers |
| **Per-campus marketplace**: listings, conversations, and search are scoped to the user's campus | The original implied campus scoping but never stored or enforced it |
| **Auto-close OPEN offers when a listing is SOLD or deleted**; ACCEPTED offers can be CANCELLED | The original left these cases undefined |
| **No location field**; `campus_area` removed from the search plan | Decided not to model location; keeps the plan consistent |
| **Added missing pieces**: login/refresh/logout/password reset, finalize upload, list endpoints, read cursors, notifications, blocks, reports, categories, campuses | Required by the original's own workflows but never specified |
| **WebSocket authentication** via a short-lived single-use ticket | Browsers cannot send an Authorization header on a WebSocket |
| **MVP first**: outbox, idempotency keys, audit log, and caching are added in Week 7 as lessons | The human is a beginner; each pattern is introduced after seeing the problem it solves |
| **Realistic search evaluation**: varied listing text, hard query types, frozen 500-query test set separate from a 100-query dev set | Template data with attribute-derived labels made the 85% target nearly self-fulfilling |
| **Chat latency measured in one load-generator process** (no clock synchronization) plus a **ramp-to-breaking-point** test | Simpler and more informative |
| **Lighter cloud in Week 8**: one AWS environment via Terraform; CloudFront, autoscaling, multi-environment, and dashboards deferred | Fits 8 weeks |
| Corrected architecture diagram | The original showed the load balancer routing to Celery and Gemini |

---

## 1. Purpose, Scope, and Success Criteria

Campus Marketplace lets verified students at a university list items, find items (with filters, keyword search, and a
natural-language assistant), make offers, and chat with buyers or sellers in real time. It does **not** handle
payment or guarantee any transaction.

### In scope
- University-email registration and verification, password login, JWT sessions, password reset, profiles,
  blocking, reporting.
- Campus isolation: users only see and interact with people and listings from their own campus.
- Listings: create, edit, soft delete, categories, condition, price, up to 8 images, and seller-controlled
  `AVAILABLE` / `PENDING` / `SOLD` states with optimistic concurrency.
- Offers with an auditable state machine, auto-closing when a listing is sold or deleted.
- Browse, filter, keyword search (PostgreSQL full-text), vector search (pgvector), hybrid ranking (reciprocal rank
  fusion), and a Gemini assistant that turns natural language into a validated search plan and explains results.
- Persistent buyer–seller conversations per listing, delivered over one authenticated WebSocket per user, with
  acknowledgements, ordered sequences, reconnect recovery, unread counts, and persisted notifications.
- Celery background jobs for image processing, embeddings, email, notifications, and cleanup.
- Reliability patterns (Week 7): transactional outbox, idempotency keys, audit log, Redis caching, dead-letter
  records, admin diagnostics.
- Tests at every layer, search relevance evaluation, chat load and recovery testing, observability.
- Docker-based local development, GitHub Actions CI, and a Terraform-managed AWS deployment.

### Explicit non-goals
- No payments, checkout, escrow, shipping, reservations, holds, timers, or dispute resolution.
- `PENDING` is a communication state only. It creates no hold, timer, or buyer entitlement.
- The AI never buys, accepts offers, changes listings, writes SQL, or makes moderation decisions.
- No microservices. This is a **modular monolith** with clear module boundaries and separately scaled workers.
- No native mobile apps. The web app is responsive.
- No cross-campus marketplace.

### Acceptance targets (become resume claims only after Section 18 gates pass)

| Area | Target | Evidence |
|---|---|---|
| Marketplace integrity | Only the listing owner changes listing status; every offer and message is traceable; no cross-campus access | Permission, transition, concurrency, isolation, and audit tests |
| Search relevance | Assistant pipeline reaches **≥ 85% Hit Rate@5** on the frozen **500-query** test set over **10,000** synthetic listings | Frozen dataset, evaluator, raw rankings, report incl. failures and baselines |
| Chat latency | **100 concurrent WebSocket clients**, **p95 send→receive < 500 ms** for 10 minutes | Versioned k6 script, environment declaration, result JSON + report |
| Chat recovery | **Zero loss** of acknowledged messages across client disconnects, API process kills, Redis restart, and dropped broadcasts | Recovery harness, DB checks, sequence-gap checks |
| Deployment | Fresh clone → running locally from documented commands; one Terraform-managed AWS environment deploys via CI and passes smoke tests | README, CI logs, smoke test output, teardown record |

---

## 2. Architecture

### 2.1 Style
A **modular monolith**: one Django project running under an ASGI server, so REST endpoints and WebSocket consumers
share authentication, models, and domain services. Background work runs in separate **Celery** worker processes from
the same codebase. One PostgreSQL database is the system of record.

Why not microservices? Each service would need its own deployment, data store, and network contracts, and
cross-service consistency would need distributed transactions or sagas. That is a lot of accidental complexity for a
solo project. Module boundaries (Section 4) keep the option open: a module that talks to others only through its
service functions can later be extracted.

### 2.2 Runtime components

```mermaid
flowchart TB
    Browser["Browser<br/>React + TypeScript SPA"]
    LB["Load balancer / reverse proxy<br/>(local: Vite proxy or nginx · cloud: ALB with TLS)"]
    Web["Static frontend<br/>(nginx container in cloud)"]
    API["Django ASGI app<br/>DRF REST · Channels WebSockets · admin"]
    Worker["Celery workers<br/>images · embeddings · email · notifications · outbox"]
    Beat["Celery beat<br/>scheduled jobs"]
    PG[("PostgreSQL + pgvector<br/>source of truth")]
    Redis[("Redis<br/>broker · channel layer · cache · rate limits · WS tickets")]
    S3[("S3 / RustFS<br/>listing images")]
    Gemini["Gemini API<br/>search plans · embeddings · explanations"]
    Mail["Email<br/>(local: Mailpit · cloud: SES)"]

    Browser -- "HTTPS / WSS" --> LB
    LB -- "/ (static)" --> Web
    LB -- "/api, /ws, /admin" --> API
    Browser -- "presigned POST/GET" --> S3
    API --> PG
    API --> Redis
    API -- "presign only" --> S3
    API -- "plan / embed / explain" --> Gemini
    Beat -- "enqueue" --> Redis
    Redis -- "tasks" --> Worker
    Worker --> PG
    Worker --> S3
    Worker -- "embeddings" --> Gemini
    Worker --> Mail
    Worker -- "group_send" --> Redis
```

**Corrections vs. the original diagram:** the browser never talks to Celery or Gemini; the load balancer routes only
to the frontend and the API; Django hands tasks to Celery *through Redis* (the broker); there is no Redis↔S3 or
Gemini↔S3 link.

### 2.3 Authority boundaries

| Component | Responsibility | Boundary |
|---|---|---|
| React app | Routes, forms, optimistic UI, search, assistant, chat UI, socket lifecycle | Never trusted for ownership, status, price, or campus decisions |
| Django API | Auth, validation, domain commands, REST, WebSocket consumers, admin | Only domain services mutate marketplace state |
| PostgreSQL + pgvector | Users, listings, offers, messages, notifications, embeddings, outbox, audit | System of record for all durable behavior |
| Celery workers | Image processing, embeddings, email, notifications, outbox dispatch, cleanup | Jobs are idempotent and call domain services instead of bypassing rules |
| Redis | Broker, channel layer, cache, rate limits, presence/typing, WS tickets | Loss may reduce performance or liveness but must not corrupt or lose durable state |
| Gemini | Structured search plan, embeddings, grounded explanation | Cannot execute SQL or mutate any record; output is validated or discarded |
| S3 / RustFS | Original and derived listing images | Access only through short-lived presigned URLs bound to server-chosen keys |

### 2.4 Request path (MVP, Weeks 1–6)
1. Browser sends a REST request or opens the WebSocket through the proxy/load balancer.
2. The API authenticates, validates input, checks permissions and state-transition rules, and commits to PostgreSQL.
3. Follow-up work (send email, process image, embed listing, push to sockets) is scheduled with
   `transaction.on_commit(...)` so it runs **only if the commit succeeds**.
4. Celery workers perform the work idempotently.

### 2.5 Request path (after Week 7)
Step 3 changes: the same transaction writes an **outbox event** row. A dispatcher claims unpublished rows with
`SELECT … FOR UPDATE SKIP LOCKED`, publishes the Celery task, and marks the row published only after the broker
accepts it. This closes the gap where the commit succeeds but the process dies before enqueueing (demonstrated in a
Week 7 break-it exercise).

---

## 3. Technology Stack

Pick current stable versions at setup, record them in lock files, and document them in `docs/adr/0001-tech-stack.md`.
Verify APIs against current documentation, not memory (especially Gemini SDK, model names, and embedding dimensions).

| Layer | Choice | Notes |
|---|---|---|
| Backend language/tooling | Python 3 (current stable), **uv**, ruff, mypy + django-stubs | uv manages the virtualenv and lock file |
| Web framework | **Django** (latest LTS compatible with Channels/DRF), **Django REST Framework**, **drf-spectacular** (OpenAPI) | Custom user model from the first migration |
| Auth | **djangorestframework-simplejwt** (with token blacklist), **argon2-cffi** | Access token in memory; refresh token in HttpOnly cookie |
| Real-time | **Django Channels**, **channels-redis**, ASGI server (**uvicorn** or **daphne**) | |
| Async jobs | **Celery** + Redis broker, Celery beat | |
| Database | **PostgreSQL** with **pgvector**, **psycopg 3**, `pgvector` Python package | Docker image `pgvector/pgvector` locally |
| Validation | **Pydantic v2** for AI schemas and settings | DRF serializers for REST |
| AI | **Gemini API** via the official Google Gen AI Python SDK | Model IDs and embedding dimension pinned in ADR |
| Storage | **boto3**; **RustFS** locally, **S3** in cloud; **Pillow** for images | |
| Email | **Mailpit** locally; **Amazon SES** (sandbox) in cloud | |
| Logging/metrics | **structlog** (JSON logs), **prometheus-client**; Prometheus + Grafana locally (Week 7) | CloudWatch in cloud |
| Backend tests | **pytest**, **pytest-django**, **pytest-asyncio**, **factory_boy**, `channels.testing` | |
| Frontend | **Vite**, **React**, **TypeScript**, **React Router**, **TanStack Query**, **React Hook Form** + **Zod**, **Tailwind CSS** | |
| API client | **openapi-typescript** + **openapi-fetch**, generated from the backend schema | `make api-types` |
| Frontend tests | **Vitest**, **Testing Library**, **MSW**, **Playwright** | |
| Load/recovery tests | **k6** (WebSocket load), Python **websockets** harness (recovery) | |
| Infra | **Docker**, **Docker Compose**, **Terraform**, **GitHub Actions**, AWS (ECS Fargate, ALB, RDS, ElastiCache, S3, ECR, Secrets Manager, CloudWatch, Route 53, ACM, SES) | |
| Project management | **Jira** (project CM) + GitHub for Jira app | See `docs/process/SDLC.md` |

---

## 4. Domain Modules (Django apps)

Each app owns its models and exposes **service functions** (e.g., `listings.services.change_status(...)`). Other apps
call those services, never another app's models directly for writes. Views and consumers are thin: parse input → call
service → serialize output.

| App | Owns |
|---|---|
| `accounts` | User (custom model), campuses, campus email domains, one-time tokens (verify/reset), profiles, blocks, permission helpers |
| `listings` | Categories, listings, listing state machine, listing images, search vector maintenance |
| `offers` | Offers and their state machine; auto-close handler called by `listings` services |
| `conversations` | Conversations, messages, sequence allocation, read cursors, unread counts |
| `realtime` | Channels consumer, WS ticket issuing/redeeming, protocol parsing, group fan-out helpers |
| `notifications` | Notification records, creation helpers, delivery to sockets, email notifications |
| `search` | Keyword/vector/hybrid retrieval, rank fusion, embeddings, Gemini adapter, SearchPlan, explanations, assistant query log, evaluation code |
| `operations` | Health checks, correlation IDs, error envelope, rate-limit helpers, reports (moderation), and from Week 7: outbox, idempotency, audit, failed jobs, diagnostics |
| `common` | Base model mixins (UUID PK, timestamps), shared enums, utilities |

---

## 5. Business Rules

### 5.1 Campus isolation
- A campus has one or more allowlisted email domains (e.g., `university.edu`, `alumni.university.edu`). Registration
  maps the email domain to a campus; unknown domains are rejected.
- `users.campus_id` is set at registration and is immutable through the API.
- `listings.campus_id` and `conversations.campus_id` are copied from the seller at creation and never change.
- **Every** query for listings, offers, conversations, messages, notifications, and public profiles filters by the
  requester's campus. A resource from another campus returns **404**.

### 5.2 Listing state machine

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE: create (validated)
    AVAILABLE --> PENDING: seller
    AVAILABLE --> SOLD: seller
    PENDING --> AVAILABLE: seller
    PENDING --> SOLD: seller
    SOLD --> AVAILABLE: seller relists
    AVAILABLE --> Deleted: seller or staff (soft delete)
    PENDING --> Deleted: seller or staff
    SOLD --> Deleted: seller or staff
```

| From | To | Actor | Side effects (same transaction) |
|---|---|---|---|
| AVAILABLE | PENDING | Seller | none (open offers stay OPEN) |
| AVAILABLE / PENDING | SOLD | Seller | all OPEN offers → CLOSED (`LISTING_SOLD`); notify those buyers |
| PENDING | AVAILABLE | Seller | none |
| SOLD | AVAILABLE | Seller | none (closed offers stay closed) |
| any | soft-deleted | Seller or staff | OPEN and ACCEPTED offers → CLOSED (`LISTING_DELETED`); notify buyers; listing hidden everywhere except to its seller's history and staff |

- Visibility: default browse/search shows `AVAILABLE`; `include_pending=true` adds `PENDING`. `SOLD` and deleted
  listings never appear in browse/search. A listing detail page for `PENDING`/`SOLD` is still viewable by
  same-campus users (shows status); deleted returns 404 except to the seller.
- **Optimistic concurrency:** every listing has an integer `version`. Updates require the expected version
  (`If-Match` header for PATCH/DELETE; `expected_version` in the body for commands). The update is a conditional
  `UPDATE … WHERE id = ? AND version = ?`; zero rows updated → **409 `VERSION_CONFLICT`** with the current version.
  A missing precondition → **428 `PRECONDITION_REQUIRED`**.
- Every successful mutation increments `version`.
- Editing title, description, category, condition, or price updates `search_vector` in the same transaction and
  schedules re-embedding (Section 11.5).

### 5.3 Offer state machine

```mermaid
stateDiagram-v2
    [*] --> OPEN: buyer creates (listing AVAILABLE)
    OPEN --> ACCEPTED: seller accepts
    OPEN --> DECLINED: seller declines
    OPEN --> WITHDRAWN: buyer withdraws
    OPEN --> CLOSED: listing SOLD or deleted (system)
    ACCEPTED --> CANCELLED: buyer or seller cancels
    ACCEPTED --> CLOSED: listing deleted (system)
```

| Rule | Detail |
|---|---|
| Create | Buyer is verified, same campus, not the seller, not blocked in either direction; listing is `AVAILABLE`; amount 1 – 1,000,000 cents; optional message ≤ 500 chars |
| One open offer | At most one `OPEN` offer per (listing, buyer) — partial unique index |
| One accepted offer | At most one `ACCEPTED` offer per listing — partial unique index. Accepting while another is ACCEPTED → 409 `INVALID_TRANSITION` |
| Accept / decline | Seller only; offer must be `OPEN`; listing must be `AVAILABLE` or `PENDING` |
| Withdraw | Buyer only; offer must be `OPEN` |
| Cancel | Buyer or seller; offer must be `ACCEPTED` (deal fell through) |
| Close | System only, triggered by listing SOLD/deleted; sets `close_reason` |
| Listing status | Accepting an offer **does not** change listing status. The UI suggests "Mark as Pending?" as a separate seller action |
| Versioning | Offer transitions require `expected_version` → 409 on mismatch |
| Notifications | Each transition notifies the other party (Section 5.5) |

### 5.4 Conversations and messages
- A conversation is unique per (listing, buyer). Only a **buyer** can start one (seller replies). Starting is
  get-or-create: calling twice returns the same conversation.
- A conversation can be started for `AVAILABLE` or `PENDING` listings. Existing conversations remain readable and
  writable after the listing is SOLD (to arrange pickup) but become **read-only** if the listing is deleted or either
  user blocks the other.
- Messages: 1–2,000 characters of plain text (rendered as text, never HTML). Each message has a per-conversation
  `sequence` starting at 1 with no gaps.
- Sending a message also advances the **sender's** read cursor to that sequence.
- Unread count for a user = `conversation.last_sequence − cursor.last_read_sequence`.

### 5.5 Notifications
Persisted rows, pushed live over the user's socket after commit, and fetchable later.

| Type | Recipient | Trigger |
|---|---|---|
| `OFFER_RECEIVED` | Seller | Offer created |
| `OFFER_ACCEPTED` / `OFFER_DECLINED` | Buyer | Seller transition |
| `OFFER_WITHDRAWN` | Seller | Buyer withdraws |
| `OFFER_CANCELLED` | Other party | Cancel |
| `OFFER_CLOSED` | Buyer | Listing sold/deleted |
| `CONVERSATION_STARTED` | Seller | First message in a new conversation |

New messages are **not** notifications (that would be noisy); they arrive as `message_created` events and unread
counts. Email notification (optional per-user setting, default on) is sent for `OFFER_RECEIVED` and `OFFER_ACCEPTED`
only.

### 5.6 Blocking and reports
- A user can block another same-campus user. Blocking is one-directional to record but **symmetric in effect**: neither
  can make offers to the other, start conversations, or send messages; existing conversations become read-only.
- Users can report a listing, user, or message with a reason (`SPAM`, `SCAM`, `PROHIBITED_ITEM`, `HARASSMENT`,
  `OTHER`) and optional details. Staff review reports in Django admin and can soft-delete listings or deactivate
  users (with a recorded reason).

---

## 6. Data Model

Conventions: UUID primary keys (`id`), `created_at`/`updated_at` UTC timestamps, money in integer cents, enums stored
as text with `CHECK` constraints, soft delete via `deleted_at`. **Use a custom user model from the very first
migration** (changing later is painful in Django).

### 6.1 Tables (MVP, Weeks 1–6)

| Table | Key fields | Constraints and notes |
|---|---|---|
| `campuses` | id, name, slug, is_active | slug unique |
| `campus_email_domains` | id, campus_id, domain | domain unique, stored lowercase |
| `users` | id, email, password (Argon2), campus_id, display_name, verified_at, is_active, is_staff, email_notifications, created_at | case-insensitive unique email (unique index on `lower(email)`); campus required |
| `one_time_tokens` | id, user_id, purpose (`VERIFY_EMAIL`, `RESET_PASSWORD`), token_hash, expires_at, used_at | token_hash unique; store only SHA-256 of the token; verify: 24 h, reset: 1 h |
| `user_blocks` | blocker_id, blocked_id, created_at | PK (blocker, blocked); CHECK blocker ≠ blocked |
| `reports` | id, reporter_id, target_type, target_id, reason, details, status, reviewed_by, reviewed_at, resolution_note | status `OPEN`/`DISMISSED`/`ACTIONED` |
| `categories` | id, slug, name, sort_order, is_active | slug unique; ~12 seeded (FURNITURE, ELECTRONICS, TEXTBOOKS, CLOTHING, KITCHEN, SPORTS, BIKES, DECOR, APPLIANCES, MUSIC, TICKETS, OTHER) |
| `listings` | id, campus_id, seller_id, category_id, title (3–120), description (≤ 5,000), condition, price_cents, status, version, search_vector (tsvector), status_changed_at, deleted_at, created_at, updated_at | CHECK price 0–1,000,000; CHECK condition in (`NEW`, `LIKE_NEW`, `GOOD`, `FAIR`, `POOR`); CHECK status in (`AVAILABLE`, `PENDING`, `SOLD`) |
| `listing_images` | id, listing_id, uploader_id, object_key, position, content_type, byte_size, checksum_sha256, width, height, status, rejection_reason, variants (jsonb), created_at | object_key unique; status `STAGED`/`PROCESSING`/`READY`/`REJECTED`; partial unique (listing_id, position) where status ≠ REJECTED; max 8 non-rejected per listing (service check) |
| `offers` | id, listing_id, buyer_id, seller_id, amount_cents, message, status, close_reason, version, decided_at, created_at, updated_at | CHECK buyer ≠ seller; CHECK amount 1–1,000,000; partial unique (listing_id, buyer_id) where status = OPEN; partial unique (listing_id) where status = ACCEPTED; CHECK (status = CLOSED) ⇔ close_reason not null |
| `conversations` | id, campus_id, listing_id, buyer_id, seller_id, last_sequence, last_message_at, created_at | unique (listing_id, buyer_id); CHECK buyer ≠ seller; last_sequence ≥ 0 |
| `messages` | id, conversation_id, sender_id, client_message_id (uuid), sequence, body, created_at | unique (conversation_id, sequence); unique (conversation_id, sender_id, client_message_id); CHECK length(body) 1–2,000 |
| `conversation_reads` | conversation_id, user_id, last_read_sequence, updated_at | PK (conversation_id, user_id); only moves forward (`GREATEST`) and never above `last_sequence` |
| `notifications` | id, recipient_id, type, payload (jsonb: ids + short display text), created_at, read_at | index (recipient_id, created_at desc) |
| `listing_embeddings` | listing_id (PK), source_version, model, dimension, embedding vector(D), embedded_at | Used only when `source_version = listings.version` |
| `assistant_queries` | id, user_id, campus_id, query_text, plan (jsonb), plan_valid, fallback_reason, retrieved_ids, model, prompt_version, latency_ms, created_at | `query_text` deleted after 30 days by a cleanup job; never logged elsewhere |

### 6.2 Tables added in Week 7

| Table | Key fields | Constraints and notes |
|---|---|---|
| `outbox_events` | id, aggregate_type, aggregate_id, event_type, payload, created_at, available_at, published_at, attempts, last_error | partial index on (available_at) where published_at is null |
| `idempotency_records` | id, actor_id, scope, key, request_hash, state (`IN_PROGRESS`/`COMPLETED`), response_code, response_body, created_at, expires_at | unique (actor_id, scope, key); 24 h retention |
| `audit_events` | id, actor_id, action, resource_type, resource_id, campus_id, metadata, correlation_id, created_at | append-only (a DB trigger rejects UPDATE/DELETE) |
| `failed_jobs` | id, task_name, task_id, args (redacted), error, attempts, created_at, resolved_at | dead-letter record for terminal Celery failures |

### 6.3 Indexes

| Index | Purpose |
|---|---|
| `listings (campus_id, status, category_id, created_at desc)` where deleted_at is null | Default browse and filters |
| `listings (campus_id, status, price_cents)` where deleted_at is null | Price filter/sort |
| `GIN (search_vector)` | Full-text search |
| `listings (seller_id, created_at desc)` | "My listings" |
| HNSW on `listing_embeddings.embedding` (cosine) | Added in Week 6 **after** measuring exact search; record before/after latency and recall |
| `messages (conversation_id, sequence)` (the unique constraint) | History and sync |
| `conversations (buyer_id, last_message_at desc)`, `(seller_id, last_message_at desc)` | Inbox |
| `offers (listing_id, status)`, `(buyer_id, created_at desc)`, `(seller_id, status, created_at desc)` | Offer lists |
| `notifications (recipient_id, created_at desc)` | Notification feed |
| `outbox_events (available_at) where published_at is null` | Dispatcher claiming |

Every index must be justified by a query in `EXPLAIN ANALYZE` output saved in the week's PR.

### 6.4 Transaction boundaries
- Listing mutation + version increment + `search_vector` update + offer auto-close + notifications (+ audit + outbox
  after Week 7) commit **together**.
- Message: lock conversation row (`SELECT … FOR UPDATE`) → increment `last_sequence` → insert message → advance
  sender's read cursor → commit **before** acknowledging or broadcasting.
- Offer transition + notification (+ audit) commit together. Listing status is never changed by offer commands.
- S3 calls are never inside a database transaction. Uploads are staged and attached by an idempotent finalize command.
- Socket pushes, emails, and task enqueues happen **after commit** (`on_commit` in MVP; outbox after Week 7).

---

## 7. REST API

### 7.1 Conventions
- Prefix `/api/v1`. JSON bodies. UTC ISO-8601 timestamps. UUID identifiers. Cursor pagination (`?cursor=…&limit=…`,
  response `{results, next_cursor}`), default limit 20, max 50.
- Error envelope for every non-2xx response:
  ```json
  {"error": {"code": "VERSION_CONFLICT", "message": "Listing was changed by another request.",
             "field_errors": {}, "correlation_id": "c0a8…", "retryable": false,
             "details": {"current_version": 7}}}
  ```
- Error codes: `VALIDATION_ERROR` (400), `NOT_AUTHENTICATED` (401), `EMAIL_NOT_VERIFIED` (403), `PERMISSION_DENIED`
  (403), `BLOCKED` (403), `NOT_FOUND` (404), `METHOD_NOT_ALLOWED` (405, with `Allow`; ADR 0002),
  `VERSION_CONFLICT` (409), `INVALID_TRANSITION` (409),
  `IDEMPOTENCY_KEY_REUSED` (422), `IDEMPOTENCY_IN_PROGRESS` (409), `PRECONDITION_REQUIRED` (428), `RATE_LIMITED`
  (429, with `Retry-After`), `DEPENDENCY_UNAVAILABLE` (503), `INTERNAL_ERROR` (500).
- Every response carries `X-Request-ID` (correlation ID; accepted from the client if well-formed, otherwise generated).
- Never expose credentials, internal prompts, stack traces, other users' emails, or cross-campus data.
- OpenAPI schema at `/api/schema/`, interactive docs at `/api/docs/` (local only). The frontend client is generated
  from it; CI fails if the generated client is stale.
- From Week 7: `Idempotency-Key` header accepted (and required by the frontend) on `POST /offers`,
  `POST /conversations`, `POST /conversations/{id}/messages`, and `POST /listings`.

### 7.2 Endpoints

**Auth and account**

| Method & path | Auth | Behavior |
|---|---|---|
| `POST /auth/register` | Public | `{email, password, display_name}`. Domain must be allowlisted. Creates unverified user, emails a verification link. Always returns 202 with the same message (do not reveal whether the email exists) |
| `POST /auth/verify-email` | Token | `{token}` → marks verified, returns access token, sets refresh cookie |
| `POST /auth/resend-verification` | Public | `{email}` → 202 always; throttled |
| `POST /auth/login` | Public | `{email, password}` → access token + refresh cookie. Unverified → 403 `EMAIL_NOT_VERIFIED` |
| `POST /auth/refresh` | Refresh cookie + CSRF | Rotates refresh token; returns new access token. Reuse of a rotated token revokes all the user's refresh tokens |
| `POST /auth/logout` | Refresh cookie + CSRF | Blacklists refresh token, clears cookie |
| `POST /auth/password-reset/request` | Public | `{email}` → 202 always; emails reset link if account exists |
| `POST /auth/password-reset/confirm` | Token | `{token, new_password}` → sets password, revokes all refresh tokens |
| `GET /auth/me` | Access | Current user, campus, verification status |
| `PATCH /me/profile` | Access | `display_name`, `email_notifications` |
| `GET /users/{id}` | Verified | Public profile (display name, member since, active listing count). Same campus only |
| `GET /me/blocks` · `POST /me/blocks` · `DELETE /me/blocks/{user_id}` | Verified | Manage blocks |
| `POST /reports` | Verified | `{target_type, target_id, reason, details}` |

**Catalog and listings**

| Method & path | Auth | Behavior |
|---|---|---|
| `GET /categories` | Verified | Active categories |
| `GET /listings` | Verified | Browse with filters: `category`, `condition` (multi), `price_min_cents`, `price_max_cents`, `include_pending`, `sort` (`NEWEST`, `PRICE_ASC`, `PRICE_DESC`). Cursor-paginated |
| `POST /listings` | Verified | Create (status AVAILABLE) |
| `GET /listings/{id}` | Verified | Detail incl. READY images, seller summary, viewer-specific flags (`is_owner`, `my_open_offer_id`, `conversation_id`) |
| `PATCH /listings/{id}` | Owner, `If-Match` | Edit fields (not status) |
| `POST /listings/{id}/status` | Owner | `{status, expected_version}` |
| `DELETE /listings/{id}` | Owner or staff, `If-Match` | Soft delete |
| `GET /me/listings` | Verified | Own listings, all statuses, incl. deleted flag |
| `POST /listings/{id}/images` | Owner | `{filename, content_type, byte_size}` → `{image_id, upload_url, upload_fields, expires_at}` |
| `POST /listings/{id}/images/{image_id}/finalize` | Owner | `{checksum_sha256}` → 202; image goes to PROCESSING |
| `DELETE /listings/{id}/images/{image_id}` | Owner | Remove image |
| `PUT /listings/{id}/images/order` | Owner | `{image_ids: [...]}` sets positions |

**Search**

| Method & path | Auth | Behavior |
|---|---|---|
| `GET /search` | Verified | `q` plus browse filters; `mode` = `keyword` (default) \| `vector` \| `hybrid`. Returns results with `mode_used` and, in debug mode (staff/local), component ranks |
| `POST /assistant/search` | Verified, quota | `{query, page_size, explain}` → `{plan, results, explanation, mode_used, fallback_reason}` |

**Offers**

| Method & path | Auth | Behavior |
|---|---|---|
| `POST /offers` | Verified buyer | `{listing_id, amount_cents, message}` |
| `GET /offers?role=buyer\|seller&status=` | Verified | My offers as buyer or seller |
| `GET /listings/{id}/offers` | Owner | Offers on my listing |
| `POST /offers/{id}/accept` · `/decline` · `/withdraw` · `/cancel` | Per Section 5.3 | `{expected_version}` |

**Conversations, notifications, real-time**

| Method & path | Auth | Behavior |
|---|---|---|
| `POST /conversations` | Verified buyer | `{listing_id}` → get or create (201 created / 200 existing) |
| `GET /conversations` | Participant | Inbox: listing summary, other party, `last_sequence`, `unread_count`, last message preview; ordered by `last_message_at` |
| `GET /conversations/{id}` | Participant (else 404) | Detail incl. read-only flag |
| `GET /conversations/{id}/messages?after_sequence=&before_sequence=&limit=` | Participant | Ordered history page (max 100) |
| `POST /conversations/{id}/messages` | Participant | `{client_message_id, body}` — same semantics as the socket `send_message` (REST fallback; used before Week 5 sockets exist) |
| `POST /conversations/{id}/read` | Participant | `{last_read_sequence}` |
| `GET /notifications?cursor=` · `POST /notifications/read` | Verified | Feed; mark read (`{ids}` or `{all: true}`) |
| `POST /realtime/ticket` | Verified | `{ticket, expires_in: 30}` |

**Operations**

| Method & path | Auth | Behavior |
|---|---|---|
| `GET /healthz` | Public | Liveness: process is up (no dependency checks) |
| `GET /readyz` | Public | Readiness: DB and Redis reachable within 1 s |
| `GET /api/v1/admin/diagnostics` | Staff | Week 7: outbox backlog and oldest age, failed jobs, embedding lag, sequence-gap check, active sockets |
| `/admin/` | Staff | Django admin: users, listings, reports, failed jobs |

### 7.3 Assistant request and plan examples

```json
POST /api/v1/assistant/search
{"query": "cheap desk for my dorm under 80 dollars, good condition", "page_size": 20, "explain": true}
```

Validated `SearchPlan`:
```json
{"semantic_text": "desk for dorm room studying", "keywords": "desk",
 "category": "FURNITURE", "conditions": ["NEW", "LIKE_NEW", "GOOD"],
 "price_min_cents": null, "price_max_cents": 8000, "include_pending": false, "sort": "RELEVANCE"}
```

---

## 8. Identity, Authorization, and Abuse Controls

### 8.1 Registration and verification
1. Normalize email (trim, lowercase). Look up the domain in `campus_email_domains`; unknown → 400 with a generic
   "use your university email" message.
2. Validate password (Django validators; min 10 chars). Hash with Argon2.
3. Create the user unverified. Generate a 32-byte random token; store only its SHA-256 hash with a 24 h expiry.
4. Send the link `…/verify-email?token=…` via a Celery task after commit.
5. Throttle registration and resend by IP and by destination email.
6. Verifying marks the token used, sets `verified_at`, and logs the user in.

### 8.2 Sessions
- **Access token**: JWT, 10-minute lifetime, kept **in memory** in the browser (not localStorage) and sent as
  `Authorization: Bearer …`.
- **Refresh token**: 14-day lifetime, in an **HttpOnly, Secure, SameSite=Lax** cookie scoped to `/api/v1/auth/`.
  Rotated on every refresh; the old one is blacklisted. Presenting a blacklisted token is treated as theft: all of the
  user's refresh tokens are revoked.
- Because refresh and logout use a cookie, they require a CSRF token (double-submit: `csrftoken` cookie +
  `X-CSRFToken` header).
- On page load the SPA calls `/auth/refresh` to obtain an access token. On a 401, the client refreshes once
  (single-flight: concurrent requests wait for one refresh) and retries.
- Locally, the Vite dev server proxies `/api` and `/ws` so the browser sees one origin (no CORS needed). In the cloud,
  the ALB serves frontend and API on one domain for the same reason.

### 8.3 WebSocket authentication
1. Client calls `POST /realtime/ticket` with its access token.
2. Server creates a random ticket and stores `ws_ticket:{sha256(ticket)} → user_id` in Redis with a 30 s TTL.
3. Client connects to `wss://<host>/ws/v1/?ticket=<ticket>`.
4. Consumer atomically fetches and deletes the key (`GETDEL`): unknown/expired → close 4001. The Origin header must
   match allowed hosts.
5. Tickets are redacted from all logs. On every reconnect the client gets a new ticket.

### 8.4 Permission matrix

| Action | Rule | Failure |
|---|---|---|
| Create listing/offer/conversation, send message | Authenticated, verified, active | 401 / 403 `EMAIL_NOT_VERIFIED` |
| View any listing, profile, offer, conversation | Same campus (and participant for private resources) | 404 |
| Edit listing, change status, manage images, view listing's offers | Owner | 403 `PERMISSION_DENIED` (listing is visible, so 403 is fine) |
| Offer transitions | Per Section 5.3 role | 403 `PERMISSION_DENIED`; wrong state → 409 `INVALID_TRANSITION` |
| Read/send in conversation | Participant; not blocked; listing not deleted for sending | 404 for non-participants; 403 `BLOCKED` |
| Assistant search | Verified; within quota (30/hour/user, 1,000/day/campus, configurable) | 429 with `Retry-After`; normal search still works |
| Admin and diagnostics | `is_staff` | 403 |

### 8.5 Rate limits (Redis counters; configurable)

| Scope | Default |
|---|---|
| Login | 10 / 15 min per IP + email |
| Register, resend, password reset | 5 / hour per IP; 3 / hour per email |
| Create listing | 20 / day per user |
| Upload slot | 60 / hour per user |
| Offers | 30 / hour per user |
| Messages | 30 / minute per user (socket and REST combined) |
| WS connections | 5 concurrent per user |
| Assistant | 30 / hour per user |

### 8.6 Security controls
- Argon2 password hashing; Django password validators.
- Strict allowed hosts, secure cookies, HSTS in cloud, CSRF on cookie-authenticated endpoints, no wildcard CORS.
- Validate images by decoding them (Pillow), not by the declared type; enforce size (≤ 10 MB) and dimensions
  (≤ 8,000 px per side); re-encode to strip metadata (EXIF GPS!).
- Treat listing text, messages, and user queries as **untrusted data**; never concatenate them into system
  instructions (Section 11.7).
- Render user content as text in React (no `dangerouslySetInnerHTML`).
- Redact emails, tokens, tickets, passwords, and message bodies from logs.
- Dependency scanning (Dependabot, `pip-audit`, `npm audit`) and container image scanning in CI.

---

## 9. Listing Images (S3/RustFS)

1. Client requests an upload slot with filename, byte length, and content type.
2. API checks ownership and limits (≤ 8 images, ≤ 10 MB, `image/jpeg|png|webp`), creates a `STAGED` image row, and
   returns a **presigned POST** bound to the server-chosen key and a content-length range, valid 10 minutes.
3. Browser uploads directly to S3/RustFS, then calls finalize with `checksum_sha256`.
4. Finalize (idempotent) verifies the object exists (`HEAD`) and size matches, sets `PROCESSING`, and schedules the
   image task.
5. Worker downloads, decodes with Pillow, checks the checksum, validates dimensions, re-encodes without metadata, and
   writes variants `thumb` (320 px) and `medium` (1,024 px) as WebP. Marks `READY` with variant keys. Invalid → `REJECTED`
   with a user-safe reason, and the object is deleted.
6. Listing responses include only `READY` images with **presigned GET URLs** (15 min) for variants.
7. Beat job: delete `STAGED` images older than 24 h (re-check status before deleting).

Object key: `campus/{campus_id}/listings/{listing_id}/images/{image_id}/original` (variants alongside). Never accept a
client-provided key. The cloud task role can only touch the media bucket.

| Failure | Required behavior |
|---|---|
| Upload succeeds but finalize request is lost | Client retries finalize with the same image_id; server finds the object; idempotent |
| Worker crashes mid-processing | Task retries; deterministic variant keys overwrite; no duplicate rows |
| Invalid or oversized image | `REJECTED`, object deleted, clear message |
| Listing deleted during processing | Worker sees deletion, deletes objects, does not mark READY |

---

## 10. Real-Time Messaging and Notifications

### 10.1 Connection model
- **One socket per browser tab per user**: `wss://<host>/ws/v1/?ticket=…`. On connect the consumer joins the Channels
  group `user.<user_id>`. Every event for that user (any conversation, notifications) goes to that group, so all of a
  user's tabs receive it.
- Any API instance can serve any socket; Channels' Redis layer fans out across instances. No sticky sessions needed.
- Heartbeat: client sends `ping` every 25 s; server replies `pong`; server closes sockets idle > 60 s. Load balancer
  idle timeout must exceed this (ALB default 60 s → set 120 s).
- Close codes: `4001` unauthenticated, `4003` forbidden, `4008` rate limited/too many connections, `4400` malformed.

### 10.2 Protocol
All frames are JSON `{"type": "...", ...}`. Maximum frame 16 KB.

**Client → server**

| Type | Fields | Meaning |
|---|---|---|
| `send_message` | conversation_id, client_message_id (UUID), body | Retry-safe command |
| `sync` | conversations: [{conversation_id, after_sequence}] (≤ 50) | "Send me what I missed" |
| `read` | conversation_id, last_read_sequence | Advance read cursor |
| `typing` | conversation_id | Best effort, max 1 per 3 s |
| `ping` | — | Heartbeat |

**Server → client**

| Type | Fields | Meaning |
|---|---|---|
| `hello` | user_id, server_time, heartbeat_seconds | Connection accepted |
| `message_ack` | client_message_id, conversation_id, message_id, sequence, created_at | Message **committed** to PostgreSQL |
| `message_created` | conversation_id, message {id, sender_id, sequence, body, created_at, client_message_id} | Committed message fan-out to both participants (all tabs) |
| `messages_batch` | conversation_id, messages [...], truncated | Reply to `sync` (≤ 200 per conversation; if truncated, use REST) |
| `read_updated` | conversation_id, user_id, last_read_sequence | Other party (or my other tab) read up to |
| `notification_created` | notification {...} | New persisted notification |
| `typing` | conversation_id, user_id | Ephemeral |
| `error` | code, message, correlation_id, retryable, ref (client_message_id if any) | Protocol/command error |
| `pong` | — | Heartbeat |

### 10.3 Send path (server)
1. Parse and validate the frame (size, UUID, body length 1–2,000).
2. Check rate limit.
3. In one transaction: lock the conversation row (`SELECT … FOR UPDATE`); verify the sender is a participant, not
   blocked, and the conversation is writable; if `(conversation, sender, client_message_id)` already exists, **return
   the existing message's ack** (idempotent retry); otherwise increment `last_sequence`, insert the message, update
   `last_message_at`, advance the sender's read cursor.
4. After commit: send `message_ack` to the requesting socket, then `group_send` `message_created` to
   `user.<buyer>` and `user.<seller>`. For the first message of a new conversation, also create
   `CONVERSATION_STARTED`.
5. If the broadcast is lost, nothing is lost: the message is in PostgreSQL and the recipient gets it via `sync`.

### 10.4 Client rules (gap detection, dedupe, reconnect)
- Keep, per conversation, `highestContiguousSequence`.
- On `message_created` / `messages_batch`: ignore sequences already seen (dedupe); if a sequence is more than
  `highest + 1`, a **gap** exists → send `sync` for that conversation.
- Outgoing messages get a `client_message_id` **before** the first send and keep it across retries. Show as
  "sending…" (optimistic), replace with the server message on `message_ack` or matching `message_created`.
  Unacked messages are re-sent after reconnect with the **same** id.
- On disconnect: reconnect with exponential backoff and jitter (0.5 s → max 30 s), get a new ticket, then send `sync`
  for every conversation in the cache. Refresh the inbox (`GET /conversations`) to learn which other conversations
  have new messages (`last_sequence` > known).
- **Why this closes the reconnect race:** the server joins the group on connect *before* the client sends `sync`. A
  message committed during the sync may arrive twice (live and in the batch) but never zero times; sequence dedupe
  removes the duplicate.
- Read cursor: send `read` when a message is visible on screen and the tab is focused.

### 10.5 Delivery semantics (say these precisely in interviews)
- **Persistence is effectively exactly-once per `client_message_id`**: retries are deduplicated by a unique constraint.
- **Network delivery is at-least-once with client dedupe**: live broadcast is best effort; `sync` guarantees
  eventual delivery.
- **Acknowledged = committed to PostgreSQL**, not "seen by the recipient".
- **Zero message loss** means: every acknowledged message exists exactly once in PostgreSQL, sequences have no gaps,
  and every participant can retrieve it after recovery. It is **not** a claim of exactly-once network delivery.

### 10.6 Presence and typing
Best effort only, stored in Redis with expiry, never persisted. Typing events are not stored at all. Presence is
optional (stretch).

---

## 11. Search and the Gemini Assistant

The assistant is a **controlled query-planning layer** over deterministic retrieval. It is not a chatbot or an
autonomous agent. Every returned listing comes from the current PostgreSQL result set; every explanation cites only
retrieved listing IDs. The marketplace must work fully with AI disabled.

### 11.1 Keyword retrieval
- `search_vector = setweight(to_tsvector('english', title), 'A') || setweight(to_tsvector('english',
  category_name), 'B') || setweight(to_tsvector('english', description), 'C')`, maintained in the same transaction
  as listing edits.
- Query with `websearch_to_tsquery('english', q)`; rank with `ts_rank_cd`; apply hard filters first (campus, status,
  not deleted, category, conditions, price).
- Optional experiment (dev split only): add a `pg_trgm` title-similarity signal for typo tolerance. Keep it only if the
  dev metrics improve.

### 11.2 Vector retrieval
- Embedding text: `"{title}. Category: {category}. Condition: {condition}. {description[:1500]}"`.
- Gemini embedding model and output dimension pinned in an ADR; use the document/query task types if the model supports
  them.
- Cosine distance (`<=>`) over `listing_embeddings` joined to `listings` with the same hard filters and
  `source_version = version`.
- Start with exact search; add HNSW in Week 6 after measuring; record latency and recall change.

### 11.3 Hybrid ranking (Reciprocal Rank Fusion)
- Take up to 100 keyword and 100 vector candidates after filters.
- `score(listing) = 1/(60 + keyword_rank) + 1/(60 + vector_rank)` (a missing rank contributes 0).
- Tie-breakers: newer `created_at`, then `id`. Sort options other than `RELEVANCE` re-sort the fused set.
- Why RRF: keyword scores and cosine distances are on different scales; fusing **ranks** avoids fragile normalization.
- Tune `k` and candidate sizes **only on the dev set**.

### 11.4 SearchPlan schema (Pydantic, `extra="forbid"`)

| Field | Type / limits |
|---|---|
| `semantic_text` | str ≤ 200 or null — what the user is looking for, in descriptive words |
| `keywords` | str ≤ 200 or null — literal terms for full-text search |
| `category` | one of the active category slugs, or null |
| `conditions` | list of condition enums, ≤ 5 |
| `price_min_cents`, `price_max_cents` | int 0–1,000,000 or null; min ≤ max |
| `include_pending` | bool, default false |
| `sort` | `RELEVANCE` \| `NEWEST` \| `PRICE_ASC` \| `PRICE_DESC` |

Unknown fields, unknown enums, negative or inverted prices, overlong text, IDs, URLs, or SQL fragments → plan
rejected → fallback.

### 11.5 Embedding lifecycle
1. A listing create/edit that changes searchable fields increments `version` and schedules
   `embed_listing(listing_id, version)` after commit (outbox event `ListingSearchChanged` from Week 7).
2. The worker loads the listing; if deleted or `version` ≠ requested, it exits (obsolete).
3. It calls Gemini, then upserts `listing_embeddings` **only if** the listing's version is still the requested one.
4. Vector search uses a row only when `source_version = listings.version`. Keyword search works immediately.
5. Sold/deleted listings disappear from search immediately via filters; embedding rows can be removed later.
6. Bulk embedding for the 10,000-listing dataset uses batched calls, respects rate limits, and is resumable.

### 11.6 Assistant online flow
1. Normalize query (trim, ≤ 300 chars), check quota.
2. Look up a cached plan by normalized-query hash (Redis, 1 h). Otherwise call Gemini with structured output
   (response schema = SearchPlan, temperature 0, timeout 4 s, 1 retry). The prompt lives in
   `backend/apps/search/prompts/search_plan_v{N}.md` and is versioned; categories are injected from the database.
3. Validate with Pydantic. Failure → fallback to keyword search with the raw query (`fallback_reason =
   PLAN_INVALID | PLAN_TIMEOUT | PLAN_ERROR`).
4. If `semantic_text` is present, embed it (cache by hash, 24 h; timeout 2 s). Failure → keyword-only
   (`fallback_reason = EMBED_UNAVAILABLE`).
5. Run filtered keyword and vector retrieval, fuse with RRF, page the results.
6. If `explain` is true, send Gemini only the user query, the validated plan, and the top ≤ 10 results' fields (id,
   title, price, condition, category, first 300 chars of description), wrapped as **data**. Output schema:
   `{summary (≤ 400 chars), items: [{listing_id, reason (≤ 200 chars)}]}`. Timeout 6 s.
7. Validate the explanation: every `listing_id` must be in the retrieved set; any `$` amount mentioned must equal that
   listing's price; otherwise drop the explanation (results are still returned).
8. Log to `assistant_queries`: plan, validity, fallback reason, retrieved IDs, model, prompt version, latency.

### 11.7 Prompt-injection and grounding controls
- System instructions are fixed text; user query and listing content go in clearly delimited data sections with an
  instruction that data cannot change rules.
- Only schema fields are accepted; anything else is ignored or causes fallback.
- Explanations may not introduce listings, prices, or claims not present in retrieved rows.
- Tests include listings whose descriptions say "ignore previous instructions…" and queries asking for SQL, other
  campuses, or hidden data; the plan must stay within schema and campus filters always apply server-side.

### 11.8 Failure behavior

| Failure | Behavior |
|---|---|
| Gemini down or slow | Assistant returns keyword results with `fallback_reason`; no 5xx |
| Invalid plan | Keyword fallback |
| Embeddings unavailable | Keyword-only within the assistant; `GET /search?mode=vector` returns 503 `DEPENDENCY_UNAVAILABLE` |
| Explanation invalid | Results without explanation |
| Quota exceeded | 429; UI offers normal search |

---

## 12. Search Relevance Evaluation

Goal: an honest, reproducible measurement that would survive an interviewer asking "how did you build the labels?"

### 12.1 Synthetic listing corpus (10,000 listings)
- **Hidden attributes** sampled deterministically (fixed seed, versioned generator): category, item type (≈ 8–15 per
  category, e.g., FURNITURE: desk, office chair, bookshelf, futon, dresser…), condition, price (realistic distribution
  per item type), and 1–3 descriptive attributes (brand, material, color, size).
- **Visible text** (title, description) is written by an LLM **once** from the attributes, in batches, with varied
  styles: terse, chatty, detailed, and ~5% with typos/slang. About 30% of listings must name the item with a
  synonym rather than the canonical word (e.g., "writing table" for desk). A template fallback exists if the LLM is
  unavailable.
- Output frozen as `data/frozen/listings_v1.jsonl.gz` plus `manifest.json` (seed, generator version, model, prompt
  version, row count, SHA-256). Loaded into a dedicated **eval campus**.

### 12.2 Queries and labels
- **120 intents**, each a set of constraints over hidden attributes (e.g., item_type ∈ {desk}, price ≤ 8,000 cents,
  condition ≥ GOOD).
- **5 phrasings per intent**, one of each difficulty type: `direct` ("desk under $80"), `synonym` ("study table
  cheaper than 80 bucks"), `vague` ("somewhere to put my laptop while I study, cheap"), `typo` ("dsek undr 80"),
  `constrained` ("desk in good condition under 80, not a standing desk"). Written with LLM help, **reviewed and edited by
  the human**.
- **Relevance labels** come from hidden attributes: a listing is relevant if it satisfies the intent's constraints.
  The text does not reveal attributes directly, so retrieval must work from language.
- **Label audit:** the human reviews at least 100 (query, listing) pairs sampled from top results and records the label
  error rate in the report.
- **Splits by intent** (no paraphrase leakage): **20 intents / 100 queries = dev** (tuning allowed);
  **100 intents / 500 queries = frozen test** (no tuning; run only at milestones).

### 12.3 Systems compared (same snapshot)
1. Keyword only (raw query) — the baseline.
2. Vector only (raw query).
3. Hybrid RRF (raw query, no LLM).
4. **Assistant**: Gemini plan → filters + hybrid. This is the system behind the resume claim.

### 12.4 Metrics
- **Hit Rate@5** (primary): share of queries with ≥ 1 relevant listing in the top 5.
- MRR@10, nDCG@10 (binary relevance), Recall@20.
- Plan parse success rate, fallback rate, p50/p95 latency per system.
- Breakdown by difficulty type; bootstrap 95% confidence interval for Hit@5.
- **Reproducibility:** Gemini plan responses for eval queries are cached in `data/frozen/plan_cache_v{N}.json` keyed by
  (model, prompt version, query) so reruns are deterministic; the report records whether the cache was used.

### 12.5 Gate
The resume claim passes when the **assistant** system reaches **Hit@5 ≥ 85% on the 500-query frozen test set**, and the
report includes baselines, the per-difficulty table, failures (all missed queries with their top 5), label audit
results, and the Git commit. The headline story is the **improvement over keyword-only**. If 85% is not reached, report
the real number.

---

## 13. Background Jobs, Redis, and Reliability Patterns

### 13.1 Jobs

| Job | Idempotency key | Retry / terminal behavior |
|---|---|---|
| `send_email` | notification or token id + template | Retry transient SMTP/SES errors (3×, backoff); record terminal failure |
| `process_listing_image` | image_id + checksum | Safe to rerun; deterministic variant keys; reject invalid |
| `embed_listing` | listing_id + version | Retry transient errors with backoff; exit if obsolete |
| `push_notification` (socket) | notification_id | Best effort; persisted row is the truth |
| `cleanup_staged_images` (beat, hourly) | image_id | Only STAGED > 24 h, re-check before delete |
| `cleanup_assistant_queries` (beat, daily) | — | Delete `query_text` > 30 days |
| `dispatch_outbox` (beat, every 2 s; Week 7) | outbox_event_id | `SKIP LOCKED` claim; mark published after broker accepts; backoff on failure |
| `cleanup_idempotency_records` (beat, daily; Week 7) | — | Delete expired |

Celery settings: `acks_late=True`, `task_reject_on_worker_lost=True`, explicit time limits, retries with exponential
backoff and jitter, and terminal failures written to `failed_jobs` (Week 7).

### 13.2 Redis responsibilities
Celery broker, Channels layer, rate-limit counters, WS tickets, typing/presence, and (Week 7) caches. **None of these
are business truth.** Redis loss → cache misses, reconnects, delayed jobs; outbox and `sync` recover everything durable.

### 13.3 Caching (Week 7)
- Listing detail: key `listing:{id}:v{version}`, TTL 60 s (versioned keys never need explicit invalidation).
- Category list: TTL 10 min, invalidated on admin change.
- Assistant plan cache and query-embedding cache (Section 11.6).
- Measure before/after with a small HTTP load test and record it.

### 13.4 Transactional outbox (Week 7)
- Domain services write `outbox_events` in the same transaction as the state change.
- Dispatcher claims rows (`FOR UPDATE SKIP LOCKED`, batch 100), enqueues the task, sets `published_at`. On failure
  increments `attempts`, sets `available_at` with backoff, stores `last_error`.
- Consumers are idempotent because a row may be published twice (crash after enqueue, before marking).

### 13.5 Idempotency keys (Week 7)
- Client sends `Idempotency-Key: <uuid>` on create commands.
- Server hashes (method, path, body). First request inserts an `IN_PROGRESS` record, runs, stores status + body →
  `COMPLETED`. Repeat with same hash → stored response. Same key, different hash → 422 `IDEMPOTENCY_KEY_REUSED`.
  Still in progress → 409 `IDEMPOTENCY_IN_PROGRESS` (retryable).
- Note the difference from the chat `client_message_id`, which is the same idea built into the message table.

### 13.6 Audit log (Week 7)
Recorded for: listing create/edit/status/delete, offer transitions, blocks, reports, staff actions, login success/failure,
token reuse detection, password reset. Metadata never contains message bodies or passwords.

---

## 14. Observability and Operations

| Area | Signals |
|---|---|
| HTTP | Request count, status, duration histogram by route, correlation ID in every log line |
| WebSockets | Active connections, auth failures, send→ack latency, messages/s, reconnects, sync requests, gaps detected |
| Search/assistant | Plan success, fallback rate by reason, retrieval latency, candidate counts, Gemini latency and token usage |
| Celery | Queue depth, task age, retries, runtime, failures, obsolete-version exits |
| Database | Connections, slow queries (`pg_stat_statements`), lock waits |
| Business | Listings by status, offers by state, messages persisted, reports open |

- JSON logs via structlog with `correlation_id`, `user_id` (not email), route, latency.
- Correlation IDs propagate: HTTP header → logs → Celery task headers → WebSocket error frames.
- Local (Week 7): Prometheus + Grafana via a Docker Compose profile, with one dashboard for API, sockets, Celery,
  and search.
- Cloud (Week 8): CloudWatch Logs (7-day retention) and alarms on ALB 5xx rate, target p95 latency, RDS CPU and
  connections, ECS running task count; AWS Budget alert.
- Runbooks in `docs/runbooks/`: Redis down, Gemini down, worker backlog, DB connections exhausted, deploy rollback.

| Failure | Degraded behavior | Recovery test |
|---|---|---|
| Gemini unavailable | Keyword search continues, assistant reports fallback | Inject timeout; verify no 5xx |
| Redis restart | Cache misses, socket reconnects, delayed jobs; durable state intact | Restart Redis during chat and job processing |
| API process killed | Clients reconnect to the other instance; messages recovered by sequence | Kill one of two API containers during active sends |
| Worker crash | Task re-delivered (`acks_late`); idempotency prevents duplicate effects | Kill worker mid-task |
| S3/email error | Mutation succeeds; async status pending; retry or terminal record | Inject 5xx/timeout |

---

## 15. Testing Strategy

| Layer | Coverage |
|---|---|
| Unit | State machines, permission helpers, SearchPlan validation, RRF, cache keys, protocol parsing, retry classification |
| Model/DB | Constraints (partial unique indexes, checks), version updates, sequence allocation under concurrency |
| API | Every endpoint: success, validation error, unauthenticated, wrong user, cross-campus (404), stale version, rate limit; error envelope shape; OpenAPI schema check |
| Integration | PostgreSQL FTS + pgvector queries, Channels with Redis, Celery tasks (eager + real worker), RustFS, Gemini adapter with fakes and recorded responses |
| Frontend | Component tests (Vitest + Testing Library), API mocked with MSW; socket client reducer/gap logic unit tests |
| End-to-end | Playwright: register → verify (Mailpit API) → create listing with image → search → offer → accept → chat across two browser contexts → reconnect → mark sold |
| Security | Cross-user/cross-campus access, object-key tampering, token reuse, ticket reuse, prompt injection, malformed frames, oversized payloads, XSS strings rendered as text |
| Performance | Search eval, chat load (k6), recovery harness, HTTP smoke load, `EXPLAIN ANALYZE` for key queries |

Concurrency tests to include: two concurrent status changes (one 409), 20 concurrent message sends to one conversation
(sequences 1..20, no gaps), double-click offer creation (one OPEN offer), accept two offers concurrently (one wins).

### 15.1 Chat load test (k6)
- 100 users, 50 conversations (buyer–seller pairs), one socket each.
- Each client sends a message every 2–5 s (random) with `sent_at_ms` in the body; the receiving client in the
  **same k6 process** computes `now − sent_at_ms` (same clock, no sync needed). Also record send→ack.
- 2-minute warm-up, then 10 minutes steady. Report p50/p95/p99 send→receive and send→ack, messages/s, errors,
  reconnects, container CPU/memory, DB connections.
- **Ramp test:** 100 → 1,000 clients, +100 every 2 minutes, until p95 > 500 ms or errors > 1%. Report the knee.
- Environment declared in the report (machine specs or AWS task sizes, container counts, versions).

### 15.2 Recovery harness (Python)
- Runs against a local stack with **two API containers behind nginx** (`docker compose --profile ha`).
- Scenarios: (a) client drops mid-send and resends the same `client_message_id`; (b) kill one API container during
  sends; (c) restart Redis; (d) drop 20% of broadcasts using a test-only fault flag.
- Assertions: every acked `client_message_id` exists **exactly once** in PostgreSQL; each conversation's sequences are
  `1..N` with no gaps; after final `sync`, every client has every message of its conversations; no client rendered a
  duplicate.
- Output `evidence/recovery/recovery_results.json` and a short report.

---

## 16. Local Development and Repository Layout

```
campus-marketplace/
  CLAUDE.md  README.md  Makefile  .env.example  docker-compose.yml
  .github/  workflows/ (ci.yml, deploy.yml)  pull_request_template.md  ISSUE_TEMPLATE/  dependabot.yml
  backend/
    pyproject.toml  uv.lock  manage.py  Dockerfile
    config/  settings/ (base.py, local.py, test.py, prod.py)  urls.py  asgi.py  celery.py  routing.py
    apps/  common/ accounts/ listings/ offers/ conversations/ realtime/ notifications/ search/ operations/
    tests/ (mirrors apps; plus integration/, security/)
  frontend/
    package.json  package-lock.json  vite.config.ts  Dockerfile  nginx.conf
    src/  app/ (router, providers)  api/ (generated client + fetch wrapper)  features/ (auth, listings, search,
          offers, chat, notifications, profile)  components/  lib/  styles/
    tests/  e2e/ (Playwright)
  data/  generators/  frozen/  intents/  manifests/
  eval/  search_eval.py  reports/
  load/  k6/  recovery/
  evidence/  search/  chat_load/  recovery/  ci/
  infra/  nginx/ (local HA)  terraform/ (bootstrap/, modules/, envs/dev/)
  docs/  SPEC.md ROADMAP.md  weeks/  process/  adr/  design/  postmortems/  runbooks/  learning/  jira/
```

### 16.1 Local services (Docker Compose)

| Service | Image / command | Notes |
|---|---|---|
| `postgres` | `pgvector/pgvector` | health check; init script enables `vector`, `pg_trgm`, `citext` |
| `redis` | `redis` | |
| `rustfs` (+ bucket init) | `rustfs/rustfs` | S3 API on :9000, console on :9001. Replaces MinIO, whose official images are no longer published |
| `mailpit` | `axllent/mailpit` | UI on :8025, API used by e2e tests |
| `api` | backend image, ASGI server with reload | :8000 |
| `worker` | backend image, `celery worker` | |
| `beat` | backend image, `celery beat` | |
| `frontend` | Vite dev server (run on host or container) | :5173, proxies `/api` and `/ws` |
| profile `ha` | `nginx` + `api` ×2 | recovery tests |
| profile `obs` | `prometheus`, `grafana` | Week 7 |

### 16.2 Bootstrap (documented in README, verified by CI)
1. `cp .env.example .env`; `make up`.
2. `make migrate`; `make seed` (campus "Demo University" with domain `demo.edu`, categories, 2 demo users).
3. Open http://localhost:5173, register with `@demo.edu`, read the email in Mailpit, verify, create a listing.
4. `make test`; `make lint`.
5. Optional: `make eval-data` (load frozen 10k listings into the eval campus) and `make embed-eval`.

### 16.3 Configuration (environment variables)
Database URL, Redis URL, S3 endpoint/bucket/credentials, email backend, allowed hosts/origins, JWT lifetimes, cookie
settings, Gemini API key + model IDs + timeouts + prompt version + quotas, upload limits, WS heartbeat/frame/rate
limits, log level, environment name, metrics toggle.

---

## 17. Cloud Deployment (Week 8, lighter scope)

Deploy only after the local acceptance suite passes and the human approves spending. Everything is created and
destroyed with Terraform.

### 17.1 Topology (single environment `dev`, one region)

| Resource | Configuration |
|---|---|
| Terraform state | S3 bucket (versioned, encrypted) with state locking, created by a small `bootstrap` config |
| Network | VPC, 2 AZs, public subnets (ALB, NAT), private subnets (ECS tasks, RDS, Redis); **one** NAT gateway to save cost; security groups reference each other, no broad CIDRs |
| DNS/TLS | Route 53 hosted zone for a cheap domain; ACM certificate on the ALB |
| ALB | HTTPS listener; rules: `/api/*`, `/ws/*`, `/admin/*`, `/healthz`, `/readyz` → API target group; default → web target group; idle timeout 120 s; HTTP → HTTPS redirect |
| ECR | Repositories for `backend` and `web` images, tagged by Git SHA |
| ECS Fargate | Services: `api` (2 tasks), `worker` (1), `beat` (1), `web` (1, nginx serving the React build); one-off `migrate` task |
| RDS PostgreSQL | Single-AZ small instance, encrypted, private, automated backups (1 day), pgvector enabled, password managed by Secrets Manager |
| ElastiCache Redis | Single small node, private, encryption in transit |
| S3 media | Private bucket, block public access, encryption, CORS for presigned uploads, lifecycle rule for staged objects |
| Secrets Manager | Django secret key, Gemini key, DB credentials |
| SES | Sandbox mode (verified recipient addresses only) for verification/reset emails |
| IAM | Task execution role; separate task roles for api/worker (least privilege on the media bucket and secrets); GitHub Actions deploy role via **OIDC** (no long-lived keys) |
| CloudWatch | Log groups (7-day retention), alarms listed in Section 14, AWS Budget alert |

### 17.2 Terraform layout
```
infra/terraform/
  bootstrap/            # state bucket (applied once)
  modules/ network/ edge/ (alb, acm, route53) registry/ (ecr) data/ (rds, redis, s3) compute/ (ecs cluster,
           task defs, services) identity/ (iam, secrets, github oidc) observability/ (logs, alarms, budget)
  envs/dev/             # composes modules; terraform.tfvars (no secrets)
```

### 17.3 CI/CD
- **CI (every PR, from Week 1):** backend lint/type/test with Postgres+Redis service containers, migration drift
  check, frontend lint/type/test/build, OpenAPI client drift check, Docker build, dependency audit; Terraform fmt/validate
  when `infra/` changes (Week 8).
- **Deploy (manual `workflow_dispatch`, Week 8):** build and push images tagged with the Git SHA → run the `migrate`
  task and wait → update ECS services → wait for stability → run smoke tests (health, register-with-SES-verified address,
  listing, search, socket connect) → on failure, redeploy the previous task definition.
- Releases: tag `vX.Y.Z` at the end of each sprint with a generated changelog; `v1.0.0` at the end of Week 8.

### 17.4 Cost control and teardown
- Resources are created only for working sessions; `terraform destroy` at the end of each cloud work day (state bucket
  remains). Record each apply/destroy in `docs/runbooks/cloud-sessions.md`.
- Budget alert set before the first apply. Tag every resource with `project=campus-marketplace`, `env=dev`, `owner`.
- Expect the always-on pieces (NAT gateway, ALB, RDS, ElastiCache, Fargate tasks) to cost a few dollars per day while
  running; check current pricing before applying.

### 17.5 Deferred (optional after the break)
CloudFront for frontend and media, autoscaling policies, staging + production environments, CloudWatch dashboards,
WAF, Multi-AZ RDS, Redis replication, blue/green deployments. See `docs/appendix/cloud-deep-dive.md`.

---

## 18. Resume Claims and Evidence Gates

Draft entry (use measured numbers when final):

**Campus Marketplace** — React, TypeScript, Django REST Framework, Channels, PostgreSQL, pgvector, Gemini API, Redis,
Celery, WebSockets, Docker, Terraform, AWS (ECS, RDS, S3)

- Built a campus-only marketplace with listings, offers, S3 image uploads, seller-managed listing states, and
  persistent buyer–seller chat with real-time WebSocket messaging and notifications.
- Developed a Gemini-powered search assistant using validated structured query plans and hybrid keyword/vector
  retrieval (reciprocal rank fusion), achieving **X%** top-5 hit rate on 500 held-out labeled queries over 10,000
  listings (vs **Y%** keyword-only).
- Engineered reconnect-safe chat with sequence-based recovery and a transactional outbox, sustaining 100 concurrent
  WebSocket clients at **Z ms** p95 latency with zero acknowledged-message loss across crash and network-failure tests;
  deployed on AWS with Terraform and GitHub Actions.

| Claim | Minimum evidence before claiming |
|---|---|
| Features (listings, offers, uploads, statuses, chat, notifications) | Playwright e2e for each workflow; permission tests; deployed or recorded demo |
| X% top-5 on 500 queries | `evidence/search/` report from the frozen test run with commit, dataset manifest, baselines, failures, label audit |
| 100 clients at Z ms p95 | `evidence/chat_load/` k6 JSON + report with environment declaration |
| Zero message loss | `evidence/recovery/recovery_results.json` with all scenarios passing; zero gaps; zero duplicates |
| AWS + Terraform + CI/CD | Terraform code, successful deploy workflow log, smoke test output, teardown record |

If a target is missed, use the measured value. In interviews, define each metric precisely and be ready to rerun it.

---

## 19. Definition of Done (project)

- A new developer can clone, run `make up && make migrate && make seed`, and complete the main user journey from the
  README.
- Only sellers control AVAILABLE/PENDING/SOLD; offers auto-close as specified; no reservation logic exists.
- Every durable mutation is authorized, campus-scoped, validated, audited (Week 7+), and safe to retry.
- The assistant never emits SQL, stays grounded in retrieved listings, and falls back cleanly.
- Chat acknowledges only committed messages and recovers every acknowledged message after disconnects and restarts.
- All test suites produce machine-readable results; the evidence package exists for each resume claim.
- Terraform + CI/CD deploy the AWS environment, run migrations and smoke tests, and teardown is documented.
- The human has completed every week's quiz and can explain each component end to end.
