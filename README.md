# claude-setup

My custom Claude Code setup. `~/.claude` is this repo (allowlist `.gitignore`), auto-pushed by `sync-setup.sh` via Stop/SessionEnd hooks.

| Path | What |
|---|---|
| `CLAUDE.md` | global instructions |
| `settings.json` | settings, enabled plugins, hooks |
| `output-styles/` | Caveman output style |
| `skills/` | `delegate`, `offload`, `prepare-next-session` |
| `dev-mods/` | local mod marketplace: `session-budget`, `delegate-chain`, `dispatch-guards` |
| `docs/HANDOFF.md` | setup handoff notes |
| `sync-setup.sh` | auto commit + push |

## Restore on a new machine
```bash
git clone https://github.com/itnevres/claude-setup ~/.claude   # or into a non-empty ~/.claude: git init, add remote, checkout
```
Then fix the `local-mods` marketplace path in `settings.json` to your home dir. Install `rtk`, `gh`, `codex`, `opencode` for the hooks/skills that use them. Secrets (API keys, `.credentials.json`) are never committed.

