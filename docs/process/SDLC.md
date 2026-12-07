# Software Development Lifecycle — Campus Marketplace

This project runs like a small product team. You (the human) play **product manager, tech lead, and reviewer**.
Claude Code plays **the engineer**. Everything below mirrors what you'd see in a real organization, scaled down to one
person and 8 one-week sprints.

---

## 1. Roles

| Role | Who | Responsibilities |
|---|---|---|
| Product manager | You | Owns the backlog and priorities, accepts or rejects finished work against acceptance criteria |
| Tech lead | You | Approves design docs and ADRs, decides trade-offs, protects code quality |
| Reviewer | You (+ optional second Claude session, + a friend if possible) | Reviews every PR before merge |
| Engineer | Claude Code | Implements tickets, writes tests, opens PRs, explains the work, responds to review |
| On-call | You | Handles simulated incidents in break-it exercises, writes postmortems |

---

## 2. Tools

| Tool | Used for |
|---|---|
| **Jira** (project **CM**, Scrum board) | Backlog, epics, stories, sprints, burndown |
| **GitHub** | Code, pull requests, Actions (CI/CD), Dependabot, releases |
| **GitHub for Jira** (free Atlassian app) | Shows branches, commits, PRs, and builds on Jira tickets when the key (e.g. `CM-23`) appears in their names |
| **Claude Code** | Engineer + teacher, guided by `CLAUDE.md` |
| `docs/` in the repo | Design docs, ADRs, runbooks, postmortems, learning journal |

---

## 3. Jira setup (Week 1, Sprint 1, ticket S1-01)

1. Project: **Campus Marketplace**, key **CM**, template **Scrum** (already created).
2. Board columns: **To Do → In Progress → In Review → Done**. (Add "In Review" if the template lacks it.)
3. Issue types used: **Epic** (one per week/theme), **Story** (user-visible behavior), **Task** (technical work),
   **Bug**, **Spike** (time-boxed research; use Task with label `spike` if Spike isn't available).
4. Fields: Story Points (Fibonacci 1, 2, 3, 5, 8), Labels (`backend`, `frontend`, `infra`, `testing`, `docs`,
   `learning`, `sprint-N`).
5. Create sprints **CM Sprint 1 … CM Sprint 8**, each one week.
6. Backlog: already created in CM (8 epics, 83 tickets, Sprints 1–8). For a fresh project you could instead import
   `docs/jira/backlog.csv` (Jira → Settings → System → External system import → CSV, or the project's "Import work
   items" option). Map columns: Summary, Issue Type, Description, Story Points, Labels, Epic Link/Parent.
7. After import, fill in `docs/jira/mapping.md` (local ID like `S3-04` → Jira key like `CM-37`). Claude Code reads it to
   name branches and commits.
8. Install **GitHub for Jira** and connect the repository.

### Ticket workflow

| Column | Enters when | Who moves it |
|---|---|---|
| To Do | Planned into the sprint | You (sprint planning) |
| In Progress | Claude starts the slice and creates the branch | You (Claude tells you) |
| In Review | PR opened and CI green | You |
| Done | PR merged, Definition of Done met, quiz done | You |

### Writing a good ticket
- **Summary:** verb + outcome ("Seller can change listing status with version check").
- **Description:** user story ("As a seller, I want… so that…") or technical goal.
- **Acceptance criteria:** testable bullet list (Given / When / Then is welcome).
- **Story points:** relative effort *including learning*. 1 = an hour, 8 = most of a day. Split anything bigger than 8.

---

## 4. Git workflow (GitHub Flow)

- `main` is always deployable and **protected**: PR required, CI must pass, linear history (squash merge), no force push.
- **One branch per ticket:** `<type>/<JIRA-KEY>-<slug>` — `feat/CM-35-listing-state-machine`.
- **Commits:** Conventional Commits with scope and key.
  ```
  feat(listings): add conditional status update with version check [CM-34]
  test(listings): cover stale version conflict [CM-34]
  fix(auth): clear refresh cookie on logout [CM-24]
  ```
  Types: `feat`, `fix`, `test`, `refactor`, `docs`, `chore`, `ci`, `infra`, `perf`.
- Small commits that each build and pass tests. Rebase on `main` before opening the PR if `main` moved.
- Delete the branch after merge.

### Branch protection settings (GitHub → Settings → Branches → `main`)
Require a pull request before merging · Require status checks to pass (`backend`, `frontend`, `contract`) · Require
branches to be up to date · Require linear history · Do not allow bypassing (even for admins — practice the discipline).

---

## 5. Pull requests and code review

### Opening a PR (Claude Code)
1. Push the branch; CI starts.
2. Open the PR with title `CM-35: Listing status state machine` and fill in every section of the PR template.
3. Wait for CI green, then tell you it's ready and which Jira ticket to move to **In Review**.

### Reviewing a PR (you)
Use this checklist. Leave comments on specific lines in GitHub, even if you just ask "why?".

- [ ] **Does it do what the ticket says?** Check each acceptance criterion against the code and tests.
- [ ] **Can I explain it?** If you can't explain a file, ask. That's a learning request and a review comment.
- [ ] **Tests:** happy path, validation, wrong user, cross-campus, edge cases. Would a bug here be caught?
- [ ] **Security:** server-side authorization, campus scoping, no secrets, no sensitive data in logs.
- [ ] **Data:** migrations safe? constraints present? transaction boundaries right?
- [ ] **Readability:** names, small functions, comments explain *why*.
- [ ] **Design:** layering, patterns, and abstractions follow `docs/ENGINEERING_STANDARDS.md` (use its §8 checklist).
- [ ] **Scope:** nothing unrelated sneaked in.
- [ ] **Docs:** SPEC/README/ADR updated if needed; OpenAPI client regenerated.

Review outcomes: **Approve**, **Comment**, or **Request changes**. Claude replies to each comment, pushes fix-up
commits, and re-requests review. You merge with **Squash and merge**.

### Independent review (optional, recommended for big PRs)
Open a **separate** Claude Code session that did not write the code and ask it to review the PR diff against
`docs/SPEC.md` and the ticket. Treat its comments like a teammate's, and decide which ones to accept.

---

## 6. Continuous integration

`.github/workflows/ci.yml` runs on every PR and on `main`:

| Job | Steps |
|---|---|
| `backend` | uv sync → ruff (lint+format check) → mypy → `manage.py check --deploy` (prod settings) → `makemigrations --check` → pytest with Postgres (pgvector) and Redis service containers → coverage report → `pip-audit` |
| `frontend` | npm ci → eslint → prettier --check → tsc → vitest → vite build → `npm audit --audit-level=high` |
| `contract` | generate OpenAPI schema → regenerate TS client → fail if `git diff` is non-empty |
| `docker` | build backend and web images (no push) → scan with a container scanner |
| `e2e` (from Week 3) | docker compose up → Playwright smoke suite |
| `terraform` (Week 8, path-filtered) | fmt -check → validate → tflint → security scan (e.g. tfsec/trivy config) |

Dependabot opens weekly PRs for pip, npm, GitHub Actions, and Docker. Triage them in sprint planning like any ticket.

---

## 7. Design docs and ADRs

| Artifact | When | Template |
|---|---|---|
| **Design doc** (a.k.a. RFC) | Before a big or risky feature: **Week 5 real-time**, **Week 6 AI search**, **Week 8 cloud** | `templates/design-doc.md` |
| **ADR** (Architecture Decision Record) | Any notable decision: tech stack, auth approach, socket model, embedding model, NAT vs no NAT… | `templates/adr.md` |

Process: Claude drafts → you review and comment → revise → you approve (status "Accepted") → build. Store design docs in
`docs/design/`, ADRs in `docs/adr/NNNN-title.md` (numbered, never deleted; superseded ADRs link to their replacement).

---

## 8. Environments

| Environment | Where | Purpose |
|---|---|---|
| Local | Docker Compose on your machine | Daily development and all tests |
| CI | GitHub Actions runners | Automated verification of every change |
| Local HA | Compose profile `ha` (2 API + nginx) | Recovery and failover tests |
| Cloud dev | AWS (Week 8), created/destroyed by Terraform | Real deployment, smoke tests, demo |

Configuration differs only through environment variables (12-factor). Same Docker image everywhere.

---

## 9. Releases

- End of every sprint: tag `v0.N.0` on `main` (Week 1 → `v0.1.0` … Week 7 → `v0.7.0`), Week 8 → **`v1.0.0`**.
- Changelog generated from Conventional Commits (e.g., `git-cliff` or a GitHub release with generated notes).
- Release notes: features, fixes, migrations, known issues, link to the sprint in Jira.
- Database migrations follow **expand → migrate → contract** once deployed to the cloud: add new columns/tables
  first, deploy code that handles both, backfill, then remove old fields in a later release.

---

## 10. Sprint ceremonies (1-week sprints)

| Ceremony | When | Time | Output |
|---|---|---|---|
| **Sprint planning** | Day 1 morning | 45 min | Sprint goal, committed tickets, capacity check (`templates/sprint-planning.md`) |
| **Daily standup** | Every working day | 5 min | 3 lines in `docs/learning/standup.md`: yesterday / today / blockers. Claude can draft from Git log |
| **Backlog refinement** | Mid-sprint | 30 min | Next sprint's tickets have clear acceptance criteria and estimates |
| **Sprint review / demo** | Last day | 30 min | Demo of working software (record a 2–3 min screen video for your portfolio); PM accepts/rejects tickets |
| **Retrospective** | Last day | 20 min | What went well / what didn't / one change (`templates/retro.md`) |
| **Release** | Last day | 15 min | Tag, changelog, Jira sprint closed |

Track the **burndown chart** in Jira. If you're behind by mid-week, re-plan honestly in standup: what moves, why.

---

## 11. Incidents and postmortems

Break-it exercises are run as **simulated incidents** at least once per week from Week 4:
1. "Page" yourself: describe the symptom only (e.g., "users report messages missing").
2. Investigate with logs, metrics, DB queries. Write down each step and timestamp.
3. Mitigate and fix.
4. Write a **blameless postmortem** (`templates/postmortem.md`) in `docs/postmortems/`: summary, impact, timeline,
   root cause, what went well, what went poorly, action items (as Jira tickets).
5. If a runbook would have helped, write it in `docs/runbooks/`.

---

## 12. Definition of Ready / Definition of Done

**Ready (before a ticket enters a sprint):** clear summary and description, testable acceptance criteria, estimate,
dependencies identified, spec section referenced.

**Done (ticket):** see `CLAUDE.md` Section 7.

**Done (sprint):** sprint goal met or explicitly re-planned, all merged work deployable from `main`, release tagged,
demo recorded, retro written, journal updated, quiz completed.
