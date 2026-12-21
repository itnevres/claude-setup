# Antigravity CLI (`agy`): Claude and Gemini on the user's Google AI Pro plan

Part of the `offload` skill ([SKILL.md](SKILL.md)). Added 2026-12-17. `chain.py` runs it as a lane; run it by hand
only for reviews, sweeps, or debugging the chain.

```bash
AGY="$LOCALAPPDATA/agy/bin/agy.exe"          # not on PATH in Claude's shells
cd <scratch worktree>                         # agy's workspace is the current folder
"$AGY" -p "$(cat brief.md)" --model <slug> --output-format json --mode accept-edits \
  --settings "$(cygpath -w ~/.claude/skills/offload/agy-settings.json)" --print-timeout 1200s \
  < /dev/null > <scratchpad>/agy.json
```

- **Models** (`"$AGY" models`): `claude-opus-5-5-{low,medium,high}`, `claude-sonnet-5-5-{low,medium,high}`,
  `gemini-4-neon-{low..xhigh}`, `gemini-4-carbon-{low,medium,high}`, `gemini-4-hydrogen-{low..xhigh}`, Orchestrator
  variants. Neon is the strongest Gemini 4 coder (Arena coding index #5; Carbon #7, Hydrogen #15). Hydrogen is the
  light, cheap one.
- **Newest Claude is picked automatically:** `chain.py` resolves `claude-opus-*-high` / `claude-sonnet-*-high` from
  `agy models` on every run. By hand: `python -I chain.py --agy-model <opus|sonnet>`. Gemini slugs are pinned.
- **Quota: two pools**, each with a 5-hour and a weekly limit: Gemini models, and "Claude and GPT models".
  Check with `"$AGY" usage --json` (`command.data.groups[].buckets[].remaining_fraction`). `chain.py` skips a pool
  under 2% until its `reset_time`. Turn AI-credit overages off in agy `/config` so a used-up pool stops instead of billing.
- **Permissions:** headless mode **ends the run at the first denied tool call** (`response` empty,
  `denied_actions` set). `agy-settings.json` allows test runners, read-only git and read-only file cmdlets
  (`Get-ChildItem`, `Get-Content`, `Select-String` …, chained only with `;` or `|`), and denies the web. On
  Windows, agy matches whole command lines, so rules are `command(regex:...)`. Add a project's verify command
  there if it isn't a listed runner. Never use `--dangerously-skip-permissions` (the auto-mode classifier refuses it).
- **Read-only runs** (reviews, questions): `--mode plan`.
- **Output:** one JSON line: `status` (`SUCCESS`/`ERROR`/...), `response`, `error`, `conversation_id`, `usage`,
  `denied_actions`. Resume a fix round with `--conversation <conversation_id>`.
- Smoke tests 2026-12-17 (tiny Python repo): Claude Opus 5.5 high and Gemini 4 Neon high both passed on the first hop.
  No real-task data yet: `chain.py --stats` decides the order.
