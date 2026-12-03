# Codex (agent — reads and can edit files)

Part of the `offload` skill ([SKILL.md](SKILL.md)). Moved out of SKILL.md 2026-12-02 so it loads only when needed.

Read-only investigation:
```bash
codex exec -s read-only -C <repo> -o <scratchpad>/codex.md "<task>"
```
Implementation (edits files in repo):
```bash
codex exec -s workspace-write -C <repo> -o <scratchpad>/codex.md "<task>"
```
- `-o` writes only Codex's final message to a file; read that instead of the full stdout transcript (redirect stdout to a file or `> /dev/null`).
- Give a self-contained task: goal, files, constraints, how to verify. A fresh `codex exec` starts with no context.
- When conversation history matters, point Codex at this session's transcript (`~/.claude/projects/<project-dir>/<session-id>.jsonl`) instead of re-summarizing it. The user has approved sharing transcripts with Codex.
- Fix rounds: continue the same Codex session (`codex exec resume <session-id> "<follow-up>"`; id is in `--json` output) rather than starting fresh. Avoid `--last` — it may pick up the user's own Codex session.
- Always pass `-m <model>` (tiers in the `delegate` skill). Get the newest slug of a family with `python -I ~/.claude/skills/offload/codex_models.py <sol|terra|luna|astra>` (newest first; reads Codex's self-refreshing `~/.codex/models_cache.json`). The configured default is the newest `sol`, an Opus-tier model.
- Use `workspace-write` when the `delegate` skill routes work to Codex or the user asks, in a scratch worktree, not the main checkout. Review its diff (`git diff`) before reporting done.
- Long runs: launch with `run_in_background`.
