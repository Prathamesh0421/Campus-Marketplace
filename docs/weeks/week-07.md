# Week 7 — Reliability, Performance & Evidence (CM Sprint 7)

**Sprint goal:** Harden the MVP with production reliability patterns, add observability, and produce the measured
evidence for the chat latency and zero-loss claims.

| | |
|---|---|
| Epic | E7 Reliability, performance & evidence |
| Estimated effort | ~55 hours (42 points + learning time) |
| Release at end | `v0.7.0` |
| Spec sections | §2.5, §6.2, §13, §14, §15 |

Each pattern follows the same rhythm: **see the problem (break-it) → learn the pattern → build it → prove it.**

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Dual-write problem | why "commit then enqueue" can lose work | microservices.io "Transactional outbox" |
| Transactional outbox | events written with the data; dispatcher; at-least-once publishing | same |
| `SKIP LOCKED` | many workers claiming rows without blocking each other | postgresql.org/docs "SELECT … FOR UPDATE SKIP LOCKED" |
| Idempotency keys | safe client retries for create operations | Stripe API docs "Idempotent requests" |
| Audit logs | append-only records; why triggers enforce it | — |
| Dead-letter queues | where terminally failed jobs go and how to replay | — |
| Caching | cache-aside, TTLs, versioned keys vs invalidation | Redis docs "Caching patterns" |
| Metrics | counters, gauges, histograms; percentiles (p50/p95/p99) | prometheus.io/docs "Metric types" |
| Dashboards & alerts | RED method (Rate, Errors, Duration); USE method | grafana.com/docs |
| Load testing | open vs closed workloads, warm-up, steady state, ramp, the knee | grafana.com/docs/k6 |
| Fault injection / chaos | testing recovery on purpose | principlesofchaos.org |
| Load balancing | nginx upstreams; failover; why sockets reconnect | nginx docs "HTTP load balancing" |
| Runbooks & on-call | step-by-step guides for known failures | sre.google books (free online) |
| Security testing | authorization matrix testing, input fuzzing basics | OWASP ASVS |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S7-01 | Story | Transactional outbox and dispatcher | 5 | backend, reliability |
| S7-02 | Story | Idempotency keys for create commands | 5 | backend, frontend, reliability |
| S7-03 | Story | Audit log, dead-letter records, admin diagnostics | 5 | backend, reliability, security |
| S7-04 | Story | Redis caching with versioned keys and measurement | 3 | backend, performance |
| S7-05 | Task | Observability: metrics, dashboards, correlation through Celery | 5 | infra, observability |
| S7-06 | Task | HA profile and recovery harness with 4 fault scenarios | 8 | testing, reliability, realtime |
| S7-07 | Task | k6 WebSocket load test and ramp test | 5 | testing, performance, realtime |
| S7-08 | Task | Security test suite | 3 | testing, security |
| S7-09 | Task | Runbooks and incident drills #2 and #3 | 3 | process, reliability |
| | | **Total** | **42** | |

### Acceptance criteria

**S7-01 — Transactional outbox and dispatcher** (5 pts · spec: SPEC §2.5, §13.4)
- [ ] Break-it first: show a lost task when the process dies between commit and enqueue
- [ ] outbox_events written in domain transactions; dispatcher with SKIP LOCKED, backoff, attempts
- [ ] Email, image, embedding, notification push moved to outbox; consumers idempotent
- [ ] Test: kill dispatcher mid-batch → no lost or duplicated effects

**S7-02 — Idempotency keys for create commands** (5 pts · spec: SPEC §13.5)
- [ ] Decorator/middleware for POST /offers, /conversations, /listings, /conversations/{id}/messages
- [ ] Same key+body → stored response; different body → 422; in progress → 409
- [ ] Frontend generates a key per user action and reuses it on retry; cleanup job

**S7-03 — Audit log, dead-letter records, admin diagnostics** (5 pts · spec: SPEC §13.6, §7.2)
- [ ] audit_events append-only (trigger rejects UPDATE/DELETE, tested)
- [ ] Terminal Celery failures recorded in failed_jobs; visible in admin with retry action
- [ ] GET /admin/diagnostics: outbox backlog/age, failed jobs, embedding lag, sequence-gap check

**S7-04 — Redis caching with versioned keys and measurement** (3 pts · spec: SPEC §13.3)
- [ ] Listing detail cached by listing:{id}:v{version}; categories cached
- [ ] Before/after latency from a small HTTP load run saved to evidence/

**S7-05 — Observability: metrics, dashboards, correlation through Celery** (5 pts · spec: SPEC §14)
- [ ] Prometheus metrics for HTTP, sockets, search, Celery; compose profile obs with Grafana dashboard
- [ ] Correlation ID propagated into Celery task headers and logs

**S7-06 — HA profile and recovery harness with 4 fault scenarios** (8 pts · spec: SPEC §15.2)
- [ ] docker compose --profile ha runs 2 API containers behind nginx
- [ ] Harness scenarios: client drop + resend, API kill, Redis restart, 20% dropped broadcasts
- [ ] Assertions: exactly-once storage, no gaps, all clients converge, no rendered duplicates
- [ ] evidence/recovery/recovery_results.json + report

**S7-07 — k6 WebSocket load test and ramp test** (5 pts · spec: SPEC §15.1)
- [ ] 100 clients / 50 conversations, 2-min warm-up + 10-min steady; send→receive and send→ack
- [ ] Ramp to the knee (p95 > 500 ms or errors > 1%)
- [ ] evidence/chat_load/ JSON + report with environment declaration

**S7-08 — Security test suite** (3 pts · spec: SPEC §15)
- [ ] Cross-campus and non-participant access, object-key tampering, token and ticket reuse
- [ ] XSS strings rendered as text, oversized payloads, malformed frames

**S7-09 — Runbooks and incident drills #2 and #3** (3 pts · spec: SDLC §11, SPEC §14)
- [ ] Runbooks: Redis down, Gemini down, worker backlog, DB connections exhausted
- [ ] Two drills run blind from symptoms; postmortems written

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S7-01 outbox (break-it demo first) |
| 2 | S7-02 idempotency keys → S7-03 audit + dead-letter + diagnostics |
| 3 | S7-04 caching → S7-05 observability (Prometheus/Grafana) |
| 4 | S7-06 HA profile + recovery harness |
| 5 | S7-06 finish scenarios & evidence → S7-07 k6 load + ramp |
| 6 | S7-08 security suite → S7-09 runbooks + drills #2 and #3 |
| 7 | Buffer · demo · retro · `v0.7.0` · cloud design doc draft (S8-01) |

---

## Break-it exercises

1. **Dual-write loss (before outbox):** add a crash point right after commit and before `delay()`. Create a listing → no
   embedding ever happens. After the outbox: same crash → embedding still happens.
2. **Double publish:** crash the dispatcher after enqueue but before marking published. The task runs twice — prove the
   effect happens once.
3. **Retry storm:** a flaky network makes the frontend retry `POST /offers` 3 times. With idempotency keys: one offer, three
   identical responses.
4. **Tamper with history:** `UPDATE audit_events …` in psql — the trigger rejects it.
5. **Kill an API container** during the k6 run; watch reconnects in Grafana and zero loss in the harness.
6. **Find the knee:** run the ramp test and identify what saturates first (CPU, DB connections, Redis, event loop).
7. **Incident drills #2 and #3 (blind):** e.g., worker backlog from a stuck task; Redis memory full. Use dashboards and
   runbooks; write postmortems.

---

## Explain-back quiz

1. What is the dual-write problem, and how does the outbox solve it? Why must consumers still be idempotent?
2. How does `FOR UPDATE SKIP LOCKED` let multiple dispatchers work safely?
3. Compare idempotency keys with the chat `client_message_id`. Same idea, different place — explain.
4. Why are versioned cache keys simpler than explicit invalidation?
5. What is p95 latency and why is it more useful than the average?
6. How did you measure send→receive latency without synchronizing clocks?
7. Describe the four recovery scenarios and what each assertion proves.
8. What saturated first in your ramp test, and what would you change to push the knee further?
9. What is the RED method? Which panels on your dashboard map to it?
10. Summarize one postmortem from this week in four sentences.

---

## Sprint review demo script
Grafana dashboard live during a k6 run; kill an API container mid-run; show recovery results JSON (zero lost, zero gaps,
zero duplicates). Show the outbox crash demo before/after. Show the diagnostics endpoint.

## Exit criteria
- [ ] All Week 7 tickets Done; `v0.7.0` tagged
- [ ] `evidence/chat_load/` and `evidence/recovery/` complete with environment declarations
- [ ] Two postmortems + runbooks merged; quiz, journal, retro complete
