# META-1 v2 (work pool plus wrong-fit-protecting MH2 policy): result

**Verdict under PREREG2.md:** ADOPT META1V2 WITH THE WORK POOL. All six conditions hold.

**Integration:** per the owner, META1V2 merges **opt-in**; the single-shot default is unchanged. The pool needs a
suite-level ledger, a budget that spans many tasks. That exists in a benchmark harness, not in REI's per-task solve.
Making it a default needs a lifecycle-level budget design, recorded below as the follow-up and not built. Per the owner
there are no further META-1 iterations or runs.

**Run:**
- commit 7609a58 (archive: claude/meta-1c);
- launched by the main session on Verda, AMD EPYC 9655 (Turin) 16V, 8 workers, 22 min;
- SMOKE=1 first;
- unit gates OK.

Results: `results/meta1-c2/` (`summary.json`) and `results/meta1-c2-smoke/`.

## Numbers

Fixed = the default at work or wall 10 s. Learned = META1V2 at a base of 10 s plus the pool (cap 1 s), funded by the
fixed run's per-task costs.

| set | fixed: hidden-valid / wrong | learned: hidden-valid / wrong | fixed work (s-eq) | learned work (s-eq) | MH2 skipped / run | pool bonus paid (s, tasks) |
|---|---|---|---|---|---|---|
| dev592 | 182 / 2 | 182 / 2 | 4,833.7 | 4,827.4 | 27 / 156 | 101.7 s on 525 tasks |
| dev83 | 25 / 6 | 25 / 6 | 533.0 | 530.1 | 3 / 32 | 5.9 s on 11 |
| SM55 | 36 / 1 | **37** / 1 | 382.6 | 352.4 | 8 / 30 | 16.5 s on 17 |
| **total** | **243 / 9** | **244 / 9** | **5,749.3** | **5,709.9 (−0.7%)** | 38 / 218 | 124.1 s |

| wall dev83 (order F1 L1 L2 F2 F3 L3) | runs: hidden-valid / wrong, total wall | median |
|---|---|---|
| fixed | 30 / 11 in 490.1, 490.0, 491.4 s | 30, 490.1 s |
| learned | 30 / 11 in 480.2, 482.0, 480.8 s | 30, **480.8 s (−1.9%)** |

In the wall runs the learned policy skipped MH2 on 5 tasks per run and paid 9.7–10.1 s of bonus.

**Rule, all hold:**
1. Matched work: 5,709.9 ≤ 5,749.3.
2. Not lower on any set.
3. Higher in total: 244 > 243.
4. Wrong fits not higher: 9 = 9.
5. Matched latency: median 480.8 ≤ 490.1 s.
6. Median wall hidden-valid not lower: 30 = 30.

## Which tasks changed

**One gain, no losses:** SM55 SM0-D3-satreset4-P.
- MH2 was skipped on that worker's earlier solved tasks, building a bank of 4.0 s.
- With a 1 s bonus (allowance 11 s), deduce solved the task in 2.76 s of work. The fixed policy at 10 s did not solve
  it (10.0 s spent).
- It was solved quickly, not by using the extra second: stage caps scale with the allowance, so deduce's share grew
  enough to find it.
- The same task was Stage C's SM55 gain at 13 s.

**Stage C's three losses keep MH2.** On dev83 list_functions/c070, c116 and c026, v2 ran MH2, which replaced the wrong
compose1 incumbent with the hidden-valid deduce program (`multihyp:deduce`), exactly as the fixed policy does. Wrong
fits stay at 9. The protection the v1 policy removed is back.

**The pool behaved as designed:**
- 61 tasks spent more than ledger + bonus, by at most 0.01 s each and 0.08 s in total. That is the one-charge
  overshoot the strict allowance permits, not a path change.
- Each worker ended with a positive bank (up to 11.5 s on dev592, 4.8 s on dev83, 13.2 s on SM55): saved work not yet
  reinvested.

## What it means

**At equal total work and equal latency, the selection policy plus pool is never worse than the fixed policy on this
dev material, and slightly better:**
- +1 hidden-valid, 0 extra wrong fits;
- 0.7% less work and 1.9% less wall time.

The effect is small and honest about its source:
- v2's threshold kept MH2 on 85% of the decisions where it acts (218 of 256). That preserves its wrong-fit
  protection, but frees little work.
- The one gain came from a slightly larger allowance changing stage caps, which is a property of REI's scheduler, more
  than from extra search time.

**The lesson from Stages C and C2 together:** computation selection must model what an action protects, not only what
it adds. MH2's value on dev is mostly preventing wrong answers. A predictor trained on correctness changes among
generated tasks (v1) missed that; one trained on "would this action change the answer" (v2) kept it.

## Follow-up (recorded, not built)

**A lifecycle-level budget design**, so the work pool can exist outside a benchmark harness: a budget that spans a
session or a stream of tasks, with saved work banked across them and a rule for when a bank may be spent. With it,
META1V2 (or any computation-selection policy) could be evaluated for the default. Without it, META1V2 stays an opt-in
extra used with `--pool-ledger` in bench_mode.
