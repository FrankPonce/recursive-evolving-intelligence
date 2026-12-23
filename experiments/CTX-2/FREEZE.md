# CTX-2 Track R freeze record

- **Freeze commit:** `41d1dba52cc5302675535262311a47add9280955` on branch `claude/ctx2-track-r` (the commit that set the preregistration's status to FROZEN, 2026-12-20).
- **Check:** `git diff faa9458 41d1dba52cc5302675535262311a47add9280955 -- rei/` is rand_pool only (rei/context.py, +15/-1).
- **Next:** the equivalence suite, the six-arm Gate 0, the full identity check and the runner smoke at this SHA; their results go in a later results-only commit.
- **Sealed launch:** only after those pass and the results are committed.
