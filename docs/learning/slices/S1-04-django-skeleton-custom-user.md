# S1-04 — Django skeleton, split settings, custom User (Jira CM-12)

> Study note for revision (backfilled under CM-92 from the 2026-12-07 journal entry and the code on `main`).
> Line numbers refer to `main` as of CM-13 (S1-05 later added DRF/logging settings to `base.py`, so some line numbers
> there are higher than in the original PR).

## 1. What we built and why

The Django project every later feature lives in, with three decisions that are expensive to change later made up
front: configuration from environment variables, a **custom User model**, and running under **ASGI**.

| Need | What we built | SPEC / rule |
|---|---|---|
| A Python project with pinned dependencies | `backend/` managed by **uv** (`pyproject.toml` + `uv.lock`) | rule 10 |
| Same code, different config per environment | Split settings `config/settings/{env,base,local,test,prod}.py`, values from env vars, fail fast if missing | 12-factor, rule 8 |
| UUID IDs and UTC timestamps on every table | Abstract `common.models.UUIDTimestampedModel` | rule 7 |
| Users log in by email; emails unique ignoring case | `accounts.User` + `UserManager` + admin | SPEC §6.1 |
| Strong password storage | Argon2 as the primary hasher | — |
| Run in a container like everything else | `backend/Dockerfile` + `api` service in Compose (uvicorn, health check) | — |
| Record of versions | ADR 0001 (Django **5.2 LTS**, not 6.x) | rule 10 |

**Decision:** the User ships **without** a `campus` field. `Campus` doesn't exist yet (S2-01), and adding it now
would be building ahead. A later ticket adds the foreign key.

## 2. Concepts

### Project vs app
- **Project** (`config/`): settings, the root URL list and the ASGI entry point. There's one per site.
- **App** (`accounts/`, `common/`): a self-contained feature with models, admin and so on. Apps are listed in
  `INSTALLED_APPS`.
- **Analogy:** the project is the building (wiring, address); apps are the rooms, each with one purpose.

### Split settings and 12-factor config
- **12-factor config:** configuration that differs between environments (passwords, hosts, debug) comes from
  **environment variables**, never from code.
- `base.py` has the shared settings. `local.py`, `test.py` and `prod.py` start with `from .base import *` and
  override only what differs. `DJANGO_SETTINGS_MODULE` picks one (`manage.py` defaults to `local`).
- **Fail fast:** `env.require("SECRET_KEY")` raises `ImproperlyConfigured` **at startup** with the variable's name.
  The alternative is a confusing crash on the first request, or worse, running with a missing secret.

### Custom User model and `AUTH_USER_MODEL`
- Django ships a built-in `User` with `username`. We need email login and UUID primary keys, so we define our own and
  point Django at it: `AUTH_USER_MODEL = "accounts.User"`.
- **Why before the first migration:** every table that references users (sessions, admin log, later listings, offers,
  messages) stores a foreign key to the user table. Swapping the user model after those tables exist means rewriting
  foreign keys across the database. Django's docs say to do it at the start or not at all.

### Manager
- A **manager** is the object at `User.objects` that creates and queries rows. `UserManager` adds
  `create_user` / `create_superuser` (hash the password, normalise the email) and `get_by_natural_key` (how login
  finds a user).

### Abstract model
- `class Meta: abstract = True` means "no table for me; children inherit my fields". `UUIDTimestampedModel` gives
  each child `id` (UUID), `created_at` and `updated_at`.

### ASGI vs WSGI
- **WSGI:** the classic synchronous interface: one request per worker thread at a time.
- **ASGI:** the async interface. One worker can juggle many connections, which we need for WebSockets (Week 5).
  **uvicorn** is our ASGI server; `config/asgi.py` exposes `application`.

### Defense in depth for email uniqueness
- **Defense in depth:** more than one layer protects the same rule, so if one is bypassed, another still holds.
- Python lowercases the email in `create_user`, **and** the database has a `UniqueConstraint(Lower("email"))`. Even
  code that bypasses the manager (a raw `User(...).save()`) can't store `Ana@Uni.edu` next to `ana@uni.edu`
  (rule 5: database constraints back up application rules).

### Two addresses for Postgres
- From your Mac (tests, `.env`): `localhost:<POSTGRES_PORT>`.
- From inside Compose (the `api` container): `postgres:5432`, the service name and the container's internal port.
  `docker-compose.yml` builds `api`'s own `DATABASE_URL` this way (lines 103–104).

## 3. File by file

### `backend/config/settings/env.py`
- **Problem:** read env vars safely and turn `DATABASE_URL` into Django's `DATABASES` dict.
- **Caller:** `base.py` and `prod.py`.
- **Key lines:**
  - 10–15 `require()`: missing or empty raises `ImproperlyConfigured("Required environment variable X is not set")`.
  - 18–29 `database_from_url()`: parses `postgresql://user:pass@host:port/name`. It rejects other schemes (line 20)
    and URL-decodes the user and password (`unquote`), so special characters work.

### `backend/config/settings/base.py` (+ `local.py`, `test.py`, `prod.py`)
- **Key lines:**
  - 11 `SECRET_KEY = require("SECRET_KEY")`, and 12 `DEBUG = False`, so it's safe by default.
  - 57 `DATABASES` from `DATABASE_URL`.
  - 60 `AUTH_USER_MODEL`.
  - 62–66 Argon2 first, PBKDF2 as fallback (the comment explains that old hashes still verify).
  - 75–76 `TIME_ZONE = "UTC"`, `USE_TZ = True` (rule 7).
- `local.py`: `DEBUG = True`, localhost hosts.
- `test.py`: sets a dummy `SECRET_KEY` and uses the fast MD5 hasher. Argon2 is deliberately slow, and tests create
  many users.
- `prod.py`: `ALLOWED_HOSTS` from env, HTTPS-only cookies, HSTS, `SECURE_PROXY_SSL_HEADER` (TLS ends at the load
  balancer).

### `backend/common/models.py`
- Lines 6–14: abstract base with `id = UUIDField(primary_key=True, default=uuid.uuid4)`, `created_at` (`auto_now_add`)
  and `updated_at` (`auto_now`). UUIDs instead of 1, 2, 3 make IDs unguessable in URLs (rule 7: external IDs are
  UUIDs).

### `backend/accounts/models.py`
- **Problem:** the user table that matches SPEC §6.1.
- **Key lines:**
  - 10 inherits `UUIDTimestampedModel` (UUID, timestamps), `AbstractBaseUser` (password hashing, `last_login`) and
    `PermissionsMixin` (`is_superuser`, groups).
  - 13 `email` has `unique=True`, which Django's system check requires for `USERNAME_FIELD`. The comment on lines
    11–12 explains it's case-sensitive.
  - 15 `verified_at` is used by email verification in S2-03.
  - 22–23 `USERNAME_FIELD = "email"`, `REQUIRED_FIELDS = ["display_name"]`.
  - 26 `db_table = "users"`. 28 `UniqueConstraint(Lower("email"), name="users_email_lower_uniq")`, the real
    case-insensitive rule.

### `backend/accounts/managers.py`
- 10–22 `create_user`:
  - Keyword-only arguments.
  - Lowercases the whole email (line 18; Django's `normalize_email` only lowercases the domain).
  - `set_password` hashes it (line 20; `None` means an unusable password).
- 24–31 `create_superuser`: forces `is_staff` and `is_superuser`.
- 33–35 `get_by_natural_key`: login looks the user up with `email__iexact`, so `Ana@Uni.edu` logs in as
  `ana@uni.edu`.

### `backend/accounts/admin.py`
- 9 and 15: custom creation and edit forms, because Django's stock admin forms assume a `username` field.
- 21–26: register `User` with email ordering and useful list columns.

### `backend/Dockerfile`
- 4: copy the `uv` binary from its official image (no pip tooling needed).
- 7–10: the venv lives in **`/opt/venv`**, outside `/app`. In development `./backend` is bind-mounted over `/app`, and
  that mount would otherwise hide a venv inside it. `PYTHONUNBUFFERED=1` makes logs appear immediately.
- 15–16: copy `pyproject.toml` and `uv.lock` first and `uv sync --frozen --no-dev`. This **layer is cached** until
  dependencies change, so code edits rebuild fast. That's also why adding dependencies (S1-05) needed
  `docker compose build api`.
- 20–21: run as an unprivileged `app` user, not root.
- **Decision:** migrations are explicit (`make migrate`), never run automatically at container start, so two
  starting containers can't race to migrate.

### Tests (`backend/tests/accounts/test_user.py`, `backend/tests/test_settings.py`)
- The names read as the spec: `test_duplicate_email_differing_only_by_case_is_rejected_by_the_database`,
  `test_login_is_case_insensitive`, `test_missing_database_url_fails_fast_with_a_clear_message`,
  `test_argon2_is_the_primary_password_hasher_outside_tests`.

## 4. One request traced end to end

`POST /admin/login/` with email and password (what the browser sends when you sign in to the admin):

```
browser / curl
 │  POST /admin/login/   (form: username=<email>, password=..., csrfmiddlewaretoken=...)
 ▼
uvicorn ──▶ config.asgi.application
 ▼
middleware: SessionMiddleware (load/create session) → CsrfViewMiddleware (token must match the cookie) → ...
 ▼
config/urls.py: "admin/" → admin.site.urls → admin login view
 ▼
django.contrib.auth.authenticate(username=<email>, password=...)
 │  ModelBackend → UserManager.get_by_natural_key(<email>)  → SELECT ... WHERE email ILIKE <email>
 │              → user.check_password(password)             → Argon2 verify against the stored hash
 ▼
login(request, user): store the user ID in the session, rotate the session key
 ▼
302 redirect to /admin/  +  Set-Cookie: sessionid=...
```

Wrong password: `check_password` returns False → the form shows an error, and no session is created.

## 5. Break-it results (from the session)

| Exercise | Prediction | What happened | Why |
|---|---|---|---|
| Remove `DATABASE_URL` and start Django | It starts ❌ | Fails at import with "Required environment variable DATABASE_URL is not set" | `require()` fails fast at settings load |
| `User(email=..., password="plain").save()` bypassing the manager | Stored as plaintext ✅; login succeeds ❌ | Plaintext stored; login fails | `check_password` expects a hash; the raw string isn't a valid hash format |
| Create `ana@uni.edu`, then `Ana@Uni.edu` | `unique=True` fires and the insert succeeds ❌ | `users_email_lower_uniq` fired (IntegrityError) | `unique=True` is case-sensitive; the `Lower()` constraint catches it |

## 6. Explain-back — model answers (skipped in session)

**Q1 (quiz #2). Why does Django need a custom user model *before* the first migration?**
The first migration creates the user table, and every other table that references users (sessions, admin log, later
listings and offers) stores a foreign key to it. Switching `AUTH_USER_MODEL` later means rewriting those foreign keys
and migrating existing data: error-prone, and Django doesn't support it automatically. Defining it first costs
nothing and keeps us free to add fields like `campus` later.

**Q2. Trace `POST /admin/login/`.**
uvicorn → ASGI app → session and CSRF middleware → URL router → admin login view → `authenticate()` →
`UserManager.get_by_natural_key` (case-insensitive lookup) → `check_password` (Argon2) → `login()` stores the user ID
in the session → 302 redirect with a session cookie. See the diagram in §4.

**Q3. Why two uniqueness rules on email?**
`unique=True` exists because Django's system check requires `USERNAME_FIELD` to be unique, but it's case-sensitive.
The functional `UniqueConstraint(Lower("email"))` enforces the real rule ("emails are unique ignoring case") in the
**database**. It holds even if some code bypasses the manager's lowercasing. Defense in depth, and rule 5.

**Q4. Why read settings from environment variables and fail fast?**
The same code runs locally, in CI and on AWS with different values, and secrets never enter Git (rule 8). Failing at
startup with the variable's name turns a confusing runtime bug into an obvious one-line fix.

## 7. Interview questions to practise
- "Why a custom user model?" → email login, UUID keys, room to add fields; it must be set before the first migration.
- "How do you store passwords?" → never plaintext; a slow, salted hash (Argon2) via `set_password` /
  `check_password`.
- "How do you manage configuration across environments?" → 12-factor env vars, split settings, fail fast, secrets
  in a secrets manager in the cloud.
- "Why enforce uniqueness in the database as well as in code?" → code paths can be bypassed (scripts, bugs, races);
  a constraint can't.
- "ASGI vs WSGI?" → async interface, needed for WebSockets and many concurrent connections.

## 8. Gotchas, decisions and open questions
- **Decision:** Django 5.2 LTS, not 6.1. SPEC asks for LTS, and it supports Python 3.14 since 5.2.8 (ADR 0001).
- **Decision:** no `campus` on User yet (don't build ahead). It will be added once `Campus` exists (S2-01/S2-02).
- **Decision:** migrations are explicit, never at container start.
- **Gotcha:** stock admin forms assume `username` → custom forms.
- **Gotcha:** the `USERNAME_FIELD` check needs `unique=True`, which is case-sensitive; the `Lower()` constraint is the
  real rule.
- **Gotcha:** the venv lives in `/opt/venv` so the bind mount can't hide it. Adding dependencies needs an image
  rebuild.
- **Note:** a throwaway superuser `admin@campus.test` exists in the local dev database only.

## 9. Glossary

| Term | Meaning |
|---|---|
| 12-factor config | Configuration from environment variables, not code |
| abstract model | A model with no table whose fields are inherited by children |
| app (Django) | A self-contained feature package listed in `INSTALLED_APPS` |
| Argon2 | A modern, deliberately slow password-hashing algorithm |
| ASGI / WSGI | Async / sync interfaces between web servers and Python apps |
| `AUTH_USER_MODEL` | Setting telling Django which model is the user |
| defense in depth | Several independent layers protecting the same rule |
| fail fast | Stop at startup with a clear error instead of failing later |
| functional constraint | A DB constraint on an expression, e.g. `Lower("email")` |
| manager | The `Model.objects` object that creates and queries rows |
| migration | A versioned file describing database schema changes |
| natural key | A human identifier used for lookup (email here) instead of the primary key |
| uvicorn | The ASGI server that runs our Django app |
