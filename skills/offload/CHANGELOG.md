# offload changelog

Dated notes moved out of SKILL.md on 2026-12-02 (best-practices audit, status item #117). Nothing here is needed to run the skill.

- 2026-10-28: OpenCode piloted (v2.2.0).
- 2026-11-13: OpenCode run through `chain.py` (v2.2.5). Two OpenCode traps found (stdin, `$PWD`), both handled in `chain.py`. Aider dropped from the chain: both Opus-tier Aider hops in the ledgers failed (empty files, token limit, a write to a nested path).
- 2026-11-13: free models gone: Laguna S/XS 2.1 (removed from OpenRouter), Inkling and Inkling Small (paid only; `inkling-2-small` is the free one now).
- 2026-11-24: NVIDIA direct models added to OpenCode (`nvidia/...`), smoke-tested only at the time.
