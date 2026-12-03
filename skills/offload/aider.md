# Aider (manual use only; not in the chain)

Part of the `offload` skill ([SKILL.md](SKILL.md)). Moved out of SKILL.md 2026-12-02 so it loads only when needed.

Not in the chain: both Opus-tier Aider hops in the ledgers failed (empty files, token limit, a
write to a nested path). Use it by hand only for a one- or two-file edit you already know, where nothing has to be
run or explored: 1 request vs ~8 for OpenCode.

Bounded like Codex: run it in a scratch worktree (never the main checkout), and turn off everything except editing the
listed files. Aider has no OS sandbox, so these flags are its sandbox; never drop them.

```bash
git worktree add <scratch>/aider-<task> <base>     # then cd there; link node_modules only if you will run tests there
timeout 1200 aider --model <model> --yes-always --no-git --no-suggest-shell-commands --no-detect-urls \
  --no-auto-lint --no-auto-test --no-check-update --no-analytics --no-show-model-warnings \
  --message-file <brief.md> <file ...>
```
- `--no-git`: Aider's GitPython fails on a linked worktree (`BadObject`, 2026-10-27); diff with plain `git` instead.
- `--no-suggest-shell-commands` + `--no-detect-urls` + `--no-auto-lint/test`: with `--yes-always` it may only edit the listed files; it runs no command and fetches no URL.
- Bring the result back with `git -C <worktree> diff <base> | git apply` in the main checkout (or verify in the worktree), then remove the worktree.
Models: `gemini/gemini-flash-latest`, or any `openrouter/...:free` ID from `chain.py`'s roster.
- Edits only the files listed; run from the repo root. Each file listed is sent to the provider.
- `--no-auto-commits` saves a request (free tiers rate-limit, 429s are common); review with `git diff`, revert with `git checkout -- <file>`.
- Only when the user wants edits handed off. Small, well-specified tasks; verify (tests/diff) before reporting done.
