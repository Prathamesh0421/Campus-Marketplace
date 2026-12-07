# Week 2 — Identity & Campus Accounts (CM Sprint 2)

**Sprint goal:** A student can register with a university email, verify it, log in, stay logged in safely across page
reloads, reset a forgotten password, and only ever see people from their own campus.

| | |
|---|---|
| Epic | E2 Identity & campus accounts |
| Estimated effort | ~55 hours (45 points + learning time) |
| Release at end | `v0.2.0` |
| Spec sections | §5.1, §6.1, §7.2 (Auth), §8 |

---

## Concept primers

| Concept | What you should be able to explain | Read more |
|---|---|---|
| Authentication vs authorization | who you are vs what you may do | OWASP Authentication Cheat Sheet |
| Password hashing | why hash (not encrypt); salts; why Argon2 is slow on purpose | OWASP Password Storage Cheat Sheet |
| One-time tokens | random tokens, storing only a hash, expiry, single use | — |
| JWT | header.payload.signature; what's signed vs encrypted; why access tokens are short-lived | jwt.io/introduction |
| Access + refresh pattern | why two tokens; rotation; reuse detection as theft signal | Auth0 "Refresh token rotation" article |
| Where to store tokens | localStorage vs memory vs HttpOnly cookies; XSS vs CSRF trade-off | OWASP HTML5 Security / CSRF Cheat Sheets |
| CSRF and SameSite | why cookie-authenticated endpoints need CSRF tokens | Django CSRF docs |
| Same-origin & CORS | why the Vite proxy avoids CORS entirely | MDN "CORS" |
| User enumeration | why register/reset always return 202 | OWASP Forgot Password Cheat Sheet |
| Rate limiting | fixed vs sliding window counters in Redis | Redis docs: rate limiting patterns |
| Multi-tenancy (campus isolation) | scoping every query; why 404 instead of 403 for private resources | — |
| React forms | controlled inputs, React Hook Form, Zod schemas | react-hook-form.com, zod.dev |
| Client auth state | context, protected routes, single-flight refresh | TanStack Query docs (auth patterns) |
| E2E testing | Playwright browser contexts, waiting, reading email from Mailpit's API | playwright.dev |

---

## Tickets

| ID | Type | Summary | Pts | Labels |
|---|---|---|---|---|
| S2-01 | Story | Campuses and email-domain allowlist | 3 | backend |
| S2-02 | Story | Register with a university email | 5 | backend |
| S2-03 | Story | Verify email and resend verification | 3 | backend |
| S2-04 | Story | Login, rotating refresh cookie, logout, CSRF | 8 | backend, security |
| S2-05 | Story | Refresh-token reuse detection | 3 | backend, security |
| S2-06 | Story | Password reset request and confirm | 3 | backend |
| S2-07 | Story | Current user, profile update, public profile | 3 | backend |
| S2-08 | Task | Redis rate-limiting helper applied to auth endpoints | 3 | backend, security |
| S2-09 | Story | Frontend authentication flows | 8 | frontend |
| S2-10 | Task | Permission helpers and campus-scoped querysets | 3 | backend, security |
| S2-11 | Task | Playwright setup and auth end-to-end test | 3 | testing, frontend |
| | | **Total** | **45** | |

### Acceptance criteria

**S2-01 — Campuses and email-domain allowlist** (3 pts · spec: SPEC §5.1, §6.1)
- [ ] Campus and CampusEmailDomain models, admin, and seed (Demo University / demo.edu + eval campus)
- [ ] Domain lookup is case-insensitive; subdomains are not implicitly allowed
- [ ] Tests for known/unknown domains

**S2-02 — Register with a university email** (5 pts · spec: SPEC §8.1, §7.2)
- [ ] POST /auth/register validates domain, password, display_name; Argon2 hashing
- [ ] Creates unverified user with campus; stores only SHA-256 of a 32-byte token (24 h)
- [ ] Verification email sent via Celery after commit; visible in Mailpit
- [ ] Always returns 202 with the same message, even if the email exists (tested)

**S2-03 — Verify email and resend verification** (3 pts · spec: SPEC §8.1)
- [ ] POST /auth/verify-email marks token used, sets verified_at, logs the user in
- [ ] Expired, used, or unknown tokens → 400 with stable code
- [ ] Resend is throttled and always returns 202

**S2-04 — Login, rotating refresh cookie, logout, CSRF** (8 pts · spec: SPEC §8.2)
- [ ] POST /auth/login returns 10-min access JWT and sets HttpOnly Secure SameSite=Lax refresh cookie scoped to /api/v1/auth/
- [ ] Unverified users get 403 EMAIL_NOT_VERIFIED
- [ ] POST /auth/refresh rotates and blacklists the old token; requires CSRF header
- [ ] POST /auth/logout blacklists and clears the cookie
- [ ] Tests cover wrong password, missing CSRF, expired access token

**S2-05 — Refresh-token reuse detection** (3 pts · spec: SPEC §8.2)
- [ ] Presenting a rotated (blacklisted) refresh token revokes all of the user's refresh tokens
- [ ] Event is logged (audit table arrives Week 7)
- [ ] Test simulates a stolen token being replayed

**S2-06 — Password reset request and confirm** (3 pts · spec: SPEC §7.2)
- [ ] Request always 202; email sent only if account exists
- [ ] Confirm validates 1-hour token, sets password, revokes all refresh tokens
- [ ] Token is single-use (tested)

**S2-07 — Current user, profile update, public profile** (3 pts · spec: SPEC §7.2)
- [ ] GET /auth/me, PATCH /me/profile (display_name, email_notifications)
- [ ] GET /users/{id} returns public fields only; other campus → 404 (tested)

**S2-08 — Redis rate-limiting helper applied to auth endpoints** (3 pts · spec: SPEC §8.5)
- [ ] Reusable limiter (fixed or sliding window) keyed by scope
- [ ] Login, register, resend, reset limits per SPEC; 429 with Retry-After and error envelope
- [ ] Limits configurable via settings; tests use small limits

**S2-09 — Frontend authentication flows** (8 pts · spec: SPEC §8.2)
- [ ] Register, verify-email, login, forgot-password, reset-password pages with React Hook Form + Zod
- [ ] Access token kept in memory; app boot calls /auth/refresh
- [ ] Fetch wrapper refreshes once on 401 (single-flight) and retries
- [ ] Protected routes redirect to /login; errors shown from the envelope
- [ ] Component tests with MSW

**S2-10 — Permission helpers and campus-scoped querysets** (3 pts · spec: SPEC §5.1, §8.4)
- [ ] IsVerified permission and campus-scoped manager/queryset helpers
- [ ] Shared test helpers for 'wrong user' and 'other campus' cases
- [ ] Human can explain 403 vs 404 choice

**S2-11 — Playwright setup and auth end-to-end test** (3 pts · spec: SPEC §15)
- [ ] Playwright configured; e2e registers, reads the link from Mailpit API, verifies, logs out, logs in
- [ ] e2e job added to CI (runs on main and PRs touching frontend/auth)

---

## Build order (slices)

| Day | Slices |
|---|---|
| 1 | S2-01 campuses/domains → S2-10 permission helpers & campus-scoped querysets |
| 2 | S2-02 register (token hashing, email via Celery → Mailpit) → S2-03 verify + resend |
| 3 | S2-04 login, refresh cookie rotation, logout, CSRF (big slice: split into login → refresh → logout) |
| 4 | S2-05 reuse detection → S2-06 password reset → S2-07 me/profile → S2-08 rate limiting |
| 5 | S2-09 frontend auth (pages, in-memory token, single-flight refresh, protected routes) |
| 6 | S2-09 finish + component tests → S2-11 Playwright auth e2e |
| 7 | Buffer · demo · retro · `v0.2.0` · refine Week 3 |

---

## Break-it exercises

1. **Token theft simulation:** copy a refresh cookie, refresh normally in the browser, then replay the old cookie with
   curl. *Predict:* what happens to the browser session? (All sessions revoked.)
2. **CSRF:** call `/auth/refresh` with the cookie but without `X-CSRFToken`. Observe 403. Explain what attack this stops.
3. **Enumeration:** register an existing email and a new one; compare responses and timing. Are they identical?
4. **Brute force:** script 15 wrong logins. Observe 429 + `Retry-After`. Restart Redis — what happens to the counters,
   and why is that acceptable?
5. **Cross-campus peek:** create a user at a second campus and request the first user's profile. Expect 404.
6. **XSS thought experiment:** if an attacker could run JS on our page, what could they steal if the access token were in
   localStorage vs memory? What can they still do in both cases?

---

## Explain-back quiz

1. Why do we store only a hash of the verification token in the database?
2. Walk through login → access token expires → automatic refresh → retry, naming the files involved.
3. Why is the refresh token in an HttpOnly cookie but the access token in memory?
4. What is refresh-token rotation and how does reuse detection catch a stolen token?
5. Why does this app need CSRF protection on `/auth/refresh` but not on `POST /listings`?
6. Why do register and password-reset always return 202?
7. Why do private resources from another campus return 404 rather than 403?
8. What is the "single-flight" refresh problem and how does the frontend solve it?
9. How does Argon2 make offline password cracking slower?
10. How does the Playwright test get the verification link?

---

## Sprint review demo script
Register with `@demo.edu` → email in Mailpit → verify → reload page (still logged in) → log out → forgot password →
reset → log in. Show a 429 on repeated bad logins. Show cross-campus 404 with curl.

## Exit criteria
- [ ] All Week 2 tickets Done; `v0.2.0` tagged; auth e2e green in CI
- [ ] Quiz, journal, retro complete
