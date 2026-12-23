# Arms in one bench_mode run: what they shared, and which past runs were exposed (2026-12-22)

POOL-SIGN's record found that two arms in one `bench_mode.py` run shared META1V2's work bank. This note lists everything
that could carry from one arm's solve into the next arm's, what was done about it, and which past verdicts it could touch.
Nothing was rerun, and no frozen record was changed.

## The fix

- **One Rei per arm** in each worker (`ArmState`), instead of one Rei for all arms. This gives each arm its own bank and
  also separates everything else kept on the Rei. A Rei is built for each extra arm before the run starts.
- **Module counters** that a solve or a row reads are swapped per arm.
- **One-arm runs are unchanged:** no second Rei is built and nothing is swapped. On four tasks, main's runner and this one
  write the same rows, character for character, apart from wall time, CPU time and memory.
- **`NAME@2`** runs an arm a second time under its own label. Listing the same label twice is now refused.
- **`--arm-offset K`** starts every task K arms later. With `rotate` alone, a task has the same order in every replicate, so
  replicate k of a wall comparison should use `--arm-order rotate --arm-offset k`. The default, 0, is the old order.
  `config.json` records it.

## What could carry over

| state | what it did | now |
|---|---|---|
| META1V2's work bank, on the Rei | one arm's savings paid the other arm's bonus | **fixed** (Rei per arm) |
| the first solve's memory load, on the Rei | charged once per Rei (0.047 reference s in a probe), so only the first arm paid it, on each worker's first task | **fixed** (Rei per arm) |
| TEACH's entries in `rei.library` | once a TEACH arm had solved a task, a `-noTEACH` arm was offered the taught entries, ungated | **fixed** (Rei per arm) |
| the `--pool-ledger` bank, in the worker | one bank for all arms, spread over all arms' jobs | **fixed** (bank and job count per arm) |
| `neuro_c2.STATS`, module | seeds the sampler in the `-oldNC2seed` arm only; the other arm advanced it | **fixed** (swapped per arm) |
| `teach.STATS`, module | a cumulative record in rows of `--taught` runs | **fixed** (swapped per arm) |
| witness statistics, on the Rei | order later backward searches | isolated already: `exam()` restores them after each task |
| `rei.mode`, `ss_extras`, `relevance`; the profile's patches | select the mechanisms | isolated already: set for each job, or restored after each solve |
| `meta1.LAST_TASK`, `neuro_c2.LAST`, `sm_router.LAST`, `_multihyp_last`, `scheduler.LAST` | records copied into rows | isolated already: cleared or rewritten for each solve |
| the work meter | counts charged work | isolated already: new for each solve |
| `rei._last_offer` | compose1 reads it under CTX | harmless: written before it is read in the same solve |
| element and row pools, concept memo | built once per process | harmless under a work budget: builds are uncharged, and memo replays charge the same as a first run. POOLSIGN keeps its own pools |
| macfac vectors, native kernels, length relations, kernel memo tables | process caches | harmless under a work budget: keyed by content or by operator code |
| `seqtypes._TOKENS` | decodes token ids | harmless: ids are hashes of the text |
| other `STATS` and `COUNTS` | diagnostics | harmless: no solve reads them |
| NC2's first stage in a process (`NEURO-C2/SEED.md` reports a one-time cost) | could charge the first arm more | harmless here: with a Rei already built, four consecutive stages in a new process charged identical work, with and without the warm-up |

**Not isolated: wall-clock runs.** The arms still share the process's caches and the CPU's, so the arm that runs second on a
task can be faster. Only the order can balance that, which is what `--arm-offset` is for.

## Evidence

`tests/test_arm_isolation.py` (Python backend, small work budgets):
- two identical arms give identical rows, bank fields included, and equal the one-arm run;
- a run of two different arms equals two one-arm runs;
- with the old sharing put back, the test fails.

`verda_arm_isolation.sh` repeats the identical-arm check on SM55 and dev83 with the native backend. It has not been run yet.

## Which past runs were exposed

Read from the configs and rows of the saved `bench_mode` runs on the owner's PC.

**META1V2 in both arms: two runs.**

| run | bank | could the verdict depend on it? |
|---|---|---|
| POOL-SIGN | shared | In principle; no sign of it. 268/14 in both arms, the same program on all 754 tasks. See its `RESULT.md` |
| EFFORT-1 (BANKT) | separate: BANKT has its own key | No |

META1-default compared the default with `-noMETA1`, which has no bank, so nothing was shared there.

**The old NC2 seed: one run, `nc2-seed` (`NEURO-C2/SEED.md`).** The default arm advanced the counter that seeded the old
arm, so the old arm drew other seeds than it would have alone.
- Observed: no outcome differs on any of 724 tasks, and NC2 found 2 programs in each arm.
- The rule asked that the new seed be no worse than the old one. With other seeds the old arm could have found one program
  more or fewer, so the comparison could have moved slightly.
- The reason for the change does not depend on this: the per-task seed makes a task's answer independent of task order.

**The memory load: every multi-arm run with a work budget.** It touches one task per worker and favors the later arms by
about 0.05 of 10 reference s. It has not decided any outcome I can find:
- In 44 result folders of confirmation-type runs (META1-default, EFFORT-1, POOL-SIGN, the NC2 and MH2V confirmations and others), no
  outcome differs between arms on a worker's first task.
- A later arm solved a worker's first task that the first arm missed in five runs: COVER-2, COVER-3 and COVER-4 on SM55, P0
  on SM55, and the EXT-3 screen on dev592. Each time, the winner had at least 1.4 s of its allowance left, far more than
  the load's cost.

**TEACH's entries and the shared ledger bank: none.** No saved multi-arm run has a `-noTEACH` arm or a pool ledger.

**Limits.** The rows show what happened, not what isolated arms would have done. Runs whose outputs are not on this PC, and
runners other than `bench_mode.py`, were not checked.
