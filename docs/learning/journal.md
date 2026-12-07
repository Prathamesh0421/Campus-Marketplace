# Learning Journal — Campus Marketplace

Claude appends a short entry after every slice; you add your own notes and questions underneath.
Newest entries at the top.

---

<!-- Entry template
## YYYY-MM-DD — S?-?? <ticket summary> (Jira CM-__)
**Built:** what exists now that didn't before
**Concepts:** the 2–4 ideas this slice taught
**Request path:** e.g. browser → /api/v1/listings → ListingViewSet.create → listings.services.create_listing → DB
**Gotchas:** surprises, mistakes, debugging lessons
**My notes:** (human)
**Open questions:** (human)
-->

## 2026-12-07 — S1-01 + S1-02 Jira/GitHub setup and tooling primer (Jira CM-9, CM-10)
**Built:** Local git repo linked to github.com/Prathamesh0421/Campus-Marketplace (made public). `.gitignore` added before the first commit.
`main` protected (PR required, linear history, no force push, no admin bypass, squash-only merge, auto-delete branch).
Sprint 1 plan in `docs/process/sprint-plans/sprint-01.md` (43 pts, ~52 h). Practice PR #1 fixed example ticket keys (CM-23 → CM-35/34/24) and merged.
GitHub for Jira connected and CM-9 shows the branch/PR; board has the 4 columns.
**Tools recorded:** git 2.52.0, gh 2.96.0, uv 0.11.21, Python 3.14.2, Node v26.5.0 / npm 11.17.0, Docker 29.1.2 / Compose v2.40.3, GNU Make 3.81.
**Concepts:** commit vs push; branch vs PR; squash merge changes the commit ID; image vs container, volume, port mapping; lock files (`uv.lock`, `package-lock.json`); server-side branch protection.
**Request path:** n/a (no application code yet). Workflow path: branch → commit → push → PR → CI (later) → squash merge → protected `main`.
**Five commands used:**
- `git init -b main` — create a repo with `main` as first branch
- `git add -A` — stage all changes for the next commit
- `git commit -m "…"` — save a local snapshot
- `git remote add origin <url>` + `git push -u origin main` — link GitHub and upload, remember the upstream
- `gh pr create` — open a pull request from the terminal
**Gotchas:** Branch protection returns 403 on a free-plan *private* repo (public repo or Pro needed). Python 3.14 is new: check library support and pin the Python version in ADR 0001; verify Node v26 is the current LTS line. Apple's make is 3.81 (old): keep the Makefile simple.
**Handoff / next:** S1-02 explain-back not done yet (3 questions: commit vs push; image vs container; why a DB container needs a volume). Next slice: **S1-03 (CM-11) Docker Compose stack** (Postgres+pgvector, Redis, MinIO + bucket init, Mailpit, Makefile, `.env.example`). Recommended model: Sonnet. Required status checks on `main` are added in S1-09 once CI exists.
**My notes:** (human)
**Open questions:** (human)
