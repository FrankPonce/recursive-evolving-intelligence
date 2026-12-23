# NC2 per-task sampling seed: confirmation (frozen rule, committed before any result)

**Status:** frozen 2026-12-21. Branch `claude/nc2-seed`, from main a8bc482.

**The change.** NEURO-C2's sampler was seeded with `random.Random(STATS['stage_runs'])`, the number of NC2 stage runs
earlier in the same worker process. So whether NC2 found a program on a task depended on task order and worker
assignment. RESULT4.md: run 2's S0-B-L2-02 did not recur.

The sampler is now seeded by `neuro_c2.task_seed(task)`, a sha256 of the task's visible cases only.
- Nothing else changes: operators, scorer v2, placement, charging.
- The old seed stays reachable for this confirmation only: extra `NC2_OLDSEED`, bench arm
  `NEW+ALL+M2r+W2-oldNC2seed`.

**Test** (`tests/test_neuro_c2.py` SeedTest): after one warm-up stage, the same task gives the same NC2 program and
proposal count whether it runs with stage count 0 or after another task with stage count 57. Under the old seed it
does not: found vs not found.

**A second order effect, recorded and not changed here:** a process's FIRST NC2 stage pays one-time costs under the
work meter. In the test, a cold first call found nothing with 0 proposals.

## Run (`experiments/NEURO-C2/verda_seed.sh`, SMOKE=1 first)

- Arms: `NEW+ALL+M2r+W2` (the default, per-task seed) and `NEW+ALL+M2r+W2-oldNC2seed`.
- Work 10 s on dev592, dev83 and SM55, `--arm-order rotate`.
- Plus the new arm alone again with half the workers (a different task-to-worker assignment and order), on all three
  sets.

## Frozen rule

The per-task seed is merged only if both hold, vs the old seed:
1. hidden-valid is not lower on any work set;
2. total wrong fits over the work sets are not higher.

"Higher in total" is not required: this is a reproducibility fix, not a capability claim.

**Reported regardless:**
- NC2 answers per arm, and which tasks;
- **order independence:** whether every task's NC2 outcome (found or not, and the program) is identical between the
  two worker layouts. Any differences are listed with their worker positions, to separate the cold-start effect from
  anything else.
