# <LOCAL-ID> — <ticket summary> (Jira CM-__)

> Study note for revision. The short handoff lives in `docs/learning/journal.md`; this file is the long version.
> Line numbers refer to the code as merged in this slice's PR.
> Example of a finished note: `docs/learning/slices/S1-05-drf-errors-logging.md`.

## 1. What we built and why
<!-- 2–4 sentences on the problem, then a table: Need | What we built | SPEC section.
     List new libraries and their pinned versions (and confirm they are in ADR 0001). -->

| Need | What we built | SPEC |
|---|---|---|
| | | |

## 2. Concepts
<!-- One block per concept this slice needed. Define every new term. -->

### <Concept>
- **Analogy:**
- **Real explanation:**
- **In our code:** <!-- file + function names -->

## 3. File by file
<!-- One block per new or changed file, from least dependent to most dependent. -->

### `<path/to/file.py>`
- **Problem:** <!-- what problem does it solve? -->
- **Caller:** <!-- who calls it? -->
- **In → out:**
- **Without it:** <!-- what breaks? -->
- **Key lines:** <!-- line ranges + one sentence each -->
- **Design note:** <!-- principle or pattern, one alternative, when it would be overkill -->

## 4. One request traced end to end
<!-- A real command (curl, browser action, management command) and an ASCII diagram naming the actual functions. -->

```
<command>
 │
 ▼
...
```

## 5. Break-it results

| Exercise | Prediction (human) | What happened | Why |
|---|---|---|---|
| | | | |

<!-- Record any bug found by running the real system, and the regression test that now covers it. -->

## 6. Explain-back
<!-- If answered in session: the human's answer + corrections. If skipped: short model answers.
     Quote the quiz number from docs/weeks/week-NN.md where relevant. -->

**Q1. <question>**
<answer>

## 7. Interview questions to practise
- "<question>" → <one-line answer outline>

## 8. Gotchas, decisions and open questions
- **Gotcha:**
- **Decision:** <!-- link ADRs -->
- **Open:**

## 9. Glossary

| Term | Meaning |
|---|---|
| | |
