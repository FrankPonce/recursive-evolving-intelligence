# P4 TEACH: offline teaching for REI's 10 s solve rate (2026-12-21)

**Status:** pipeline built and smoked locally, preregistered with a frozen default-on rule (`PREREG.md`, commit 4f06a27,
written before any number). The Verda run (`verda_teach.sh`) is ready; the main session launches it. Profile:
**Autonomous** (self-acquired only). **Educated** (offline teacher models) is optional, second, and not built.

## Design

| step | file | what |
|---|---|---|
| families | `families.py` | 55 parameterized integer-list task families. They were written from word descriptions of what REI misses on dev83 at 10 s (visible examples only): position edits (set, insert, delete, swap at k), prepend / append / wrap constants, constant outputs, head-parameterized operations, value filters and replacements, counts, dedup / singles / repeats, prefix sorts and reversals, rotations, interleaving, index slices, prefix max, pair sums, digit joins. Each task has 8 visible and 12 hidden cases, all generated |
| disjointness | `families.exclude_dev`, `pipeline.py gen` | every generated task whose function reproduces ALL visible outputs of any dev592 / dev83 / SM55 task is dropped. DREAM-1 programs get the same check. Only evaluation VISIBLE cases are read. Locally, dev83 + SM55 already remove whole families that equal a dev task (take_head, drop_head, even_index, dedup_first, singles) and single parameter instances (for example swap(0, 1)) |
| self-solving | `teach_solve.py` | single-shot REI solves each task in its own `exam()` at escalating work budgets of 10, 60 and 180 s. A program is kept only if it is valid on the generated hidden cases |
| distill | `rei/teach.py: distill`, `pipeline.py distill` | translate (STORE-1), expand CONST-1 literals into digit trees (so programs run in every mode), check in the base language, keep the shortest program per behavior (DREAM-1). Taught library entries: list-to-list subtrees ranked by recurrence x (size - 1), at most 64. Taught memories: whole programs with their generated visible cases. The store JSON carries provenance (profile, git, sources, counts) |
| bounded activation | `rei/teach.py: installed` | per solve, a taught entry is offered only if it scores at least 1 on the task's visible cases: exact (3), or one map / filter / reordering away (1). At most 4 are offered. With none qualifying, nothing is offered and REI's code path is unchanged. Gate executions are charged by the work meter. REI's own library is offered as before. TAUGHT+M also loads the taught memories |
| eval | `bench_mode.py --taught STORE [--taught-memories]` (additive option), `lifelong.py` | single-shot NEW+ALL+M2r+W2 at work 10 s on dev592, dev83 and SM55; lifelong over the 8 dev592 session streams |
| verdict | `verdict.py` | the frozen rule from PREREG section 4, applied mechanically |

**Why gated.** The 2026-12-20 status records that a naively added pre-learned library cut dev83 from 20 to 12 at work
10, and a relevance top-8 filter only made it neutral. TEACH offers nothing unless the visible cases show an entry is one
step from the answer. Its cost is the gate's charged executions (locally about 0.2 to 0.4 G units against a 200 G
allowance).

## Local smoke (laptop, one worker; plumbing only, selects nothing)

- gen, 2 per family, dev83 + SM55 filter: 108 generated, 11 excluded, 97 kept (50 families).
- self-solving, 12 tasks at budgets 2 and 5 (Python backend): 9 fit, 7 valid on generated hidden cases (22.7 s).
- distill: 7 behaviors, 13 entries, 0 rejected (CONST-1 literals expanded). With a 200-dream DREAM-1 batch: 183
  behaviors, 64 entries, 4 dream programs excluded for matching dev visible outputs.
- single-shot, 8 dev83 tasks at work 2 s, native3: BASE and TAUGHT identical outcomes (6 fit, 2 hidden-valid). The gate
  offered 1 entry on 1 task; units rose slightly from the charged gate executions.
- lifelong, SM0-D1 at 2 s: BASE and TAUGHT identical (1 hidden-valid).
- unit gate (`tests.test_teach`, `tests.test_replay`, `tests.test_profiles`, `tests.test_store1`): 25 OK.

## Verda

`SMOKE=1 bash experiments/TEACH/verda_teach.sh` first, about 10 to 15 min. Then the full run:
- machine: CPU-TURIN.32V.128G, 16 workers;
- about 30 CPU-h, about 2 to 2.5 h wall: self-solving about 1.3 h, evaluation about 1 h;
- outputs: `results/teach/` (store.json, solve rows, ss_* and ll_* summaries, verdict.json).

## Open

1. Educated profile: teacher programs with `provenance.profile = 'educated'`, as a separate store and arm.
2. Shipping: if a rule is met, `rei/defaults.py` loads the store through `rei.teach.installed` for that profile, and
   REI_LEGACY_DEFAULTS=1 bypasses it. Not wired before the verdict.
