# Engineering Standards — Campus Marketplace

How code is written in this repo. Claude Code follows this file on every ticket; the human reviews against it.
Production style means **readable, testable, changeable, and boring in the right places** — not maximum abstraction.

---

## 1. Principles (applied pragmatically)

| Principle | What it means here | Smell that it's being violated |
|---|---|---|
| **Readability first** | Code is read 10× more than written. Clear names beat comments; comments explain *why* | You need to read a function twice to know what it does |
| **Single Responsibility (S)** | A module/function has one reason to change. Views handle HTTP, services handle business rules, models hold data + invariants | A view that validates, queries, sends email, and formats output |
| **Open/Closed (O)** | Add new behavior by adding code, not editing a big `if/elif` | Adding a search mode means editing 5 files' conditionals |
| **Liskov (L)** | Any implementation of an interface (e.g., a fake Gemini adapter) is a drop-in replacement | Tests need `if isinstance(client, FakeClient)` |
| **Interface Segregation (I)** | Small, focused interfaces (`Embedder`, `PlanGenerator`) rather than one giant `AIService` | A fake must implement 12 methods to test one |
| **Dependency Inversion (D)** | Business code depends on a `Protocol`, not on the Gemini SDK or boto3 directly | Importing `google.genai` inside `search/services.py` |
| **KISS / YAGNI** | Build what the current ticket needs. No speculative generality | A plugin system for one implementation |
| **DRY, with the rule of three** | Duplicate twice; extract on the third occurrence, once the shape is clear | A "helper" with 6 boolean flags to serve 4 callers |
| **Fail fast** | Validate at the boundary, raise specific errors early, never continue with bad state | `None` propagating 4 layers before crashing |
| **Make illegal states unrepresentable** | Enums, DB constraints, Pydantic `extra="forbid"`, typed value objects | Status stored as a free-form string |
| **Functional core, imperative shell** | Pure functions for logic (RRF, state transitions, gap detection); side effects at the edges | Ranking logic that also queries the DB |
| **Composition over inheritance** | Prefer small functions and objects you combine; inherit only for framework base classes | 4-level class hierarchies of views or services |

> **Over-engineering is also a defect.** Every abstraction must name the concrete problem it solves. If it can't, remove it.

---

## 2. Backend architecture (Django)

### 2.1 Layers and their rules

```
HTTP / WebSocket / Celery  →  transport layer   (views, consumers, tasks)       thin: parse → call → respond
                           →  serializers / schemas (input & output contracts)   validation of shape, not business rules
                           →  services   (commands: change state)                business rules, transactions, side effects
                           →  selectors  (queries: read state)                   campus scoping, filtering, query composition
                           →  models     (data, constraints, small invariants)
                           →  adapters   (Gemini, S3, email, Redis features)     behind Protocols, with fakes
```

| Rule | Detail |
|---|---|
| Views/consumers/tasks are thin | No ORM writes, no business decisions. They call **one** service or selector |
| Services own writes and transactions | `@transaction.atomic` lives in services; side effects via `transaction.on_commit` (outbox from Week 7) |
| Selectors own reads | Every selector takes the `user` (or `campus_id`) and applies campus scoping — impossible to forget |
| Keyword-only, typed arguments | `def change_status(*, listing_id: UUID, actor: User, new_status: ListingStatus, expected_version: int) -> Listing` |
| Cross-app calls go through public services/selectors only | Never import another app's models to write them. Enforced by **import-linter** contracts |
| No business logic in Django signals | Signals hide control flow. Call services explicitly |
| Domain exceptions, mapped once | `apps/common/exceptions.py`: `DomainError` → `NotFound`, `PermissionDenied`, `VersionConflict`, `InvalidTransition`, … mapped to the error envelope in one DRF exception handler (and one WS error helper) |
| Settings are typed and centralized | Read environment once (Pydantic settings or `django-environ`) — no `os.environ` scattered in code |

### 2.2 App layout (each app looks the same)

```
apps/listings/
  __init__.py
  apps.py
  models.py           # models + constraints + small invariants
  enums.py            # TextChoices: ListingStatus, Condition
  services.py         # create_listing, update_listing, change_status, soft_delete   (split into services/ when > ~400 lines)
  selectors.py        # get_listing_for_user, browse_listings, search_listings
  state_machine.py    # transition table + pure can_transition()
  serializers.py      # input/output serializers (separate classes for input vs output)
  views.py            # thin API views
  urls.py
  permissions.py
  tasks.py            # thin Celery tasks that call services
  admin.py
  tests/  test_services.py  test_selectors.py  test_api.py  test_state_machine.py  factories.py
```

### 2.3 Why we do NOT add a Repository layer over the ORM
The Django ORM (managers/querysets) already is a repository/unit-of-work implementation. Wrapping it adds indirection
without benefit for this project. **Selectors** give us the same testable, named queries. (Interview point: know the
Repository pattern, and explain why you chose not to use it here.)

---

## 3. Design patterns used in this project

Each pattern is introduced when its problem appears. Claude names the pattern during the walkthrough ("Pattern spotlight").

| Pattern | Where | Problem it solves | Week |
|---|---|---|---|
| **Layered architecture / Service layer** | services.py, selectors.py | Keeps HTTP, business rules, and data separate and testable | 1–2 |
| **Command–Query Separation** | services (commands) vs selectors (queries) | Reads never mutate; writes are explicit | 2–3 |
| **Unit of Work** | `transaction.atomic` + `on_commit` in services | All-or-nothing changes; side effects only after commit | 2+ |
| **Decorator** | `@rate_limited(scope=…)`, `@idempotent(scope=…)` | Cross-cutting concerns without cluttering handlers | 2, 7 |
| **Middleware / Chain of Responsibility** | correlation-ID, error-envelope handling | Request-wide behavior in one place | 1 |
| **State pattern (table-driven state machine)** | listings/state_machine.py, offers/state_machine.py | Explicit allowed transitions; easy exhaustive tests | 3–4 |
| **Optimistic concurrency** | versioned conditional UPDATE | Lost updates without locks | 3 |
| **Value Object** | `Money` (cents), `SearchPlan`, `Sequence` | Validated, immutable domain values | 3, 6 |
| **DTO** | serializers / Pydantic schemas | Explicit, versioned API contracts | 1+ |
| **Adapter + Ports (Protocols)** | `storage/`, `email/`, `search/ai/` adapters | Swap S3↔RustFS, real↔fake Gemini; isolate vendors | 4, 6 |
| **Factory** | `get_storage()`, `get_ai_client()` from settings; factory_boy in tests | One place decides which implementation to build | 4, 6 |
| **Strategy** | `Retriever` protocol: `KeywordRetriever`, `VectorRetriever`; `HybridRetriever` composes them | New search modes without editing callers | 6 |
| **Composite** | `HybridRetriever` built from other retrievers + RRF fuser | Combine strategies uniformly | 6 |
| **Retry with exponential backoff + jitter** | adapters, Celery tasks, WS client reconnect | Transient failures without thundering herds | 4–6 |
| **Circuit breaker (simple)** | Gemini adapter: open after N consecutive failures for 30 s | Stop hammering a failing dependency; fast fallback | 6 |
| **Graceful degradation / Fallback** | assistant → keyword search | AI outage doesn't break search | 6 |
| **Publish–Subscribe** | Channels groups `user.<id>` | Fan-out to any server process and any tab | 5 |
| **Idempotent Receiver** | `client_message_id`, task idempotency keys | Retries without duplicates | 5, 7 |
| **Domain Events + Transactional Outbox** | `outbox_events`, dispatcher | Never lose follow-up work after commit | 7 |
| **Cache-Aside with versioned keys** | listing detail cache | Fast reads without invalidation bugs | 7 |
| **Reducer (frontend)** | realtime conversation state | Pure, testable state transitions for gap detection/dedupe | 5 |
| **Provider / Context (frontend)** | `RealtimeProvider`, `AuthProvider` | One shared socket/session for the app | 2, 5 |
| **Custom hooks / Container–Presentational (frontend)** | `useListing`, `useSendMessage`; dumb UI components | Data logic separate from rendering | 2+ |

**Anti-patterns to avoid (and be able to explain):** god objects/views, anemic "utils.py" dumping grounds, business logic in signals or
serializers' `save()`, boolean-flag arguments, deep inheritance, catching bare `Exception` and continuing, magic strings, premature
microservices, generic base classes "for later".

---

## 4. Code style

### Python
- `ruff` (lint + format, line length 100), `mypy --strict` for `apps/` (django-stubs), type hints on every function.
- Naming: functions are verbs (`create_offer`), booleans read as questions (`is_owner`, `can_transition`), no abbreviations.
- Functions ≤ ~40 lines and cyclomatic complexity ≤ 10 (ruff `C901`); more → extract.
- Keyword-only args for anything with more than 2 parameters. No mutable default args. Enums (`TextChoices`) instead of strings.
- Docstrings on public services/selectors: what it does, rules enforced, exceptions raised.
- Constants in `constants.py`/settings, not inline magic numbers.
- Async: consumers are async; DB access from async code goes through `database_sync_to_async` wrappers around services.

### TypeScript / React
- `strict: true`, no `any` (use `unknown` + narrowing), ESLint (typescript-eslint, react-hooks, jsx-a11y, import order), Prettier.
- Feature folders: `features/listings/{api.ts, hooks.ts, components/, pages/, schemas.ts, types.ts}`.
- Components don't call `fetch`; they use hooks that wrap the generated API client + TanStack Query.
- Small components (< ~150 lines), props typed, no prop drilling beyond 2 levels (use context or composition).
- Zod schemas are the single source for form validation; API types come from OpenAPI generation (never hand-written).
- Error boundaries per route; loading/empty/error states for every data view.

### Database & migrations
- One logical change per migration; descriptive names; reversible when possible.
- Schema changes and data backfills in separate migrations. Constraints named explicitly.
- Every new query on a hot path gets an `EXPLAIN ANALYZE` in the PR.

---

## 5. Errors, logging, configuration
- Raise **specific** domain exceptions; never return `None` to signal failure in services.
- Never swallow exceptions. If you catch, either handle meaningfully, translate to a domain error, or re-raise.
- Log events, not prose: `log.info("listing.status_changed", listing_id=…, from_status=…, to_status=…)`. No PII, tokens, or
  message bodies.
- Timeouts on every network call. Retries only for transient errors, bounded, with jitter.
- 12-factor config: everything environment-specific comes from env vars; the same image runs everywhere.

---

## 6. Testing standards
- **Arrange–Act–Assert**, one behavior per test, names that read as specs:
  `test_change_status_returns_conflict_when_version_is_stale`.
- Test the **service/selector layer** most heavily; API tests cover HTTP contract, auth, and error mapping.
- **Fakes over mocks** for adapters (a `FakeAIClient` implementing the Protocol). Mock only at process boundaries.
- Factories (factory_boy) instead of fixtures with hard-coded rows. No `sleep()` in tests; use deterministic clocks/events.
- Table-driven tests for state machines and permission matrices.
- Coverage gate in CI: **≥ 85% for `services.py`, `selectors.py`, `state_machine.py`, and adapters**; overall reported but not gamed.
- Every bug fix starts with a failing test that reproduces it.

---

## 7. Automated enforcement (set up in Week 1, ticket S1-12)

| Tool | Enforces | Where |
|---|---|---|
| **pre-commit** | ruff, ruff-format, mypy (changed files), eslint, prettier, end-of-file/trailing whitespace, large-file check | Local, before every commit |
| **gitleaks** (or detect-secrets) | No secrets committed | pre-commit + CI |
| **commitlint** (Conventional Commits + Jira key) | Commit message format | commit-msg hook + CI on PR title |
| **import-linter** | Layer and app-boundary contracts (e.g., `views` may not import `models` of other apps; `services` may not import `views`) | CI |
| **mypy --strict / tsc --strict** | Types | CI |
| **ruff C901 / eslint complexity** | Complexity ≤ 10 | CI |
| **pytest-cov thresholds** | Coverage gate on core layers | CI |
| **Optional: SonarCloud** (free for public repos) or CodeQL | Code smells, duplication, security hotspots dashboard | CI |

A rule that isn't enforced by a tool is enforced in review using Section 8.

---

## 8. Design review checklist (add to every PR review)
- [ ] Is each function/class doing one thing? Could I name it without "and"?
- [ ] Does business logic live in services/selectors, not in views, serializers, consumers, or tasks?
- [ ] Are external dependencies behind an adapter Protocol with a fake for tests?
- [ ] Are inputs validated at the boundary and invariants enforced by DB constraints?
- [ ] Is every new abstraction justified by a current need (not "for later")?
- [ ] Are names precise? Any magic strings/numbers left?
- [ ] Are errors specific and mapped once? Any swallowed exceptions?
- [ ] Would a new teammate understand this file in 5 minutes?
- [ ] Which pattern/principle does this PR use, and is it written in the PR's "How it works" section?

---

## 9. Refactoring discipline
- Refactor in **separate commits** (or PRs) from behavior changes: `refactor(search): extract Retriever protocol [CM-61]`.
- Tests must be green before and after; no behavior change in a refactor commit.
- Leave the code a little better than you found it, within the ticket's scope (boy-scout rule). Bigger clean-ups get their own ticket.
- Each sprint's buffer day includes a 1-hour "tech debt review": list smells found during the week as Jira tasks labeled `tech-debt`.

---

## 10. Recommended reading (in order of usefulness for this project)
1. *A Philosophy of Software Design* — John Ousterhout (deep modules, complexity).
2. *Architecture Patterns with Python* ("Cosmic Python", free online) — service layer, unit of work, events, outbox.
3. HackSoft **Django Styleguide** (GitHub) — the services/selectors approach used here.
4. *Refactoring* (2nd ed.) — Martin Fowler; the catalog of code smells and safe refactorings.
5. *Clean Code* — Robert C. Martin; read the naming/functions chapters, take dogmatic rules with judgment.
6. *Designing Data-Intensive Applications* — Martin Kleppmann; for Weeks 5–7 (ordering, delivery guarantees, consistency).
7. refactoring.guru — quick visual reference for each design pattern.
