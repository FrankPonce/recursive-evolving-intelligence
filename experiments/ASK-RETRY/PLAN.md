# ASK-RETRY: would a bigger budget open REI's failures before she asks for a lesson?

**Status:** plan and runner, frozen before any run (2026-12-22). Development material only (dev592). Design 2 of
`docs/research/when-to-ask.md`.

**Base:** `claude/audit-candidate` 6a1a258 (independent exam tasks). Its merge gate is running; if it passes, main has
the same solver code.

## Question

Of the dev592 tasks today's single-shot default fails at work 10 s, how many does it solve with no lesson, given more
budget? The answer decides whether ASK-1 inserts one bigger-budget retry before any ask.

## Material and arms

- **Tasks.** dev592 only (`data/dev/S[0-3][AB]-io.json`, visible and hidden cases), staged as for ORACLE-2.
- **Failure list.** It comes from this run's own base rows: step 2 re-runs today's default at work 10 s, and the failed
  set is every row that is not hidden-valid (no program, or a visible fit that fails the hidden cases). No concept or
  family file is read.
- **Comparison.** For reference only, the summary prints the size of this failed set next to ORACLE-2's 409. It
  cannot compare ids, since ORACLE-2's lists are not staged.
- **Arm.** `NEW+ALL+M2r+W2` (today's single-shot default) on the native3 backend, `--no-compile`, one exam per task,
  at three budgets:

| step | tasks | budget |
|---|---|---|
| base | all 592 | work 10 s |
| retry-60 | every failed task | work 60 s |
| retry-600 | a random 50 of the failed tasks | work 600 s |

- **The random 50.** `random.Random(20261222).sample(sorted(failed ids), 50)`; the seed is recorded here and the
  drawn ids are written to `results/run1/sample600_ids.txt`. If fewer than 50 tasks fail, all of them are used.

## Decision (fixed as written in when-to-ask.md)

**If at least 10 % of the failed tasks open at work 60 s, ASK-1 inserts one bigger-budget retry before any ask.**
Otherwise ASK-1 asks directly.
- "Open" means hidden-valid at 60 s: a program that fits the visible cases and passes the hidden cases.
- The denominator is this run's failed set.

## Reported next to the decision (descriptive; they do not change it)

- **Wrong fits at each budget.** A retry that opens tasks but adds wrong fits is not free. For the failed set at 60 s:
  - opened;
  - wrong fits (a visible fit that fails the hidden cases), split into those already wrong at 10 s and those new at
    60 s;
  - no program;
  - net = opened - new wrong fits.
- **The same counts at 600 s** on the random 50, and at 60 s for those 50, so 60 s and 600 s compare on one sample.
- **Per family** (S0 to S3), and by level (C, L1, L2, L3, from the task id).
- **Work spent.** Mean reference seconds per failed task at 60 s and at 600 s, and the share of retries that used their
  whole allowance.

## Integrity counts

- Rows per step equal tasks per step.
- No error rows; row errors are counted if they occur.
- Base hidden-valid and wrong fits, reported next to ORACLE-2's 183 / 2 and FAILURE-PROFILER's 182 / 2.
- The sample is drawn from the failed set only.
- The unit gate passes.

## Disclosures

- One run. Work budgets (accounting of record).
- The 600 s arm is a sample, so its rate carries sampling error. The 95 % Wilson interval is printed.
- dev592 was written by same-vendor model subagents.
- The 10 % threshold was set in when-to-ask.md before any retry was run.

## Cost and outputs

**Estimate:**

| step | work (reference s) |
|---|---|
| base, 592 x 10 s | 5,920 |
| retry-60, about 410 x 60 s | about 24,600 |
| retry-600, 50 x 600 s | 30,000 |
| total | about 60,500 |

At about 10 reference seconds per wall second per worker, on 16 workers this is about 30 to 45 minutes plus the build.
Well under $5.

**Commit:** `summary.json`, `sample600_ids.txt`, `env.txt`, `data_sha256.txt`, `unit.log` and `run.log`. Rows and task
files contain task content and are never committed.
