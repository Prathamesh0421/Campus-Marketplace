# Using Claude Code on the Pro plan — daily playbook

Pro has a **five-hour session limit** and a **weekly limit**, shared between Claude Code, the Claude apps, and IDE
extensions. The goal: spend usage on thinking and building, not on re-reading context, repeating explanations, or
long idle sessions.

Check where you stand any time with `/usage` (plan bars, what's consuming usage, and recommendations; press `f` to apply
the ones Claude Code can fix) and `/context` (what is filling the current context).

---

## 1. Pick the model and effort per task

On Pro, Claude Code's default model is Opus. It's the strongest, but it uses the most. Make **Sonnet your daily
default** and switch up only when the task deserves it.

One-time setup in `~/.claude/settings.json`:
```json
{ "model": "sonnet" }
```
Switch any time with `/model` and `/effort`.

| Task | Model | Effort |
|---|---|---|
| Concept primers, walkthroughs, quiz Q&A, explaining an error | Sonnet | low–medium |
| Routine slices: models, serializers, CRUD views, React pages, config, Dockerfiles, tests for clear rules | Sonnet | medium |
| Hard slices: design docs (Weeks 5, 6, 8), concurrency, chat send path and recovery, RRF and evaluation, tricky bugs, Terraform networking/IAM | **`opusplan`** (Opus plans, Sonnet executes) or Opus | medium; high for a stubborn bug |
| Mechanical work: renames, commit messages, standup draft from git log, formatting fixes | Haiku | low |
| Independent PR review (separate session) | Sonnet | medium |

Avoid `max` effort except for a genuinely stuck problem. It costs much more and can overthink.

---

## 2. Session hygiene (biggest savings)

Every message re-sends the whole conversation, so a long, stale session costs more on every turn.

1. **One slice = one session.** When a slice is merged: make sure the journal entry is written, `/rename` the session
   (e.g. `CM-35 state machine`), then `/clear`.
2. **Start each session small:**
   > Read the last entry in docs/learning/journal.md and ticket S3-04 in docs/weeks/week-03.md. Continue with the next slice.
3. **Don't leave a session idle for hours and then continue it.** After a long break the cache expires, and the next
   message reprocesses everything. Start fresh from the journal handoff instead.
4. **Mid-slice and the context is huge?** `/compact keep the ticket, decisions made, and failing tests`. Between
   slices, prefer `/clear` (free) over `/compact` (compaction itself is a large request).
5. **Stop wrong turns early:** press `Esc` as soon as it heads the wrong way; use `/rewind` (or double `Esc`) to go back.
6. **Use plan mode (Shift+Tab) for anything over ~1 hour,** so you approve the approach before tokens go into code.

---

## 3. Prompt habits

- **Be specific:** name the ticket, files, and acceptance criteria. "Add the If-Match check to `update_listing` in
  `apps/listings/services.py` per S3-03" costs far less than "work on listings".
- **Batch your questions:** collect 3–4 questions after a walkthrough and ask them in one message.
- **Give verification targets** (a failing test, an expected response) so it fixes things in one pass.
- **Run some commands yourself.** Running `make test` or `make lint` in your own terminal is good practice anyway.
  Paste only the failing part.
- **Read the linked docs for deep theory** (official tutorials in each week file) and use Claude for what the docs
  don't answer. You learn more and spend less.

---

## 4. Plan your day around the five-hour window

| Block | Use |
|---|---|
| Session window 1 (e.g. morning) | Hardest slice of the day while you're fresh (use `opusplan`/Opus if it's a hard one) |
| Gap / limit reached | Review the PR yourself, read docs, do break-it exercises by hand, write retro/standup, Jira grooming. These need no tokens |
| Session window 2 (afternoon) | Routine slices on Sonnet, tests, frontend pages |
| Evening | Quiz yourself from the week file, read the next primer's linked docs |

If you hit the session limit mid-response, Pro may let the current step finish once per week ("wrapping up"). Beyond
that, wait for the reset, or turn on usage credits in Settings → Usage if you choose to pay for extra.

---

## 5. Plan the week around the weekly limit

| Weeks | Expected usage | Strategy |
|---|---|---|
| 1–4 | Moderate | Mostly Sonnet. Save headroom |
| **5–6** (chat, AI search) | **Highest** | Use Opus/`opusplan` for design docs and the hardest slices; keep primers and UI work on Sonnet |
| 7 | Medium-high | Debugging load/recovery issues may need Opus; harness code on Sonnet |
| 8 | Medium | Opus for the cloud design doc and IAM/network debugging; Sonnet for writing Terraform modules |

Check `/usage` at standup on days 1 and 4. If you're past ~60% of the weekly limit by mid-week, shift remaining
routine slices to Sonnet at low/medium effort and do more reading and review by hand.

If you regularly hit limits in Weeks 5–7, the options are usage credits (pay as you go) or a one-month upgrade to Max
(5x Pro usage). Decide based on `/usage` data, not guesses.

---

## 6. Keep the setup lean

- `CLAUDE.md` loads every session. It tells Claude Code to read SPEC, standards, and week files **only in the parts it
  needs**. Keep it that way; move rarely used instructions into the docs it links to.
- Connectors from claude.ai (Jira, Google Drive, …) show up in Claude Code. Turn off the ones this project doesn't use in
  `/mcp`. Prefer CLI tools (`gh`, `aws`, `docker`) over MCP tools when both exist.
- Subagents and second sessions (e.g. the independent PR reviewer) use usage too. Use them for big PRs, not every PR.
- Run `/insights` at the end of a sprint for patterns in how you work and where usage went.
