# Start Here — Campus Marketplace plan bundle

This bundle is the complete plan for building **Campus Marketplace** in 8 weeks with Claude Code as your engineer and
teacher, run like a real product team (Jira project **CM**).

## What's inside

| Path | Purpose |
|---|---|
| `CLAUDE.md` | Rules Claude Code reads every session: teaching loop, team workflow, engineering rules, stop points |
| `docs/ENGINEERING_STANDARDS.md` | Clean-code principles, layering, design patterns by week, style, testing, automated quality gates |
| `docs/SPEC.md` | System design, the source of truth for behavior (revised from the original CampusLoop plan) |
| `docs/ROADMAP.md` | 8-week timeline, milestones, dependencies, risk register, schedule control |
| `docs/weeks/week-01.md … week-08.md` | Each sprint: goal, concept primers, tickets + acceptance criteria, daily build order, break-it exercises, quiz, demo script |
| `docs/process/claude-code-usage.md` | How to use Claude Code on the Pro plan without wasting usage: models per task, session hygiene, daily/weekly budgeting |
| `docs/process/SDLC.md` | How the "team" works: Jira, Git, PRs, reviews, CI, releases, ceremonies, incidents |
| `docs/process/templates/` | Design doc, ADR, postmortem, sprint planning, retro, standup templates |
| `.github/pull_request_template.md` | PR template used for every change |
| `docs/jira/backlog.csv` | 8 epics + 83 tickets (350 points) ready for Jira CSV import |
| `docs/jira/mapping.md` | Local ticket ID → Jira key table |
| `docs/learning/` | Learning journal and standup log |
| `docs/appendix/cloud-deep-dive.md` | Optional cloud modules after the break |

## Setup (about 1 hour, part of ticket S1-01)

1. **Create the GitHub repo** `campus-marketplace` (private is fine) and copy everything from this bundle into its root.
   Commit it to `main` as the one allowed direct commit: `docs: add project plan`.
2. **Jira backlog: already done.** Project CM has 8 epics (CM-1 to CM-8), 83 tickets (CM-9 to CM-91) with story points,
   labels and acceptance criteria, and sprints *CM Sprint 1–8* with goals and tickets assigned. `docs/jira/mapping.md`
   lists every local ID with its Jira key. (`docs/jira/backlog.csv` is kept only as a backup.)
3. **Install Claude Code** and open it in the repo folder.
4. **First prompt to Claude Code:**

   > Read docs/ROADMAP.md and docs/weeks/week-01.md. We're starting CM Sprint 1. Run sprint planning with me using
   > docs/process/templates/sprint-planning.md, then begin ticket S1-02 following the teaching loop. Stop after the
   > primer and wait for my questions.

## Every session after that

> Read the last entry in docs/learning/journal.md and ticket S?-?? in docs/weeks/week-0N.md.
> My standup: yesterday …, today …, blockers … Tell me where we are against the plan, recommend a model for this
> slice, then continue.

(`CLAUDE.md` loads automatically. Before using Claude Code daily, read `docs/process/claude-code-usage.md`: one
slice per session, `/clear` between slices, Sonnet by default, Opus only for hard slices.)

## Reviewing a big PR with a second opinion

Open a **separate** Claude Code session and say:

> You are a senior reviewer who did not write this code. Review PR #N against docs/SPEC.md and the ticket's acceptance
> criteria. Focus on correctness, security (authorization, campus scoping), tests, and transaction boundaries. Leave
> specific, line-level comments and a summary verdict.

## End of each week

Sprint review demo → retro (template) → tag the release → close the sprint in Jira → plan the next week.
