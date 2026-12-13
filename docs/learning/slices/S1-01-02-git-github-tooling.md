# S1-01 + S1-02 — Jira/GitHub setup and tooling primer (Jira CM-9, CM-10)

> Study note for revision (backfilled under CM-92 from the 2026-12-07 journal entry). These two slices had no
> application code. They set up the *workflow* every later slice uses, so this note explains the workflow and tools
> rather than files.

## 1. What we built and why

| Need | What we built |
|---|---|
| A place to plan and track work | Jira project **CM**: board with 4 columns (To Do → In Progress → In Review → Done), 8 sprints, epics, tickets (`docs/jira/mapping.md`) |
| A shared, backed-up copy of the code | GitHub repo `Prathamesh0421/Campus-Marketplace` (public), linked to the local git repo |
| Nobody (including us) can break `main` by accident | **Branch protection** on `main`: PR required, linear history, no force push, no admin bypass, squash-merge only, branches auto-deleted after merge |
| Jira shows code activity | **GitHub for Jira** app: a branch/commit/PR that contains `CM-9` appears on ticket CM-9 |
| A practice run of the whole loop | PR #1 fixed example ticket keys in the docs (branch → commit → push → PR → squash merge) |
| Known tool versions | git 2.52.0, gh 2.96.0, uv 0.11.21, Python 3.14.2, Node v26.5.0 / npm 11.17.0, Docker 29.1.2 / Compose v2.40.3, GNU Make 3.81 |

The sprint plan is in `docs/process/sprint-plans/sprint-01.md` (43 points, about 52 hours).

## 2. Concepts

### Git: working tree, staging, commit
- **Analogy:** writing a book. The *working tree* is your desk, covered in drafts. *Staging* (`git add`) is choosing
  which pages go in the next envelope. A *commit* is sealing the envelope and filing it with a label and date.
- **Real explanation:** a commit is a saved snapshot of the staged files with a message, an author and a pointer to
  the previous commit. It exists **only on your machine** until you push.
- **In our workflow:** commit messages follow Conventional Commits with the Jira key:
  `feat(api): map 405 to METHOD_NOT_ALLOWED [CM-13]`.

### Commit vs push
- **Commit** = save a snapshot locally. **Push** = upload your new commits to GitHub (`origin`).
- `git push -u origin <branch>`: `-u` remembers the upstream, so later a plain `git push` knows where to go.

### Branch vs pull request (PR)
- **Branch:** a movable label pointing at a line of commits, so you can work without touching `main`.
  Our naming rule is `<type>/<JIRA-KEY>-<slug>`, e.g. `feat/CM-13-drf-envelope-logging`.
- **Pull request:** a GitHub page that says "please merge this branch into `main`". It holds the diff, the review
  comments, CI results (from S1-09) and the description from `.github/pull_request_template.md`.

### Squash merge
- All commits on the branch are combined into **one new commit** on `main`. The history stays one commit per
  ticket and readable.
- **Gotcha:** the squashed commit has a **new commit ID** (hash). Your local branch's commits are not on `main`, so
  after merging you `git switch main && git pull` and delete the old branch. Don't keep working on it.

### Branch protection (server-side rules)
- Rules enforced by GitHub itself, not by habit. Even an admin cannot push to `main` directly or force-push.
- **Linear history** means no merge commits: `main` reads as a straight line.
- **Gotcha:** on GitHub's free plan, branch protection on a *private* repo returns HTTP 403. That's why the repo is
  public.

### Docker: image, container, volume, port mapping
- **Image:** a read-only template (an OS plus installed software), like a recipe or a class in Python.
- **Container:** a running instance of an image, like a cooked dish or an object created from a class. You can run
  many containers from one image, and deleting a container deletes its internal writable layer.
- **Volume:** storage that lives **outside** the container's writable layer, so data survives deleting or
  recreating the container. Databases need one.
- **Port mapping** `127.0.0.1:5432:5432`: traffic to port 5432 on your Mac is forwarded to port 5432 inside the
  container.

### Lock files
- `uv.lock` (Python) and later `package-lock.json` (Node) record the **exact** version of every dependency, including
  dependencies of dependencies. Everyone, CI and the Docker image install identical versions. `pyproject.toml` says
  "Django 5.2.x is fine"; `uv.lock` says "exactly 5.2.20".

### Jira workflow
- A **ticket** (Story/Task) has an ID like CM-13, points, a sprint and a status. An **epic** groups tickets.
- **Story points** estimate relative size/complexity, not hours (week-01 quiz #10).
- The human moves tickets; Claude says when.

## 3. File by file
No application code. The files these slices touched:

| File | Purpose |
|---|---|
| `.gitignore` | Added **before the first commit** so `.env`, `.venv/`, `__pycache__/`, `node_modules/` never enter history (CLAUDE.md rule 8: secrets never in Git) |
| `docs/process/sprint-plans/sprint-01.md` | Sprint 1 goal, scope, capacity |
| `docs/jira/mapping.md` | Local ID (S1-05) → Jira key (CM-13) table |
| `.github/pull_request_template.md` | Sections every PR must fill |

## 4. The workflow traced end to end

```
Jira: move CM-xx to In Progress
 │
 ▼
git switch main && git pull                 ← start from the latest main
git switch -c feat/CM-xx-short-slug         ← one ticket = one branch
 │   edit files...
 ▼
git add <files>  →  git commit -m "feat(scope): ... [CM-xx]"     (local only)
 │
 ▼
git push -u origin feat/CM-xx-short-slug    ← now on GitHub; GitHub for Jira links it to CM-xx
 │
 ▼
gh pr create  (title "CM-xx: ...", template filled)  → Jira: In Review
 │   CI runs (from S1-09) · human reviews · follow-up commits (no force-push)
 ▼
Human squash-merges → one commit on protected main → branch auto-deleted → Jira: Done
 │
 ▼
git switch main && git pull                 ← local main gets the squashed commit (new ID)
```

## 5. Break-it results
No break-it exercise was run for these slices. The real-world "break" that happened: branch protection returned 403
on the private repo, which was fixed by making the repo public.

## 6. Explain-back
In session (S1-03 start): Q1 and Q2 answered correctly. Q3 was right on *what*, missing *why*. Model answers for
revision:

**Q1. Commit vs push?**
A commit saves a snapshot of staged changes in your local repository. A push uploads commits that GitHub doesn't
have yet to the remote. Until you push, nobody else (and no CI) can see your commits, and a lost laptop loses them.

**Q2 (quiz #1, first half). Image vs container?**
An image is a read-only template: a filesystem plus default command, built once. A container is a running (or
stopped) instance of an image, with its own thin writable layer on top. Many containers can run from one image.
Deleting a container deletes its writable layer, not the image.

**Q3. Why does a database container need a volume?**
*What:* a volume stores the data outside the container. *Why:* the container's writable layer is deleted whenever the
container is removed or recreated, e.g. by `docker compose down` or changing the image. Without a volume, every
listing and message would vanish. Redis gets **no** volume on purpose, because it only holds rebuildable data
(CLAUDE.md rule 1).

**Q4 (quiz #10). What is a story point, and why points instead of hours?**
A relative measure of size, complexity and uncertainty ("this is about twice as big as that"). People are bad at
predicting hours but decent at comparing tasks. Velocity (points finished per sprint) then turns points into a
forecast from real data.

## 7. Interview questions to practise
- "Walk me through your Git workflow." → feature branch per ticket, Conventional Commits with ticket key, PR with
  template, CI, review, squash merge into protected main.
- "Why squash merge?" → one commit per change on main, easy to revert, readable history. The cost: branch commit
  IDs change.
- "What does branch protection prevent?" → direct pushes, force-pushes, unreviewed or unchecked merges, even by
  admins.
- "Why commit lock files?" → reproducible installs everywhere: dev, CI and production images.

## 8. Gotchas, decisions and open questions
- **Gotcha:** branch protection needs a public repo (or a paid plan) → the repo is public.
- **Gotcha:** Apple ships GNU Make 3.81 (very old) → keep the Makefile simple.
- **Decision:** Python 3.14 pinned (`>=3.14,<3.15`). It's new, so library support is checked as each library is
  added (ADR 0001).
- **Follow-up:** required status checks on `main` are added in S1-09, once CI exists.

## 9. Glossary

| Term | Meaning |
|---|---|
| branch | A movable label for a line of commits |
| branch protection | Server-side GitHub rules on a branch (e.g. PR required, no force push) |
| commit | A saved snapshot of staged changes, local until pushed |
| Conventional Commits | Message format `type(scope): summary`, e.g. `feat(api): ...` |
| container | A running instance of an image |
| epic | A Jira item grouping related tickets |
| image | A read-only template a container starts from |
| lock file | Exact pinned versions of all dependencies (`uv.lock`) |
| `origin` | The default name for the remote GitHub repository |
| port mapping | Forwarding host `IP:port` to a container port |
| pull request (PR) | A request to merge a branch, with review and checks |
| squash merge | Combine a branch's commits into one new commit on the target |
| staging area | Changes selected (`git add`) for the next commit |
| volume | Docker-managed storage that outlives containers |
