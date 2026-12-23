#!/usr/bin/env bash
# Build a CROSS-1 integration commit: origin/main plus the given branches, merged in order on a new local branch.
# Stops (non-zero) at the first merge conflict and names it, so a session's commit is never benchmarked half-merged.
# Usage: bash experiments/EXT-3/make_integration.sh NAME origin/claude/<branch> [origin/claude/<branch> ...]
set -euo pipefail
NAME=$1; shift
git fetch -q origin
git switch -q -c "$NAME" origin/main
for b in "$@"; do
  if ! git merge -q --no-edit "$b"; then
    echo "CONFLICT merging $b into $NAME:"; git diff --name-only --diff-filter=U; git merge --abort; exit 1
  fi
  echo "merged $b"
done
git log --oneline -1
