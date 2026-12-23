# TRACE-LOOP, part A (2026-12-22): upper bounds for the failure-profiler leads, from existing records only

**What this is:** a desk analysis. It uses only committed aggregates: FAILURE-PROFILER `results/run1`, the ASK-RETRY
and PEER-METER results, and code reading. No new run, no raw trace, and no concept or family file was opened.

**Material:** dev592, development material, with 410 failures at work 10 s.

**Two anchors used for "what does extra work buy":**
- **ASK-RETRY:** 6 times the work opened 15 of 410 failures, with 2 new wrong fits. 60 times the work opened 2 of 50.
- **PEER-METER:** moving about 740 reference seconds of overrun (about 17 % of the work) from conceptgraph and macfac
  gave 243/9 → 246/9.

| # | lead | upper bound (dev592 tasks) | how | what it cannot show | effort |
|---|---|---|---|---|---|
| 5 | 2 tasks with a visible fit kept, not returned | **2** | the C5 count (S0A:S0-A-L2-11, S1B:S1-B-L1-12) | whether the fits are hidden-valid, which could make them wrong fits; the same loss inside native bidir, which keeps no keys (C3/C5 see 0.50 of the work) | small: diagnose, then a likely one-line fix |
| 2 | decompose-v1's share to others | **about +3 net, and possibly negative** | 516 of about 4,330 s (12 %) reallocated is smaller than PEER-METER's 17 % (+3). Up to 5 finds could be lost if they are unique | whether its 5 finds are unique (part B's unique-finds column). decompose-v1 earned its 0.8 share on LANG-2b (286 vs 220 exams), not on dev592 | small (a schedule change), but it needs the lifelong check too |
| 1 | 74.9 % repeated behaviours | **≤ 15** (loose) | A duplicate is not cheap: it costs a full execution, because the key is the outputs. Only duplicates pruned *before* execution save work. Even if all were free, the enumerating stages (0.70 of the work) would get at most 4 times the candidates, which is below ASK-RETRY's 6 times → ≤ 15, with wrong fits as at 6 times. 4 times is also less than one level (g ≈ 16 to 67) | the share of duplicates that a syntactic or algebraic rule could catch before execution: needs a run (part B: repeated share split by "prunable before execution") | large (new pruning rules, with kernel equivalence tests) |
| 4 | 40 tasks with a useful partial solution | **≤ 40** (loose) | C3: one kept behaviour matches at least half of the visible cases, but not all | whether two partials plus a visible condition cover all cases. That needs a run: does decompose-v2 (conditional bodies) solve any of the 40, and with what fit masks? Native bidir is unseen, so the true count may be higher | medium to large |
| 3 | const1 at 2 % of its allotment | **0 from more budget** | Its space ends: a fixed list of skeletons, constants solved by constraints, then stop. Its unused share already passes on to REI's plan (`const1.SHARE`, "unused time passes on") | what a wider skeleton set would add (needs a run with new skeletons; open-ended) | medium |

## Lead 5: the mechanism (not yet found; three candidates ruled out by reading the code)

**What C5 means here:** `rei/observe.py:_partial` counts kept enumerator keys that equal the visible outputs on every
visible input. The task then ended with no program; both tasks stopped on "search ran out".

**Ruled out:**
- **A target-key mismatch.** `schedule.ResumableEnumerator.arm` and `genesis._inputs` both drop repeated inputs.
- **A subclass hook that skips the armed check.** Every `_observe` override calls `super()`.
- **decompose's body streams.** They enumerate over an element domain, so their keys cannot equal the task's outputs.

**Remaining candidates, in order of my prior:**
1. **A fit kept before the allowance crossing, in a stage that scans its trials only after `Enumerator.run` returns**
   (bidir, compose1, the unarmed schedules). `WorkExhausted` (v7) aborts the whole solve inside the run, so the scan never
   happens. I could not reproduce it on 4 synthetic tasks with a fine allowance sweep.
2. **A native goal check that disagrees with the Python key** (native REI-best wrappers).
3. **`fits` (kernel `execute`) disagreeing with the enumerator's `outputs`** for that program (the pulsar fast path).

**The decisive check:** re-run the two tasks once on Verda with the profiler, plus four aggregate fields per fitting key:
the stage, the enumerator class, the solve's units at the moment the key was kept against the allowance, and whether
`fits` accepts the program inside and outside the stage's contexts. That is minutes of compute, and only aggregates are
printed.

## Ranking (bound against effort) and recommendation

Ranked: **5** (2, tiny), **2** (about 3, small, risky), **1** (≤ 15, large), **4** (≤ 40, large and unmeasured),
**3** (0).

**Recommendation: lead 5.** It is the cheapest to settle. If it is a real bug, it is a correctness fix (a visible fit
REI already paid for is thrown away), and it may recover more than the 2 visible cases in stages the profiler cannot see.
The adoption score (right − 2 × wrong) still applies, because the 2 fits may be wrong.

**Where the larger bounds go:** they all need part B's columns (unique finds, repeated share split by "prunable before
execution", partial-mask coverage), so part B should come before any build on leads 1, 2 or 4.

## Annotations (2026-12-22, after the main session's review)

- **Lead 1's "at most 15"** is extrapolated from ASK-RETRY (6 times the work opened 15 of 410), not measured. Part B's
  column "repeats prunable before execution against repeats that needed the execution" is what can measure it.
- **Correction:** `schedule.ResumableEnumerator._observe` does not call `super()`. It is the armed check itself, so ruling
  out "a hook that skips the armed check" still holds. The lead-5 instrument wraps it.
- **Lead 5 check:** script and readings at `claude/trace-loop-lead5` (`LEAD5.md`). On the laptop, the planted positive
  control shows that mechanism (a) exists in the code. Whether it caused the two dev592 cases is for the run to say.
- **Same-process determinism (2026-12-22):** charged units are identical over 3 solves of each planted task in one process with a fresh Rei, on the Python backend (laptop) and on native3 (rei-build/sw1, run by the main session). Process caches change only real executions and recorded-only counters.
