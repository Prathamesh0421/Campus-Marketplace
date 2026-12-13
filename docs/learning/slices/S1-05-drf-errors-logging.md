# S1-05 — DRF, error envelope, correlation IDs, JSON logging (Jira CM-13)

> Study note for revision. Journal handoff lives in `docs/learning/journal.md`; this file is the long version.
> Line numbers refer to the code as merged in this PR.

## 1. What we built and why

Before this slice, Django could serve the admin page but had no API layer. Every endpoint we build later (auth in
Sprint 2, listings in Sprint 3, chat in Sprint 5) needs three things to already exist:

| Need | What we built | SPEC |
|---|---|---|
| One error format the frontend can parse | A custom DRF exception handler that turns *any* error into the error envelope | §7.1 |
| A way to follow one request through the logs | A middleware that stamps every request with a correlation ID (`X-Request-ID`) | §7.1, §14 |
| Logs that machines can search and that never leak secrets | structlog JSON logging with a redaction processor | §14, CLAUDE.md rule 8 |
| A description of the API the React client is generated from | drf-spectacular at `/api/schema/` and Swagger UI at `/api/docs/` (local only) | §7.1 |

New libraries (recorded in ADR 0001): `djangorestframework 3.18.3`, `drf-spectacular 0.30.0`, `structlog 26.1.0`,
`djangorestframework-stubs 3.18.2` (dev only, for strict mypy).

## 2. Concepts

### DRF (Django REST Framework)
- **Analogy:** Django knows how to serve web pages; DRF is the add-on that teaches it to speak JSON APIs politely.
- **Real explanation:** DRF adds `APIView` (a view class for APIs), serializers (validate incoming data), parsers
  (read JSON bodies), renderers (write JSON responses), and a single hook for errors (`EXCEPTION_HANDLER`).
- **In our code:** settings `REST_FRAMEWORK` in `config/settings/base.py` — JSON-only renderer and parser (so no
  browsable HTML API), our exception handler, and drf-spectacular's schema class.

### Error envelope
- **Analogy:** every shop uses the same return slip, whatever went wrong with your order.
- **Real explanation:** every non-2xx response has the same shape:
  `{"error": {code, message, field_errors, correlation_id, retryable, details}}`. `code` comes from a closed list of 14
  names in SPEC §7.1 (15 since ADR 0002). The frontend writes one error parser instead of one per endpoint.
- **In our code:** `common/errors.py` (the names), `common/exception_handler.py` (the translator).

### Exception handler
- **Analogy:** a translator at the border: errors arrive in many languages (Django, DRF, ours, Python crashes) and
  leave in one.
- **Real explanation:** DRF calls the function named in `EXCEPTION_HANDLER` whenever an exception escapes a DRF view.
  It returns the `Response` the client gets. Unknown exceptions are treated as bugs: full traceback to the server log,
  a bland `INTERNAL_ERROR` to the client ("fail safe" default).
- **In our code:** `api_exception_handler` in `common/exception_handler.py`.

### Middleware
- **Analogy:** airport security: every passenger passes through it on the way in, no matter which gate they fly from.
- **Real explanation:** a function that wraps *every* request: code before `get_response(request)` runs on the way in,
  code after runs on the way out. Order in `MIDDLEWARE` matters: first in the list = outermost layer.
- **In our code:** `common/middleware.py`, listed first in `MIDDLEWARE` so every inner layer sees the ID.

### Correlation ID and contextvars
- **Analogy:** a hospital wristband. Put on at the front desk, readable by any nurse, never mixed up between patients.
- **Real explanation:** a **correlation ID** is a unique string per request. It is returned in the `X-Request-ID`
  header, written into the error body, and added to every log line, so you can search one ID and see one request's
  whole story. It is stored in a **contextvar**: a variable where each concurrent request sees its own value (a
  plain global would be overwritten by other requests running at the same time under ASGI).
- **In our code:** `structlog.contextvars.bind_contextvars(correlation_id=...)` in `_start`; read back by
  `merge_contextvars` (logs) and `_envelope` (error body).

### Structured logging, processors, redaction
- **Analogy:** a car assembly line: the log entry (a dict) passes stations; each adds or fixes one thing; the last
  one paints it as JSON.
- **Real explanation:** a **structured log** is one JSON object per line, not free text, so tools can filter on
  fields (`status >= 500`, `correlation_id = "..."`). structlog **processors** are small functions that transform the
  event dict. **Redaction** replaces values of sensitive keys (`password`, `token`, `email`, …) with `[REDACTED]`.
- **In our code:** `common/logging.py`. Both worlds — our `structlog` loggers *and* Django/uvicorn's standard-library
  `logging` — go through the same processors (`foreign_pre_chain`).

### OpenAPI
- **Analogy:** a restaurant menu written in a format a robot can read.
- **Real explanation:** a machine-readable description of every endpoint, its inputs and outputs. drf-spectacular
  generates it from our views. In S1-08 the TypeScript client is generated from it, so frontend and backend can't
  silently disagree about field names.
- **In our code:** `config/urls.py` (schema + docs routes, only when `EXPOSE_API_DOCS`), `common/openapi.py` (adds the
  `ErrorResponse` schema that no view returns directly).

## 3. File by file

Each file answers: **What problem? Who calls it? Input → output? What breaks without it?**

### `common/errors.py`
- **Problem:** one fixed vocabulary of error names, and one standard way to say "this went wrong, tell the client".
- **Caller:** the exception handler today; service code later (`raise VersionConflict(...)` in Sprint 3).
- **In → out:** an error description → an exception object holding everything the envelope needs.
- **Without it:** every endpoint invents its own error names and shapes.
- **Key lines:**
  - 12–27 `ErrorCode(StrEnum)`: fixed names; a typo like `ErrorCode.NOT_FOUDN` fails immediately.
  - 30–40 class attributes are defaults that subclasses override.
  - 42–55 `__init__`: everything optional; the `*` makes arguments keyword-only.
- **Design note:** imports nothing from Django/DRF, so services can raise errors without knowing about HTTP
  (separation of concerns).

### `tests/urls_errors.py` + `tests/test_exception_handler.py`
- **Problem:** prove each error type produces the right envelope, status and code.
- **Caller:** pytest. `pytestmark = pytest.mark.urls("tests.urls_errors")` swaps in the test-only URL list.
- **Key ideas:**
  - `urls_errors.py` is a "menu of disasters": one tiny view per exception, built by the `raiser()` factory.
  - `client` is a **fixture**: Django's fake browser, sending requests through the whole real stack without a server.
  - `error_of()` checks the envelope's shape on every call.
  - `@pytest.mark.parametrize` runs one test with 5 inputs.
- **Test names are the spec in plain English**: e.g. `test_unhandled_exception_is_500_without_leaking_internals`.

### `common/exception_handler.py` (read bottom-up)
- **Problem:** turn *every* exception into the envelope.
- **Caller:** DRF, automatically (`REST_FRAMEWORK["EXCEPTION_HANDLER"]`).
- **In → out:** exception → `Response` (status, JSON body, headers).
- **Flow:**
  - `api_exception_handler` (90) does four jobs: translate, roll back, shape, respond.
  - `_to_app_error` (30–60) is a chain of `isinstance` checks: our errors pass through unchanged; Django errors are
    converted to DRF ones; each DRF error maps to a SPEC code (a wrong method maps to `METHOD_NOT_ALLOWED`, ADR 0002). Specific checks come first and the catch-all comes last
    (order matters).
  - The catch-all (58–60) logs the traceback server-side and sends a bland 500 to the client.
  - `_build` (63) is a small factory. `_envelope` (77) builds the SPEC dict; line 83 reads the correlation ID from
    the contextvar.
  - `_plain` (21) recursively turns DRF's `ErrorDetail` objects into plain strings.
  - 94–97: `Retry-After` header for throttling, `math.ceil(7.2) = 8`. It rounds up, because rounding down tells
    clients to retry too early.

### `common/views.py` + `config/urls.py` + `common/openapi.py`
- **Routing rule:** `urlpatterns` is checked top to bottom; first match wins; no match → Django's HTML 404.
- `config/urls.py`:
  - Lines 12–16 register `/api/schema/` and `/api/docs/` **only if** `EXPOSE_API_DOCS` is True (local). In prod
    the routes don't exist at all, which reduces the attack surface.
  - Line 19 is the catch-all `re_path(r"^api/", ...)`. It must stay last, or it would swallow the docs routes.
- `ApiNotFoundView`:
  - Raises `NotFound` in `initial()`, which DRF runs before choosing `get`/`post`/`delete`, so every method gets a
    JSON 404.
  - Empty `authentication_classes` / `permission_classes` mean an unknown URL is a 404 for everyone, never "please
    log in".
  - `@extend_schema(exclude=True)` keeps it out of the docs.
- `openapi.py`: the envelope is produced by the handler, not returned by any view, so drf-spectacular can't discover
  it. We declare `ErrorResponse` by hand and add it with `APPEND_COMPONENTS`.

### `common/middleware.py`
- **Problem:** give every request an ID, make it available everywhere, and log one line per request.
- **Caller:** Django: once at startup (`request_id_middleware(get_response)`), then the returned function per request.
- **Key lines:**
  - 19 `_VALID_REQUEST_ID`: 8–64 chars of `[A-Za-z0-9_-]`. Client IDs are validated because they end up in our logs
    (log injection, bloat).
  - 24–28 accept a valid client ID, otherwise generate `uuid4().hex`.
  - 31–37 `_start` (on the way in): clear old context, `bind_contextvars`, start the stopwatch.
  - 40–55 `_finish` (on the way out):
    - set the response header;
    - log `request_finished` with method, **route template** (not the raw URL, so no IDs or query strings in logs),
      status and latency.
    - It deliberately does **not** clear the context (see gotcha below).
  - 58–78: sync and async versions of the same three steps. Under ASGI (uvicorn) Django may hand us either kind of
    `get_response`.

### `common/logging.py` (+ `common/apps.py`, `LOGGING_CONFIG = None`)
- **Problem:** every log line is JSON, includes the correlation ID, and has secrets redacted.
- **Caller:** `CommonConfig.ready()` calls `configure_logging()` once at startup. `LOGGING_CONFIG = None` tells
  Django not to configure logging itself.
- **Key lines:**
  - 15–33 `SENSITIVE_KEYS` uses an **exact** key-name match: `tokens_used` (Gemini usage) stays visible, while
    `password` / `email` / `token` are hidden.
  - 36–46 `_redact`: recursive, and returns a new dict (the input is not mutated).
  - 55–63 `shared` processors: contextvars → level → logger name → UTC timestamp → redact → traceback.
  - 64–69 `structlog.configure(...)` with `wrap_for_formatter`, which hands structlog events to the stdlib handler.
  - 70–100 `dictConfig`: one `console` handler with the JSON formatter. `foreign_pre_chain: shared` gives Django and
    uvicorn lines the same processors.
  - uvicorn's own handlers are redirected to ours. `uvicorn.access` is silenced: it can't carry the ID, and
    `request_finished` replaces it.

## 4. One request traced end to end

`curl -H 'X-Request-ID: abc12345' localhost:8000/api/nope`

```
curl
 │  GET /api/nope   X-Request-ID: abc12345
 ▼
uvicorn ──▶ config.asgi.application
 ▼
request_id_middleware (async branch)
 │  _start(): "abc12345" passes the regex → clear_contextvars() → bind_contextvars(correlation_id="abc12345")
 ▼
other middleware (security, session, CSRF, ...)
 ▼
config/urls.py: admin/? no · (docs routes) no · ^api/ YES → ApiNotFoundView
 ▼
ApiNotFoundView.initial() raises NotFound
 ▼
DRF calls api_exception_handler(exc)
 │  _to_app_error → NOT_FOUND / 404 · set_rollback() · _envelope reads correlation_id from the contextvar
 ▼
Response 404 {"error": {"code": "NOT_FOUND", ..., "correlation_id": "abc12345"}}
 ▼
request_id_middleware _finish(): header X-Request-ID: abc12345 · log "request_finished" (route "^api/", 404, latency)
 ▼
Django's outer handler logs "Not Found: /api/nope"  ← still carries correlation_id (context not cleared)
 ▼
curl prints the JSON; docker compose logs shows two JSON lines with "abc12345"
```

## 5. Break-it results (from the walkthrough session)

| Exercise | Prediction | What happened | Why |
|---|---|---|---|
| `AppError("x", {"a": 1})` in the Django shell | — | `TypeError: ... takes from 1 to 2 positional arguments but 3 were given` | `*` makes `field_errors`/`details` keyword-only, so two dict arguments can't be silently swapped |
| Change the test's expected `Retry-After` from `"8"` to `"7"` | — | Test failed: `assert '8' == '7'` | The *test* was wrong; the code correctly rounds 7.2 up. Always ask "is the code or the test wrong?" |
| `breakpoint()` in the handler, `p error` before `n` | — | `NameError: name 'error' is not defined` | The debugger pauses *before* the arrowed line runs |
| `GET` and `DELETE /api/nope`, `GET /nope` | — | JSON 404 twice; HTML debug 404 for `/nope` | The catch-all only covers `api/`; `initial()` stops every method |
| Valid / invalid / short `X-Request-ID` (D, E, F) | skipped | `my-trace-001` kept; `bad id!` and `abc` replaced with a new 32-hex ID | The regex requires the full string to be 8–64 chars of `[A-Za-z0-9_-]` |
| `log.info("login", password=..., user={"email": ...}, tokens_used=42)` in the shell | — | `password` and nested `email` redacted; `name` and `tokens_used` kept; no `correlation_id` | Recursion finds nested keys; exact-match rule; no request means no wristband |
| stdlib `logging.getLogger(...).warning(...)` | — | JSON line with level, logger, timestamp | `foreign_pre_chain` routes stdlib lines through the same processors |
| Logs appearing with no requests sent | — | `admin/login/` every 5 s | The Docker health check is a real HTTP request |

**Bug found by running the real server (not by tests):** Django's `Not Found:` warning had no `correlation_id`,
because `_finish` cleared the context before Django's outer handler logged. Fixed by not clearing at the end, and
locked in by `test_django_request_warnings_logged_after_the_middleware_also_carry_the_id`. Lesson: green unit tests
check what you thought of; running the real system shows what you didn't.

## 6. Explain-back — model answers (questions skipped in session)

**Q1 (quiz #4). What is a correlation ID and how would you use it to debug a slow request?**
A unique string attached to one request, returned in the `X-Request-ID` header and error body, and added to every log
line. To debug a slow request:
1. Get the ID from the client (header or error body).
2. Search the logs for it.
3. Read the `request_finished` line's `latency_ms`, plus every line logged during that request (later: DB timings,
   Celery tasks, Gemini calls). That shows where the time went.

**Q2 (quiz #7). What is OpenAPI, and what problem does a generated TypeScript client solve?**
OpenAPI is a machine-readable description of the API's endpoints and data shapes. Generating the TypeScript client from
it means the frontend's types always match the backend. If a field is renamed, the frontend fails to compile (and CI's
contract check fails) instead of breaking at runtime for users.

**Q3. Why does an unhandled exception return a generic `INTERNAL_ERROR` instead of the real error message?**
The real message and stack trace can contain secrets, SQL, file paths or internal details (our test uses
`"db password is hunter2"`). That helps attackers and confuses users. The traceback goes to the server log, tagged with
the correlation ID; the client gets a safe message plus the ID to report.

**Q4. Why is a contextvar used for the correlation ID instead of a global variable?**
Under ASGI one worker handles many requests concurrently. A global would be overwritten by whichever request ran last,
so logs would show the wrong ID. A contextvar gives each request its own value, and code anywhere in that request can
read it without passing it as an argument.

**Q5 (quiz #12, SRP). Give an example of Single Responsibility from this slice.**
- `errors.py` only defines error vocabulary.
- `exception_handler.py` only translates exceptions into responses.
- `middleware.py` only manages the request ID and request log line.
- `logging.py` only configures log output.

Each has one reason to change. For example, changing the JSON envelope's field names touches only `_envelope`.

## 7. Interview questions to practise

- "How do you design consistent API errors?" → one central handler, closed code list, envelope with correlation ID,
  fail-safe 500.
- "How do you trace a request across a distributed system?" → correlation ID at the edge, contextvar, every log line,
  propagated to background jobs and sockets.
- "Why structured logs?" → logs are data; query by field in CloudWatch instead of regex over prose.
- "How do you keep secrets out of logs?" → never log them (log IDs, pass data as key=value, never inside f-strings),
  plus a redaction processor as a safety net.
- "How do you test error handling?" → trigger failures deliberately (test-only endpoints), assert on the client-visible
  contract.

## 8. Gotchas and open questions

- **Image rebuild needed after adding dependencies:** `docker compose build api`. The venv is baked into `/opt/venv`,
  so `make up` alone gave `ModuleNotFoundError: rest_framework`.
- **mypy needs `.env` loaded** (the django-stubs plugin imports settings): `set -a && . ../.env && set +a`.
- **Health-check noise:** Docker hits `/admin/login/` every 5 s, which produces a `request_finished` line each time.
  Proposed for S1-06: switch the check to `/healthz` and don't log health-check requests.
- **Resolved in review (ADR 0002):** 405 now returns `METHOD_NOT_ALLOWED` with DRF's `Allow` header. 406/415 still
  use `VALIDATION_ERROR` with their own status. Changing the closed code list is an API-contract change, so it went
  through an ADR and a SPEC edit, not just code.
- `request_finished` doesn't include `user_id` yet; it will be added with authentication (S2-04).
- Correlation-ID propagation to Celery (S1-07) and WebSocket error frames (Week 5) is not built yet.

## 9. Glossary

| Term | Meaning |
|---|---|
| ASGI | Async server interface Django uses with uvicorn; one worker can juggle many requests |
| contextvar | A variable whose value is separate for each concurrent request/task |
| correlation ID | Unique per-request string used to tie logs, headers and errors together |
| DRF | Django REST Framework, the JSON API toolkit for Django |
| envelope | The fixed JSON wrapper every error response uses |
| fixture (pytest) | Something pytest provides to a test when named as a parameter (e.g. `client`) |
| handler / formatter / logger | Where log lines go / how they look / a named source of lines |
| keyword-only argument | A parameter after `*` that must be passed as `name=value` |
| log injection | Forging fake log lines by putting newlines or JSON into logged user input |
| middleware | Code that wraps every request, before and after the view |
| OpenAPI | Machine-readable API description; source for generated clients and docs |
| pdb | Python's built-in debugger (`breakpoint()`, `p`, `n`, `s`, `c`, `l`, `q`) |
| processor (structlog) | A function that transforms a log event dict |
| redaction | Replacing sensitive values with `[REDACTED]` before logging |
| `StrEnum` | An enum whose members are also strings |
