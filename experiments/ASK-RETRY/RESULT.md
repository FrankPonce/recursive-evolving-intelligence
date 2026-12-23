# ASK-RETRY: result (2026-12-22)

**Verdict under the frozen rule: ASK DIRECTLY.** 15 of 410 failed dev592 tasks (3.7 %, 95 % interval 2.2 to 5.9 %) open
at work 60 s. The rule needed at least 10 %. ASK-1 inserts no bigger-budget retry before an ask.

One run, commit `56cd624` (built on audit-candidate `6a1a258`), Verda, work budgets, native3, 25 minutes. Aggregates in
`results/run1/`.

## Integrity

- Rows: 592 base, 410 at 60 s, 50 at 600 s. No errors. The sample matches its seed and lies inside the failed set.
- Base: 182 hidden-valid, 2 wrong fits (FAILURE-PROFILER 182 / 2). Failed: 410 (ORACLE-2: 409).

## Descriptive readings (they do not change the verdict)

| set | budget | opened | new wrong fits | no program |
|---|---|---|---|---|
| all 410 failed | 60 s | 15 (3.7 %) | 2 | 391 |
| random 50 | 60 s | 0 | 0 | 50 |
| random 50 | 600 s | 2 (4.0 %, interval 1.1 to 13.5 %) | 0 | 48 |

- **By level at 60 s:** L1 10 of 62, C 2 of 37, L2 3 of 151, L3 0 of 160.
- **By family at 60 s:** S0 3 of 98, S1 5 of 108, S2 2 of 105, S3 5 of 99.
- **Next to ORACLE-2:** giving the task's own missing concepts at the original 10 s budget opened 300 of 409 failed
  tasks. Six times the work opened 15 of 410. ORACLE-2's concepts are exact and handed over, so 300 is an upper bound.
- **For FILTER-1 and GUIDE-2:** a mechanism that only makes today's search about six times more effective should not be
  expected to open many more than about 15 of these tasks. This is an estimate: a guide redistributes work and is not
  the same as a larger budget.

## Limits

One run on development material written by same-vendor model subagents. The 600 s rate comes from 50 tasks. The result
describes the current operators and library; with a larger library the search may be limited by work more often.
