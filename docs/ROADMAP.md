# Campus Marketplace — 8-Week Roadmap

Eight one-week sprints over winter break. Full deliverables are kept; the only scope reduction is a lighter cloud
week (one AWS environment, no CloudFront/autoscaling). Expect **~50–60 hours per week** (about 8–9 hours a day,
6 days a week, plus a lighter 7th day for review, retro, and buffer).

## Timeline

| Week | Sprint goal | Epic | Points | Est. hours | Release | Key learning |
|---|---|---|---|---|---|---|
| 1 | Local stack, skeletons, CI, quality gates, Jira/GitHub workflow | E1 Foundations | 43 | ~52 | v0.1.0 | Git, Docker, Django, DRF, React, CI, clean-code principles |
| 2 | Register, verify, log in, reset, campus isolation | E2 Identity | 45 | ~55 | v0.2.0 | Auth, JWT, cookies, CSRF, rate limits |
| 3 | Listings with safe concurrent edits; browse and keyword search | E3 Listings | 45 | ~55 | v0.3.0 | State machines, constraints, indexes, full-text search |
| 4 | Images, offers with auto-close, notifications, blocks/reports | E4 Offers | 45 | ~55 | v0.4.0 | Object storage, presigned URLs, workers, transactions |
| 5 | Real-time chat with recovery; live notifications | E5 Chat | 46 | ~60 | v0.5.0 | WebSockets, Channels, ordering, delivery guarantees |
| 6 | Gemini assistant, hybrid search, 500-query evaluation | E6 AI search | 44 | ~60 | v0.6.0 | LLMs, embeddings, pgvector, RRF, evaluation |
| 7 | Outbox, idempotency, audit, caching, observability, load and recovery evidence | E7 Reliability | 42 | ~55 | v0.7.0 | Distributed-systems patterns, metrics, testing under failure |
| 8 | Terraform AWS deploy, CI/CD, teardown, v1.0 | E8 Cloud | 40 | ~55 | **v1.0.0** | AWS, networking, IAM, Terraform, deployment |
| | | **Total** | **350** | **~450** | | |

## Milestones

| End of week | Milestone |
|---|---|
| 2 | Users can sign up and log in securely |
| 4 | **Usable marketplace** (list, search by keyword, photos, offers) |
| 5 | **MVP complete**: real-time chat; every core user journey works locally |
| 6 | **AI search** with frozen evaluation evidence |
| 7 | **Evidence complete** for latency and zero-loss claims |
| 8 | **v1.0.0 on AWS**, reproducible from Terraform and CI |

## Dependencies (critical path)

```mermaid
flowchart LR
    W1[W1 Foundations] --> W2[W2 Identity]
    W2 --> W3[W3 Listings + keyword search]
    W3 --> W4[W4 Images + offers + notifications]
    W3 --> W6[W6 AI search]
    W4 --> W5[W5 Real-time chat]
    W5 --> W7[W7 Reliability + evidence]
    W6 --> W7
    W7 --> W8[W8 Cloud + v1.0]
```

- Week 6 depends only on Week 3, so the 10k-corpus generation (S6-07) can **start early** in a spare hour during
  Weeks 4–5 to reduce Week 6 risk.
- Design docs for Weeks 5, 6, and 8 can be drafted on the buffer day of the previous week.

## Suggested daily rhythm (8–9 hours)

| Block | Activity |
|---|---|
| Morning (3–4 h) | Standup (5 min) → primer → build slice 1 → walkthrough → PR review |
| Afternoon (3–4 h) | Primer → build slice 2 → walkthrough → break-it exercise |
| Late (1 h) | Explain-back questions, journal entry, Jira update, plan tomorrow |

## Schedule control (keeping full deliverables)

- **Mid-week check (day 4 standup):** compare completed points to the plan. If behind by more than ~8 points, use the
  options below, in this order, and record the decision in the standup log.
  1. Use the day-7 buffer for build work (move retro/demo to a shorter slot).
  2. Pull pre-work from the next week's buffer (design docs, corpus generation) to free up time later.
  3. Shorten primers for concepts you're already comfortable with (never skip walkthroughs or tests).
  4. As a last resort, carry an item to the next sprint *with a ticket and a reason*. Never drop it silently.
- **Never cut:** tests, acceptance criteria, walkthroughs, the evidence for resume claims.

## Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Beginner learning curve slower than estimated (Weeks 1–2) | High | Medium | Small slices; buffer days; Week 1 has the fewest points |
| WebSocket recovery logic is subtle (Week 5) | Medium | High | Design doc first; pure reducer with unit tests; REST history built before sockets |
| Gemini rate limits or cost slow corpus/embedding generation (Week 6) | Medium | High | Start corpus generation early; batch + checkpoint; template fallback; cache plan responses |
| 85% Hit@5 not reached | Medium | Medium | Tune on dev only; report the real number honestly; the baseline delta is still the story |
| Load test exposes a bottleneck late (Week 7) | Medium | Medium | Run a small smoke load test at the end of Week 5 |
| AWS cost overrun or a forgotten running resource (Week 8) | Medium | Medium | Budget alert first; destroy daily; session log |
| Domain/ACM/SES setup delays (Week 8) | Medium | Medium | Buy the domain and request SES sandbox verification early in Week 7 |
| Burnout over 8 intense weeks | Medium | High | Day 7 is lighter; retros check energy; honest re-planning beats heroics |

## Ceremonies per sprint
Planning (day 1), daily standup, mid-week refinement (day 4), review + demo + retro + release (day 7). See
`docs/process/SDLC.md`.
