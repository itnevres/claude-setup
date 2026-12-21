# offload changelog

Dated notes moved out of SKILL.md on 2026-12-02 (best-practices audit, status item #117). Nothing here is needed to run the skill.

- 2026-10-28: OpenCode piloted (v2.2.0).
- 2026-11-13: OpenCode run through `chain.py` (v2.2.5). Two OpenCode traps found (stdin, `$PWD`), both handled in `chain.py`. Aider dropped from the chain: both Opus-tier Aider hops in the ledgers failed (empty files, token limit, a write to a nested path).
- 2026-11-13: free models gone: Laguna S/XS 2.1 (removed from OpenRouter), Inkling and Inkling Small (paid only; `inkling-2-small` is the free one now).
- 2026-11-24: NVIDIA direct models added to OpenCode (`nvidia/...`), smoke-tested only at the time.
- 2026-12-17: + agy.md (Antigravity CLI 1.5.32). chain.py: agy lane with quota precheck (`agy usage --json`), agy-settings.json allow list, raw hop output moved to hop-out/, Codex loop skips dead slugs, state re-read before write (parallel chains lost dead marks). Roster: dropped ERNIE (free tier ended 12-06), Particle-1 (0/16), NVIDIA DeepSeek (0/8). gpt-6.2-sol: Codex CLI 0.160 gets model_not_in_accessible_catalog on the ChatGPT account; the Codex app runtime is newer.
- 2026-12-21: chain.py picks the newest Claude Opus/Sonnet from `agy models` each run (`--agy-model` prints it); falls back to 5-5 if the list cannot be read. Gemini stays pinned.
