# NC2 default confirmation: result (rule in CONFIRM.md, frozen before the run)

**Verdict:** REMOVE NC2 FROM THE DEFAULT. Rule 3 fails: wall 10 s dev83 dropped by one task. NC2 stays an opt-in extra
(`NC2`, bench arm `NEW+ALL+M2r+W2+NC2`), and `rei/defaults.py` now has `DEFAULT_NC2 = ()`.

**Run:**
- commit 7b7ba74 (archive), launched by the main session on Verda, AMD EPYC 9655 (Turin), 16 vCPU, 8 workers, Python 3.12.3;
- SMOKE=1 first (6 tasks per set; all equal, so the smoke verdict was KEEP), then the full run (6 min);
- unit gates OK.

Results: `results/nc2-confirm/` (`confirm_summary.json`) and `results/nc2-confirm-smoke/`.

Arms:
- new default `NEW+ALL+M2r+W2` (D_COVER4 + MH2V + NC2, TEACH loaded);
- current main default `NEW+ALL+M2r+W2-preNC2` (D_COVER4 + MH2V, TEACH loaded).

| set | new (hidden-valid / wrong fit) | current | |
|---|---|---|---|
| work 10 s dev592 | 183 / 2 | 181 / 2 | +2 |
| work 10 s dev83 | 25 / 6 | 24 / 6 | +1 |
| work 10 s SM55 | 36 / 1 | 36 / 1 | = |
| work total | 244 / 9 | 241 / 9 | +3, wrong fits = |
| wall 10 s dev83 | 30 / 11 | 31 / 11 | **-1** |

Rule:
1. Not lower on any work set: holds (no work losses).
2. Total wrong fits not higher: holds (9 = 9).
3. Wall dev83 not lower: **fails**.

**Work gains.** These are exactly run 2's three NC2 tasks (RESULT2.md), all recurring, all via `neuro_c2` and hidden-valid:
- S0B:S0-B-C-06;
- S0B:S0-B-L2-02;
- list_functions/c174.

## The lost wall task: list_functions/c179 (wall-time variance, not NC2 overhead on a solved task)

From `results/nc2-confirm/wall_dev83/rows-w5.jsonl`, both arms on worker 5:

**Current default:** found by `compose1` at wall 6.505 s, hidden-valid. Scheduler caps:
- bidir 1.47 s (recorded first);
- deduce 0.73 s.

**New default:** the ordinary solve returned **no program**, with par_searches 5 vs 4: it went on past where the default
had found compose1's answer. Only then did NC2 run, on the leftover time: pool 400, 630 proposals, out of allowance,
nothing found. Total wall 10.104 s. Scheduler caps:
- deduce 1.73 s (recorded first);
- bidir 1.73 s.

Why this is wall-time variance in the ordinary solve:
- **NC2 changed no solved result.** The ordinary solve itself failed, and NC2 runs only after that.
  - The wrapper (`rei/neuro_c2.py installed`) does one uncharged clock read and then calls the ordinary solve with the
    full allowance.
  - Nothing on this task's default path calls `Rei._solve` in a nested way: it is not routed, so COVER-4's re-solve
    does not run; MH2's re-runs call the solve below the NC2 wrapper; lang_str calls it once. So NC2 never runs inside
    a sub-solve.
- **The two solves took different stage paths.** The caps differ and so does which stage was recorded first. The
  scheduler computes "today's" caps from the remaining wall time, so the difference can only come from timing: the
  allowance NC2 is given is the same in both arms.
- **The same task is cheap and identical under the work budget.** In work 10 s dev83, both arms solve c179 via
  compose1, hidden-valid, with identical caps (bidir 1.49, deduce 0.74), at 1.06 s wall (current) vs 1.26 s (new).
  - Under wall on this machine the default needed 6.5 s.
  - compose1 is late in the schedule, so the task sits near its stage caps, where wall-clock variance decides it.
- **No systematic slowdown.** On the 46 wall tasks both arms solved:
  - the new/current wall-time ratio has median 1.01 (range 0.90–1.33);
  - several late solves vary by 20–30% in either direction, for example c232 5.72 → 7.17 s, c243 6.25 → 7.35 s,
    c034 5.75 → 6.99 s, c229 5.53 → 5.09 s.
- Not rerun, as instructed.

One residual effect I can't exclude: NC2's work on an earlier unsolved task in the same worker process (pool building,
garbage) may affect later wall timings, for example through GC. The median ratio of 1.01 suggests it is small. It
affects only wall, never work, results.

## Where NC2 stands

- Opt-in, off by default.
- Recorded gain under the work budget: +3 hidden-valid at 10 s, wrong fits unchanged, in both run 2 and this
  confirmation.
- Re-adopting it would need a fresh frozen check. Two possible directions:
  - a cheaper stage, so solves late in the wall schedule aren't near their caps;
  - a wall rule that tolerates single-task variance, decided before results.
