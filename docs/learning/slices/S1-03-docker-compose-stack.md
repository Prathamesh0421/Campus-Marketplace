# S1-03 — Docker Compose stack + Makefile (Jira CM-11)

> Study note for revision (backfilled under CM-92 from the 2026-12-07 journal entry and the code on `main`).
> Line numbers refer to `docker-compose.yml` and `Makefile` on `main` as of CM-13. The `api` service (lines 97–117)
> was added later, in S1-04.

## 1. What we built and why

Every feature needs real backing services on your laptop, started with one command and identical for everyone.

| Need | Service | Image | SPEC |
|---|---|---|---|
| Source of truth for all data, plus vector search later | `postgres` | `pgvector/pgvector:pg18-bookworm` | §3, rule 1 |
| Cache, Celery broker, rate limits, WebSocket channel layer (disposable) | `redis` | `redis:8.8.5-alpine` | rule 1 |
| S3-compatible storage for listing images | `rustfs` (+ `rustfs-perms`, `rustfs-init`) | `rustfs/rustfs:1.0.7`, `rustfs/rc:v0.1.38` | §3 (ADR/SPEC change PR #3) |
| Catch outgoing email locally (verification, password reset) | `mailpit` | `axllent/mailpit:v1.34.1` | §3 |
| One-word commands | `Makefile` | — | CLAUDE.md §6 |
| Documented configuration without real secrets | `.env.example` (copied to the git-ignored `.env`) | — | rule 8 |

**Why RustFS, not MinIO:** the `minio/minio` image is no longer published, so SPEC was changed first (PR #3) to use
RustFS, an S3-compatible store.

## 2. Concepts

### Docker Compose
- **Analogy:** a band's setlist and stage plan. Instead of telling each musician separately when to start and where to
  plug in, one sheet describes everyone, and `docker compose up` starts the whole show.
- **Real explanation:** `docker-compose.yml` declares **services**. Each one has an image, environment variables,
  ports, volumes and dependencies. Compose creates a private **network** where services reach each other by
  **service name** (e.g. `postgres:5432`).
- **In our code:** `docker-compose.yml`. The Makefile wraps the common commands.

### Named volume vs container layer
- A **named volume** (`pgdata`, `rustfsdata`, lines 119–121) is storage managed by Docker that survives
  `docker compose down`. Only `down -v` deletes it.
- Data written anywhere else lives in the container's writable layer and disappears when the container is recreated.
- **Redis has no volume on purpose** (comment above `redis`). It is disposable: losing it must never lose a listing,
  offer or message (rule 1).

### Health check vs "started"
- **Analogy:** a restaurant that has opened its doors (started) vs one that can actually serve food (healthy).
- **Real explanation:** a container counts as "started" the moment its process launches. Postgres then needs a few
  seconds before it accepts connections. A **health check** is a command Docker runs repeatedly (e.g. `pg_isready`
  every 5 s); the container is **healthy** only when it succeeds.
- **In our code:** `healthcheck:` blocks on postgres (lines 18–23), redis, rustfs, mailpit (built into the image),
  and later api.

### `depends_on` conditions
- `condition: service_healthy`: wait until the dependency is **healthy**, not just started.
- `condition: service_completed_successfully`: wait until a **one-shot** container has finished with exit code 0.
- **In our code:**
  - `rustfs` waits for `rustfs-perms` to complete (line 47).
  - `rustfs-init` waits for `rustfs` to be healthy (line 75).
  - Later, `api` waits for `postgres` to be healthy (line 111).

### One-shot containers
- Containers that do one job and exit:
  - `rustfs-perms` (lines 36–41) runs `chown -R 10001:10001 /data`, because RustFS runs as user ID 10001 and needs
    to own its data folder.
  - `rustfs-init` (lines 70–87) creates the bucket with the `rc` client:
    `rc bucket create --ignore-existing "local/$$S3_BUCKET"`. `--ignore-existing` makes it safe to run again
    (**idempotent**).

### Init scripts run only on an empty data directory
- Files mounted into `/docker-entrypoint-initdb.d` (line 17) run **once**, when Postgres starts with an **empty**
  data volume. `infra/postgres/init/01-extensions.sql` enables `vector` (embeddings, Week 6), `pg_trgm` (fuzzy text
  search) and `citext` (case-insensitive text).
- `IF NOT EXISTS` makes the script safe to re-run by hand.

### `$$` escaping
- Compose replaces `${VAR}` with values from `.env` **when it reads the file**. `$$VAR` means "a literal `$VAR`":
  leave it for the container's shell to expand at run time, using the container's own environment.
- Examples: `pg_isready -U $${POSTGRES_USER}` (line 19) and `make psql`'s `$$POSTGRES_USER` (Make also uses `$$` for
  a literal `$`).

### Binding ports to 127.0.0.1
- `"127.0.0.1:${POSTGRES_PORT}:5432"` (line 13) publishes the port **only on your own machine**. Without
  `127.0.0.1`, anyone on the same Wi-Fi could reach your database (comment on line 2).

### `.env` and `.gitignore` negation
- `.env` holds real local values and is git-ignored. `.env.example` lists all variables with safe placeholder values
  and **is** committed.
- In `.gitignore`, `.env.*` ignores every `.env.something`, and the next line `!.env.example` re-includes the example
  (`!` means "except").

## 3. File by file

### `docker-compose.yml`
- **Problem:** start every backing service, with the same versions, wired together, with one command.
- **Caller:** `docker compose ...`, usually via the Makefile.
- **In → out:** `.env` values in → running, healthy containers on a private network out.
- **Without it:** everyone installs Postgres, Redis and so on by hand, at different versions ("works on my machine").
- **Key lines:**
  - 6–23 `postgres`:
    - The volume is mounted at `/var/lib/postgresql`, not `.../data`. The comment on line 15 explains why: Postgres
      18 keeps data in a versioned subfolder.
    - The init folder is mounted read-only (`:ro`).
  - 25–33 `redis`: no volume.
  - 36–65 `rustfs-perms` → `rustfs`: one-shot permissions fix, then the store, with API on 9000 and console on 9001.
  - 70–87 `rustfs-init`: `profiles: ["tools"]` means plain `docker compose up` **skips** it. It only runs when called
    explicitly (see the Makefile).
  - 89–93 `mailpit`: SMTP on 1025 (Django sends here), web UI on 8025.
  - 119–121 named volumes `pgdata`, `rustfsdata`.
- **Design note:** a pinned image tag for every service, never `latest` (rule 10: pin versions).

### `Makefile`
- **Problem:** short, memorable commands that hide long Compose invocations.
- **Key lines:**
  - `up` (lines 7–10) checks `.env` exists (with a helpful message if not), runs `docker compose up -d --wait`
    (`-d` = in the background, `--wait` = return only when everything is healthy), then
    `docker compose run --rm rustfs-init` to create the bucket.
  - `psql` (lines 21–22) opens a database shell inside the container.
  - `help` (lines 4–5) lists every target from its `## comment`.
- **Why `rustfs-init` isn't part of `up --wait`:** `--wait` treats a container that exited as a failure, even with
  exit code 0. So the one-shot init lives in the `tools` profile and is run explicitly afterwards.

### `.env.example` and `infra/postgres/init/01-extensions.sql`
- `.env.example` documents every variable Compose and Django need (database credentials and ports, RustFS keys and
  bucket, Mailpit ports, Django settings module, secret key, database URL). Setup:
  `cp .env.example .env`.
- `01-extensions.sql` enables three Postgres extensions on first boot (see Concepts).

## 4. One command traced end to end

```
make up
 │  Makefile: test -f .env  (missing? print "cp .env.example .env" and stop)
 ▼
docker compose up -d --wait
 ├─ postgres starts → empty volume? run 01-extensions.sql (first boot only) → pg_isready → healthy
 ├─ redis starts → redis-cli ping → healthy
 ├─ rustfs-perms: chown 10001 /data → exits 0 ─▶ rustfs starts → curl /health → healthy
 ├─ mailpit starts → built-in health check → healthy
 └─ (later: api waits for postgres healthy → uvicorn → healthy)
 ▼
--wait returns when all are healthy
 ▼
docker compose run --rm rustfs-init
 │  rc alias set local http://rustfs:9000 ... && rc bucket create --ignore-existing local/$S3_BUCKET
 ▼
make psql  →  \dx  →  vector, pg_trgm, citext listed
```

## 5. Break-it results (from the session)

| Exercise | Prediction | What happened | Why |
|---|---|---|---|
| `make down` then `make up`: is the test row still there? | Data kept ✅ | Data kept | `down` removes containers, not named volumes |
| `docker compose down -v` then `up` | ❌ (predicted wrongly) | Row and bucket contents gone; extensions recreated | `-v` deletes volumes; the empty data dir triggers the init SQL again |
| Change `POSTGRES_PASSWORD` in `.env` after first boot | ❌ (predicted wrongly) | No effect: the old password still works | `POSTGRES_*` variables are applied only when the data directory is first created; afterwards the password lives in the database |

## 6. Explain-back
In session: health-check question answered correctly in the next session (S1-04), including started vs healthy.
Model answers for revision:

**Q1. What is the difference between "started" and "healthy", and why do we care?**
Started means the process launched. Healthy means the health-check command succeeds, e.g. Postgres actually accepts
connections. With `depends_on: condition: service_healthy`, the API doesn't start until the database can serve it.
`make up --wait` returns only when everything is usable, so the next command (`make migrate`) doesn't fail randomly.

**Q2 (quiz #1, second half). Bind mount vs named volume?**
A **bind mount** maps a folder from your Mac into the container (`./backend:/app`). You edit files on the Mac and the
container sees them instantly, which is great for code in development. A **named volume** (`pgdata`) is storage
managed by Docker with no obvious Mac path. It is best for data like databases, and survives container removal until
`down -v`.

**Q3. Why did changing `POSTGRES_PASSWORD` do nothing?**
The official Postgres image uses `POSTGRES_USER/PASSWORD/DB` only when initialising an empty data directory. After
that, users and passwords are stored *inside* the database on the volume. To change it, run `ALTER USER` in
`psql`, or wipe the volume with `down -v` and lose the data.

**Q4. Why is Redis allowed to have no volume?**
CLAUDE.md rule 1: PostgreSQL is the source of truth, and Redis only holds rebuildable things (cache, queues, rate
limits, channel layer). Losing it may slow things down but must never lose a listing, offer, message or
notification.

## 7. Interview questions to practise
- "How do you set up a reproducible local environment?" → Docker Compose with pinned images, health checks,
  `.env.example`, one `make up`.
- "What's the difference between `depends_on` and waiting for readiness?" → plain `depends_on` only orders startup;
  `condition: service_healthy` waits for the health check.
- "How do you keep local services secure?" → bind ports to 127.0.0.1, no secrets in Git, `.env` git-ignored.
- "What does idempotent mean? Give an example." → safe to run twice with the same result:
  `CREATE EXTENSION IF NOT EXISTS`, `rc bucket create --ignore-existing`.

## 8. Gotchas, decisions and open questions
- **Gotcha:** the `minio/minio` image is gone → RustFS (SPEC change PR #3 came first).
- **Gotcha:** RustFS runs as UID 10001 → `rustfs-perms` one-shot container. `rc mb` is deprecated → use
  `rc bucket create`.
- **Gotcha:** `up --wait` fails on exited one-shot containers → `tools` profile, run explicitly.
- **Gotcha:** port 5432 clashed with another project's Postgres (that container was stopped). `POSTGRES_PORT` is
  configurable.
- **Gotcha:** branched from the wrong base once; fixed before any commit. Always `git switch main && git pull` first.
- **Decision:** image versions are pinned and recorded in ADR 0001.

## 9. Glossary

| Term | Meaning |
|---|---|
| bind mount | A host folder mapped into a container (`./backend:/app`) |
| Compose profile | A tag that excludes a service from plain `up` unless requested |
| `depends_on` condition | Wait for a dependency to be healthy or to finish successfully |
| extension (Postgres) | An add-on feature enabled with `CREATE EXTENSION` (e.g. `vector`) |
| health check | A command Docker runs repeatedly to decide if a container is usable |
| idempotent | Running it again has the same result as running it once |
| named volume | Docker-managed persistent storage (`pgdata`) |
| one-shot container | A container that does one job and exits |
| pgvector | Postgres extension for storing and searching embedding vectors |
| S3-compatible | Speaks Amazon S3's API, so the same code works locally (RustFS) and on AWS |
| service name | A container's hostname inside the Compose network (`postgres`) |
