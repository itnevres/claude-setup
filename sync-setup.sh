#!/usr/bin/env bash
# Auto-commit + push custom Claude setup. Safe to run any time; no-op when clean.
cd "$HOME/.claude" || exit 0
git rev-parse --git-dir >/dev/null 2>&1 || exit 0
git add -A
git diff --cached --quiet && exit 0
git commit -q -m "auto-sync $(date +%Y-%m-%d\ %H:%M)" || exit 0
git push -q origin HEAD 2>/dev/null || git pull -q --rebase origin main 2>/dev/null && git push -q origin HEAD 2>/dev/null
exit 0
