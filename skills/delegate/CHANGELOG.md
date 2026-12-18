# delegate changelog

Test-status notes moved out of SKILL.md on 2026-12-02 (best-practices audit, status item #117).

- 2026-11-13: `chain.py` tested on a toy repo: free lane done, Codex lane done, forced failure stashed and reported.
- Not yet tested (as of 2026-11-13): the retry-with-failing-output path, and any run in a real project.
- 2026-12-17: Antigravity `agy` lane (Google AI Pro plan) added to every chain tier, reading chain and reviews, ahead of Codex and Anthropic (user: use plan Claude before Anthropic usage). Briefs must live outside the worktree. Hop review 2026-12-02..16: 143 hops, 52 runs (Sonnet 25/34 done, Opus 7/17); 15 of 26 scope failures came from hop logs written into the worktree; Codex loop ignored dead marks (gpt-6.2-sol retried 12x).
