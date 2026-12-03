# OpenCode (agent for free models — multi-file work, finds its own way)

Part of the `offload` skill ([SKILL.md](SKILL.md)). Moved out of SKILL.md 2026-12-02 so it loads only when needed.

Gives the free OpenRouter models a Codex-like loop: it reads the repo, edits, runs the verify command, and iterates.
Use it for any free-model task beyond a single known file.

```bash
OC="$LOCALAPPDATA/Programs/ai.opencode.desktop/resources/opencode-cli.exe"   # desktop install; not on PATH
git worktree add <scratch>/oc-<task> <base>     # then cd there
OPENCODE_CONFIG="$(cygpath -w ~/.claude/skills/offload/opencode.json)" \
  timeout 1200 "$OC" run --standalone --format json -m <model> "$(cat <brief.md>)" < /dev/null > <scratchpad>/oc.jsonl 2> <scratchpad>/oc.err
```
- `~/.claude/skills/offload/opencode.json` is its sandbox: edits allowed, web denied, files outside the worktree denied, and the shell denied except common test commands plus `git diff/status/log`. Never run it without `OPENCODE_CONFIG` pointing there. Add the project's verify command to the `shell` allow list if it isn't covered.
- The permission key for shell is `shell` (v2.2). A `bash` key is silently ignored and leaves the shell open.
- Known limit: the allow rules are globs, so `npm test && <anything>` matches `npm test*`. The worktree and `external_directory: deny` bound the damage; review the diff.
- **Two traps, both handled inside `chain.py`:** (1) `opencode run` waits forever on an open stdin and prints nothing, so always give it `< /dev/null`. This, not rate limiting, caused most "silent hangs". (2) OpenCode takes its project root from `$PWD`, not the real working folder. Launched from another folder's shell it sandboxes to that folder and can edit sibling repos. Run it from a shell that has `cd`'d into the worktree, or with `PWD` unset.
- `--standalone` keeps it off the desktop app's background service. Always wrap in `timeout`: one pilot run hung silently with zero output.
- **OpenCode Zen free models** (`opencode/deepseek-v4.1-flash-free`, `opencode/nemotron-3.5-super-vl-free`, `opencode/flint-40b-free`, …) are built in: no config entry, no key. Separate quota from OpenRouter, so prefer them; DeepSeek V4.1 Flash is free here (paid on OpenRouter). List: `"$OC" models | grep ^opencode/`.
- **NVIDIA direct** (`nvidia/z-ai/glm-5.3-flash`, `nvidia/deepseek-ai/deepseek-v4.1-flash`, `nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b`, `nvidia/nvidia/nemotron-3-ultra-550b-a55b`, …): uses the NVIDIA key saved in OpenCode (no env var, no config entry), ~40 RPM, its own quota pool in `chain.py`. List: `"$OC" models | grep ^nvidia/`.
- **Read-only runs** (reviews, questions): add `--agent plan`. It denies edits.
- **Silent hangs = OpenRouter 429s** retried with backoff and no output (upstream shared pool, or the 1000/day free cap). Check: `python -I` over `~/.local/share/opencode/opencode.db`, table `session_message`, rows whose `data` has `"retry"`. Fix: switch to a Zen model, not config.
- Model IDs are the same strings as Aider's (`openrouter/cohere/north-mini-code:free` etc.). Every free OpenRouter ID in `chain.py`'s roster is declared under `provider.openrouter.models` in the config; add new ones there or OpenCode won't find them.
- It does not commit. Read the result from the JSONL: `tool_use` events (tool, status, input) and `step_finish` (tokens; one per model request). The `sessionID` field resumes it for a fix round: `run --session <id> ... "<follow-up>"`.
- Edits can fail to match on CRLF files; it then rewrites the whole file. Check `git diff` for line-ending churn.
- Costs ~8× the requests of Aider for a one-file edit (8 vs 1 in the pilot), which matters under free daily caps.
