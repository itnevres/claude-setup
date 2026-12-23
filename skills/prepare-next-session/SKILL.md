---
name: prepare-next-session
description: Use when the user says "prepare for next session", "prepare for new session", "prep the handoff", "wrap up the session", or asks for a prompt to start the next session with — and when the session-length rule says to stop and hand off. Sweeps stale claims out of the project's handoff doc and docs/, folds in what this session established, and writes a self-contained launch prompt for the next session in the response.
---

# Prepare for next session

A session ends when its context runs out, not at a tidy point. Anything not
written down is lost. Anything written down **wrongly** is worse: it survives
and misleads the next session.

**Project override:** if the repo has its own handoff or docs-maintenance
skill (look in `.claude/skills/` and any sub-project `.claude/skills/`, e.g.
`session-handoff`, `docs-maintenance`), read and follow it. It wins where it is
more specific. This skill is the fallback and fills in any gaps.

Do the steps in order. Step 1 catches the expensive mistakes, so don't skip it.

## 1. Stale-claim sweep (required)

- **Re-read every claim this session wrote**, especially explanations of
  failures. A diagnosis written mid-session and never re-tested reads like
  settled fact. Ask: was it confirmed later, or did it just stop being
  discussed? If later work contradicted it, fix it now. Don't leave the
  wrong version standing with the right answer further down.
- **Re-measure every number** before writing it: test pass counts, sizes,
  baselines, coverage, counts of anything. Trust live tool output over prose,
  including your own prose from earlier in this session.
- **Grep for claims that outlive their tooling**, such as "can't be tested",
  "needs manual", "not automated", "TODO", "blocked on", "temporary".
  Check each against the code as it is now.

## 2. Clean the handoff doc

Find it: `docs/HANDOFF.md`, `HANDOFF.md`, or whatever the project's CLAUDE.md
names. If there is none, create `docs/HANDOFF.md`.

It is a **router**, not a filing cabinet: current status, pointers outward,
next tasks, evergreen traps.

Remove:
- anything now false, or true only of an old build
- "next task" entries that already shipped
- narrative about what past sessions tried (a fixed bug's root cause goes to
  the project's resolved/changelog doc if it has one; otherwise drop it)
- detail another doc already owns. Point to it instead.

Keep sharp: status, traps that cost real time, and "do not undo this" items.
Every trap states its **tell**, the observation that separated it from the
wrong diagnosis.

## 3. Fold in this session

For each thing that landed: what it is, where it lives, what must not be
undone. One line plus a pointer beats a paragraph. Also record what was
**deliberately not done**, and why. Deferred and forgotten look the same
unless someone writes down which it was.

## 4. Sweep the rest of docs/

- **Update the plan index and status doc** (e.g. `docs/superpowers/plans/README.md`,
  `docs/superpowers/RESUME.md`): what merged, what is left, what comes next.
  Check against the merged PRs on the remote, not the local checkout.
- Fixed bugs leave open-bug lists. Finished plans move to an archive/history
  folder if the project has one. Decided questions drop the options that lost.
- Same plan in two files = two plans. Keep one home and point to it from the
  others.
- **Before deleting or renaming any doc**, grep its filename across the repo
  (code comments often cite docs by path). Fix references in the same commit.
  If a doc's fate is unclear, leave it and say so. A wrong deletion costs
  more than an unfinished cleanup.
- Skip generated docs and anything the project marks off-limits.

## 5. Commit

`git status` should be clean and the doc changes committed. If the project
gates commits on tests or lint, run that gate first. If there's no git repo,
say so and skip this step.

## 6. Write the next-session prompt: in the response, NOT in a file

Never create `next-session-prompt.md` or similar. A prompt is true for one
moment. As a file, it lingers and reads as current guidance after its task
has shipped. The handoff doc is the durable record.

Put it in a **fenced code block with no language tag**. A `bash` tag adds a
Run button, and this is a prompt, not a command.

**First line of the prompt, inside the fence:** the model and effort to run it
with, in this form, so the user sets them before pasting:

`Run with: <model>, effort <level>. Why: <one short reason>.`

Pick from the next task, not the last one:
- **Model:** Haiku for mechanical, fully specified work (sweeps, doc upkeep,
  1-2 file edits from a complete brief). Sonnet for routine multi-file
  implementation and bug fixes with a clear spec. Opus for architecture,
  design judgment, hard debugging, or work where a wrong answer is not caught
  automatically (concurrency, parsing, external boundaries). Fable only if the
  user has said to use it.
- **Effort:** `medium` is the user's default. `low` for mechanical work.
  `high` or `xhigh` for a hard design or a tangled bug. `max` only on request.
- Prefer the cheapest pair that fits. Name the trade in the reason when you
  chose lower than the task might want, e.g. "Sonnet, medium: spec is
  complete; go to Opus if the first test fails twice".
- Several tasks in one prompt: pick for the hardest, or say which to split off.

It must stand alone for a capable stranger with zero context:
- which docs and skills to read first (handoff doc, the plan)
- exactly what's next and why it's next
- current baselines, so a deviation reads as a finding
- the traps likely to be rediscovered, each with its tell
- what is explicitly **out of scope**
- the gate to run before committing

## Check before stopping

- every number in the handoff doc re-measured this session
- no "next task" that already shipped
- plan index and status doc match the merged PRs
- work committed (or no repo, and you said so)
- prompt is in the response, in an untagged fence, with no prompt file left behind
- the prompt's first line is the `Run with:` model and effort line
