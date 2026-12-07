# Week 5 — Conversations & Real-Time Chat (CM Sprint 5)

**Sprint goal:** Buyers and sellers chat in real time over one WebSocket per user; messages are durable, ordered, never
duplicated, and recovered automatically after any disconnect; notifications arrive live.

| | |
|---|---|
| Epic | E5 Conversations & real-time chat |
| Estimated effort | ~60 hours (46 points + heavier learning time) — the hardest week |
| Release at end | `v0.5.0` |
| Spec sections | §5.4, §5.5, §6.1, §6.4, §8.3, §10 |
| Gate | **Design doc S5-01 approved before S5-05 starts** |

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| HTTP vs WebSockets | request/response vs persistent two-way connection; the upgrade handshake | MDN "WebSockets API" |
| ASGI & Django Channels | consumers, scopes, the channel layer, groups | channels.readthedocs.io (tutorial) |
| Pub/sub with Redis | how `group_send` reaches sockets on other server processes | Channels "Channel layers" |
| Row locking | `SELECT … FOR UPDATE`; why it gives gap-free sequences | postgresql.org/docs "Explicit Locking" |
| Ordering & sequence numbers | per-conversation sequences, contiguous high-water mark, gap detection | — |
| Delivery guarantees | at-most-once, at-least-once, "exactly-once" (and why it's really dedupe) | — |
| Idempotent commands | client-generated IDs that survive retries | — |
| Socket auth | why we can't send an Authorization header; single-use tickets; Origin checks | OWASP WebSocket Security Cheat Sheet |
| Heartbeats & timeouts | detecting dead connections; load balancer idle timeouts | — |
| Reconnect strategy | exponential backoff with jitter; thundering herd | AWS Architecture Blog "Exponential backoff and jitter" |
| Optimistic UI | showing "sending…" before the server confirms | — |
| Reducers | pure state transitions, easy to unit test | react.dev "Extracting state logic into a reducer" |
| React context/providers | one shared socket for the whole app | react.dev "Passing data deeply with context" |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S5-01 | Task | Design doc: real-time messaging + ADR for per-user socket | 3 | docs, realtime |
| S5-02 | Story | Conversations: get-or-create, inbox, detail | 5 | backend |
| S5-03 | Story | Messages over REST with sequences and read cursors | 5 | backend, database |
| S5-04 | Task | Concurrency test: parallel sends produce gap-free sequences | 2 | testing, database |
| S5-05 | Story | WebSocket ticket auth and connection lifecycle | 5 | backend, realtime, security |
| S5-06 | Story | send_message over the socket with ack and fan-out | 5 | backend, realtime |
| S5-07 | Story | sync, read cursors, typing, and live notifications | 5 | backend, realtime |
| S5-08 | Story | Frontend realtime client (connection, recovery, dedupe) | 8 | frontend, realtime |
| S5-09 | Story | Frontend chat UI | 5 | frontend |
| S5-10 | Task | End-to-end chat test with reconnect | 3 | testing |
| | | **Total** | **46** | |

### Acceptance criteria

**S5-01 — Design doc: real-time messaging + ADR for per-user socket** (3 pts · spec: SPEC §10)
- [ ] Design doc covers protocol, send path, sync/gap logic, auth tickets, failure modes
- [ ] Human approves before S5-05 starts

**S5-02 — Conversations: get-or-create, inbox, detail** (5 pts · spec: SPEC §5.4)
- [ ] POST /conversations (buyer only) is get-or-create, unique (listing, buyer)
- [ ] GET /conversations with unread_count, last preview, ordered by last_message_at
- [ ] Non-participant or other campus → 404; read-only flag when blocked or listing deleted

**S5-03 — Messages over REST with sequences and read cursors** (5 pts · spec: SPEC §10.3, §5.4)
- [ ] Shared send_message service: row lock, sequence allocation, idempotent client_message_id, sender cursor advance
- [ ] POST /conversations/{id}/messages and GET history (after/before sequence)
- [ ] POST /conversations/{id}/read only moves forward and never past last_sequence

**S5-04 — Concurrency test: parallel sends produce gap-free sequences** (2 pts · spec: SPEC §15)
- [ ] 20 concurrent sends (threads or async) → sequences exactly 1..20, no duplicates
- [ ] Retrying the same client_message_id returns the original message

**S5-05 — WebSocket ticket auth and connection lifecycle** (5 pts · spec: SPEC §8.3, §10.1)
- [ ] POST /realtime/ticket stores hashed ticket in Redis (30 s)
- [ ] Consumer redeems with GETDEL, checks Origin, joins user.<id> group, sends hello
- [ ] Reused/expired ticket → close 4001; >5 sockets per user → 4008; ping/pong + idle timeout
- [ ] Tests with channels.testing WebsocketCommunicator

**S5-06 — send_message over the socket with ack and fan-out** (5 pts · spec: SPEC §10.2–10.3)
- [ ] Socket send uses the same service as REST; message_ack after commit
- [ ] message_created group_send to both participants' user groups (all tabs)
- [ ] Errors use the error frame with ref = client_message_id; rate limited

**S5-07 — sync, read cursors, typing, and live notifications** (5 pts · spec: SPEC §10.2, §5.5)
- [ ] sync returns messages_batch per conversation (≤ 200, truncated flag)
- [ ] read → read_updated to the other participant and own tabs
- [ ] typing relayed best-effort; notification_created pushed after commit for every notification

**S5-08 — Frontend realtime client (connection, recovery, dedupe)** (8 pts · spec: SPEC §10.4)
- [ ] RealtimeProvider: ticket fetch, connect, backoff with jitter, heartbeat, connection status indicator
- [ ] Pending-message queue keeps client_message_id across retries
- [ ] Pure reducer for per-conversation state with gap detection and dedupe, unit-tested
- [ ] Events update TanStack Query caches (inbox, messages, notifications)

**S5-09 — Frontend chat UI** (5 pts · spec: SPEC §5.4)
- [ ] Inbox with unread badges; conversation view with history paging and live messages
- [ ] Optimistic 'sending…' state; read cursor sent when visible; 'Message seller' button
- [ ] Live notification toasts; replace polling from S4-09

**S5-10 — End-to-end chat test with reconnect** (3 pts · spec: SPEC §15)
- [ ] Playwright: two browser contexts chat; one goes offline, the other sends, first reconnects and receives all in order
- [ ] Runs in CI

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S5-01 design doc + ADR (review & approve) → S5-02 conversations |
| 2 | S5-03 messages over REST (send service, history, read cursor) → S5-04 concurrency test |
| 3 | S5-05 ticket auth + consumer lifecycle → S5-06 send over socket + fan-out |
| 4 | S5-07 sync, read, typing, notification push |
| 5 | S5-08 frontend realtime client (reducer + tests first, then provider) |
| 6 | S5-09 chat UI → S5-10 e2e reconnect test |
| 7 | Buffer · demo · retro · `v0.5.0` · refine Week 6; draft S6-01 design doc |

---

## Break-it exercises

1. **Duplicate send:** send the same `client_message_id` three times (socket and REST). *Predict:* how many rows? What does
   each response contain?
2. **Concurrent senders:** both users send 50 messages at once. Check sequences 1..100 with SQL (`window` query for gaps).
3. **Offline recipient:** close the recipient tab, send 10 messages, reopen. They arrive in order via `sync`.
4. **Dropped broadcast:** enable the test-only fault flag that drops 50% of `group_send` calls. The client detects
   gaps and recovers. Watch the browser console.
5. **Ticket replay:** reuse a ticket for a second connection → 4001. Wait 31 s with a new ticket → 4001.
6. **Redis restart mid-chat:** `docker compose restart redis`. Sockets drop, reconnect, `sync` fills the gap. Nothing
   lost — prove it with SQL.
7. **Slow network:** use browser DevTools throttling/offline mode while sending; watch pending messages resend with the
   same IDs.

---

## Explain-back quiz

1. Why one socket per user instead of one per conversation? What does that enable?
2. Walk through sending a message: frame → consumer → service → lock → insert → commit → ack → fan-out.
3. Why must the ack be sent only after the commit?
4. What does "zero message loss" mean precisely, and what does it *not* claim?
5. How does the client detect a gap, and what does it do?
6. Explain how joining the group *before* `sync` prevents a message from being missed during reconnect.
7. Why is a ticket safer than putting the JWT in the WebSocket URL?
8. What happens if the server crashes after commit but before sending the ack? How does the client end up consistent?
9. Why do we use exponential backoff *with jitter* for reconnects?
10. How is the unread count computed, and why does sending a message advance your own read cursor?

---

## Sprint review demo script
Two browsers side by side: chat live, typing indicator, unread badges. Turn one offline, send messages, bring it back —
all appear in order. Make an offer and watch the notification toast arrive instantly. Show the SQL gap check returning
zero rows.

## Exit criteria
- [ ] All Week 5 tickets Done; `v0.5.0` tagged; design doc + ADR merged
- [ ] Quiz, journal, retro complete
