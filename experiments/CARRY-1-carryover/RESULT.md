# CARRY-1 result: no detectable beneficial carry-over under this protocol; machine speed decided every contrast

> **Scope of the conclusion (qualified 2026-12-19 after Astra's review).** CARRY-1 detected no reliable beneficial
> carry-over under its protocol: this stream, LOCAL settings, 10 s budgets, 3 replicates. That does not show that no
> carry-over mechanism exists; a smaller effect, or one on other material or budgets, could be missed. The bimodal
> speed is consistent with SMT core sharing, but the machine's topology was not recorded, so its cause is unverified.

Run 2026-12-19 on Verda at frozen commit `f956a78` (plan: `PLAN.md`), once, as preregistered.
- One CPU.16V.64G machine (FIN-02), 14 workers.
- 124 min, **$0.39**; Verda smoke $0.07.
- Instance deleted by the launcher, watchdog exited cleanly.
- Results: `results/carry1.json` (sha256 `822ca49674c9be38…`), per-session witness statistics in
  `results/carry1.witness/`, smoke in `results/carry1-verda-smoke.json` (sha256 `9949d29e81194b7c…`).
- Post-run analysis, written after the run: `analyze.py`, output in `diagnostics/analysis.txt`.

Per the advisor's request, the three-replicate thresholds below are **diagnostic criteria, not statistical
significance**. With n = 3, an arm whose replicates happen to agree (SD 0) makes 2 SE easy to reach.

## Integrity

| check | result |
|---|---|
| exam tasks, each in its own `Rei.exam()` | 5,490 |
| state changed during an exam (witness statistics, other engine state, procedural store, vocabulary/library, other solver state) | 0 for every component |
| errors | 0 |
| reset arms (A, W, B) start flat | 54 / 54 sessions |
| preserved arms (D, E) start where the previous session ended | 36 / 36 |
| recorded solution paths at session start, mean (manipulation check) | A, W, B 0; D 2.1; E 2.8 |
| macfac vectors at session start | A 0; W, B, D, E 1,887 |

The manipulations worked as designed.

## Frozen measures, per replicate

L1-L3 hidden-valid solves (learning and evaluation phases), sessions 2-7 unless stated.

| measure | A (cold, new REI) | W (warmed, new REI) | B (long-lived, new REI) | D (B + witness stats) | E (lifelong REI) |
|---|---|---|---|---|---|
| **L1-L3, sessions 2-7** | 28, 27, 31 | 30, 27, 34 | 27, 27, 26 | 27, 27, 27 | 30, 29, 28 |
| mean (SD) | 28.67 (2.08) | 30.33 (3.51) | 26.67 (0.58) | 27.00 (0.00) | 29.00 (1.00) |
| new contexts | 15, 15, 15 | 15, 15, 16 | 15, 15, 15 | 15, 15, 15 | 15, 15, 16 |
| returning contexts | 13, 12, 16 | 15, 12, 18 | 12, 12, 11 | 12, 12, 12 | 15, 14, 12 |
| cold starts | 11, 11, 11 | 12, 11, 11 | 11, 11, 12 | 11, 11, 11 | 11, 11, 11 |
| controls (all 7 sessions) | 21, 21, 22 | 22, 21, 22 | 21, 21, 21 | 21, 21, 21 | 22, 22, 21 |
| first session (S0A) | 8, 8, 8 | 8, 8, 8 | 8, 8, 8 | 8, 8, 8 | 8, 8, 8 |

**Effects on L1-L3, sessions 2-7** (difference of replicate means; negatives included):

| effect | contrast | diff | SE | detected (> 0, ≥ 2 SE) | robust |
|---|---|---|---|---|---|
| generic warm-up | W − A | +1.67 | 2.36 | no | no |
| accumulated process history | B − W | **−3.67** | 2.05 | no (negative) | no |
| witness statistics | D − B | +0.33 | 0.33 | no | no |
| other REI state | E − D | +2.00 | 0.58 | **yes** | no |
| **total carry-over** | **E − A** | **+0.33** | 1.33 | **no** | no |

**Other effects and their signs:**
- **Returning contexts:** W − A +1.33, B − W −3.33, D − B +0.33, E − D +1.67, E − A 0.
- **New contexts:** all within ±0.33.
- **Cold starts:** all 0 or ±0.33. D − B is −0.33.
- **Controls:**
  - E − D +0.67 (SE 0.33), which meets the "detected" criterion because D's replicates have SD 0;
  - B − W −0.67;
  - everything else ≤ 0.34.
- **S0A:** identical, 8 in all 15 runs.

## What decided the numbers: one timing race, and the machine's speed

**Two contrasts look large: B − W at −3.67 and E − D at +2.00. Both come from one task.**
- **The task:** S1-B-L0-09, the ninth learning task of session S1B. Bidirectional search either solves it at 2.8 s or
  not at all in 10 s.
- **The cascade:** when it is solved, what REI learns from it unlocks three more solves (S1-B-L1-02, L2-04, L3-04).
  S1B's L1-L3 score is then 4 instead of 1.
- **Shared prefix:** the 8 tasks before it come out the same in all 15 runs.

| S1B outcome | A | W | B | D | E |
|---|---|---|---|---|---|
| L1-L3 (replicates) | 1, 1, 4 | 4, 1, 4 | 1, 1, 1 | 1, 1, 1 | 4, 4, 1 |

**What decides the race is how fast the process ran.**
- **Before any state could differ:** in the five runs that scored 4, S1B's first tasks already ran about 1.7× faster.
  - S1-B-L0-05, a deduce solve: 1.09-1.13 s against 1.84-1.87 s.
  - S1-B-L0-08: 0.58-0.59 s against 0.97-1.02 s.
- **Speed index:** for every session of every run, the wall time of deduce solves that all 15 runs found, relative
  to the fastest run (`diagnostics/analysis.txt`).
  - It has two values and nothing between them: **1.00-1.06 (fast) or 1.65-1.75 (slow).**
  - 21 of 105 session-runs were fast. The rest were slow (one at 1.36).
- **Interpretation (consistent, not verified):** this is what happens when 14 processes share the machine's cores. A
  process alone on a physical core runs about 1.7× faster than two processes sharing one (SMT). The machine's core
  layout was not recorded.
- **Fast sessions score the same or higher, session by session:**
  - S1B: 4 in all 5 fast runs, 1 in all 10 slow ones;
  - S2B: 4, 4, 3 against 3;
  - S2A: 6, 5, 6 against 5;
  - S0A, S1A, S3A: equal.
- **Arm totals follow the count of fast sessions,** not the arm's state:
  - W rep 2 had 3 fast sessions and scores 34.
  - B and D had no fast S1B and score 26-27 in all six runs.
  - E had 2 of 3 fast S1Bs.
- **Why the stage cutoffs make this matter:** at 10 s, REI's stage slices are 2 s for deduce and about 0.6 s for the
  forward bidirectional search. Many solves land late in a slice:
  - the median deduce solve (sessions 2-7, all runs) takes 1.84 s of its 2 s;
  - bidir solves cluster at 2.6-2.9 s.
  - A slowdown therefore loses solves, and learning amplifies one loss into several.

**The run-to-run noise floor at 10 s:**
- 36 of 3,370 attempts (1.1%) differ across replicates within an arm: A 11, W 12, B 4, D 0, E 9. At 1 s it was
  4.8%.
- Arm totals vary by up to 7 (W: 27-34).
- The variation is clumped, not independent coin flips. It comes from whole sessions running fast or slow, plus
  learning cascades.

## Decision rules (frozen), applied

1. **Total: E − A not detected (+0.33, SE 1.33).** CTX-1's LOCAL − FRESH carry-over does **not** reproduce under strict
   exams with replicates.
   - It was outside the noise in CTX-1, not within it:
     - CTX-1's FRESH scored **18** over sessions 2-7, 9 below the lowest of A's three replicates (27-31);
     - CTX-1's LOCAL scored 28, inside E's range (28-30).
   - The +10 was therefore an anomalously low FRESH baseline, not a lifelong gain. See "CTX-1, re-read" below.
2. **Warm-up artifact: W − A (+1.67) and B − W (−3.67) not detected.**
   - No warm-up effect is visible at 10 s. The 1 s cold-cache penalty measured earlier is small against a 10 s budget
     and drowned by the speed effect.
   - Runners keep warming their workers (`warm_process()`), at no cost to validity.
   - The rule's follow-on for a detected B − W is not triggered.
3. **Strategic learning: D − B not detected (+0.33, SE 0.33),** with few recorded paths:
   - D carried 2, 4, 4, 5 paths into sessions 4-7;
   - E carried up to 9;
   - new REIs record 0-4 per session.
   - Per the rule, the mechanism does not fire enough in REI's current pipeline. Making backward-witness search
     productive comes before any witness-selection study (static, global, contextual, kNN, LinUCB, MBX).
4. **Other REI state: E − D detected (+2.00, SE 0.58; not robust).**
   - The rule requires it to be identified before any CTX re-run. **It is identified:** it is the S1B speed race above.
   - E's S1B ran fast in 2 of 3 replicates, D's in 0 of 3.
   - The same switch produces B − W = −3.67 in the opposite direction.
   - The first 8 S1B tasks ran 1.7× faster in E's two high runs before E's and D's states could matter. No
     REI-state channel is implicated.
   - A residual effect on controls (E − D +0.67, controls 22, 22, 21 vs 21, 21, 21) meets the criterion only because D's
     SD is 0. It is noted and not interpreted.
5. **Then CTX-1b,** with one requirement this run adds: **matched machine speed** (below).

## Requested reports

**Witness paths per session and replicate** (recorded backward solution paths, start → end of session):

| run | S0A | S1A | S2A | S0B | S3A | S1B | S2B |
|---|---|---|---|---|---|---|---|
| A 0 / 1 / 2 | 0→0 | 0→0 | 0→2 / 0→2 / 0→2 | 0→3 / 0→2 / 0→2 | 0→0 | 0→1 / 0→1 / 0→4 | 0→2 |
| W 0 / 1 / 2 | 0→0 | 0→0 | 0→2 / 0→2 / 0→3 | 0→2 | 0→0 | 0→4 / 0→1 / 0→4 | 0→2 |
| B 0 / 1 / 2 | 0→0 | 0→0 | 0→2 | 0→2 | 0→0 | 0→1 | 0→2 |
| D 0 / 1 / 2 | 0→0 | 0→0 | 0→2 | 2→4 | 4→4 | 4→5 | 5→7 |
| E 0 | 0→0 | 0→0 | 0→2 | 2→4 | 4→4 | 4→8 | 8→10 |
| E 1 | 0→0 | 0→0 | 0→2 | 2→5 | 5→5 | 5→9 | 9→11 |
| E 2 | 0→0 | 0→0 | 0→3 | 3→5 | 5→5 | 5→6 | 6→8 |

- Exam tasks are restored, so these are learning-phase paths only.
- S1B's extra paths in the fast runs (+3) come from the same cascade, which runs partly through backward-witness
  solutions.
- The pre-freeze binding check (S0A and S1A, 0 paths) was right for those two sessions. Later sessions record a few.

**Compute, process start-up and cache building:**
- **Summed per-task wall per run:** 5,871-6,534 s. A 6,433 / 6,474 / 6,039; W 6,208 / 6,467 / 5,871;
  B 6,517 / 6,534 / 6,242; D 6,389 / 6,491 / 6,242; E 6,333 / 6,226 / 6,091.
- **Machine wall:** 7,376 s for all 15 runs (51 jobs) on 14 workers.
- **Start-up cost of a new process,** measured locally (`diagnostics/initcost.py`, 3 fresh processes):

| step | time | inside a task budget? |
|---|---|---|
| spawn | 0.13 s | no |
| imports | 0.06-0.11 s | no |
| `Rei()` construction | 2.1 s | no |
| memory corpus load | 0.05 s | no (preloaded at session start since CARRY-1) |
| **macfac cache build, cold** | **0.93-1.07 s** | **yes,** inside the first REI-best call of a cold process (arm A only); ≈ 0 when warm |
| `warm_process(1.0)` | 5.2-5.7 s | no; run once per process before timed work |

- **Speed against start-up:** the slow/fast speed difference (×1.7 on everything) is far larger than any start-up
  cost.

**Are acquired witnesses attempted and failing, or just not getting a chance to run?**
- Measured locally with an instrumented run (`diagnostics/witdiag.py`; LOCAL lifelong, S0A + S1A, 148 tasks; outputs
  `witdiag-2.json`, `witdiag-10.json`).
- **Backward-witness search runs on almost every task that reaches it:** 114 tasks at 10 s, 115 at 2 s.
- **It is attempted heavily.** Per run at 10 s:
  - about 71k operations and 34 goals;
  - about 6 distinct witnesses touched;
  - about 3,825 witness applications, of which about 38 are accepted and about 3,787 rejected (acceptance 1%).
- **It does not time out:**
  - it always ends with "returned", meaning the depth-3 search is exhausted;
  - it uses 0.43 s of its 2.18 s budget at 10 s (0.09 of 0.44 s at 2 s);
  - it takes 12.9% of the bidir stage's time.
- **Solutions it produced:** 1 at 10 s (a control, under exam, so restored), 2 at 2 s.
- **At 10 s, solves by stage:** deduce 24, bidir 12, conceptgraph 1, macfac 1.
- **Answer:** the witnesses are attempted thousands of times per task with ample time, and 99% of applications are
  rejected. The search runs out of candidates, not time. The bottleneck is what the witnesses can express or match,
  not how often they get a chance.

## CTX-1, re-read (annotation; CTX-1's record and frozen rule are unchanged)

- **Where the +10 came from:** two FRESH jobs.
  - S0B: FRESH 5, against 8 for CTX-1's LOCAL and 7-10 in all 15 CARRY-1 runs.
  - S3A: FRESH 3, against 8 for CTX-1's LOCAL and 8 in all 15 CARRY-1 runs.
  - CTX-1's S3A FRESH sequence first differs at S3-A-L1-07, a deduce solve. At CARRY-1's slow speed this takes 1.84 s
    of its 2 s slice, and CTX-1's FRESH missed it.
  - Every other run of S3A gives the same task-by-task sequence: CTX-1's LOCAL, CARRY-1's A × 3 and E × 3.
- **Most likely cause:** those two FRESH jobs ran slower than any CARRY-1 session.
  - In CTX-1 all 14 jobs started together, and the 7 single-session FRESH jobs ran during the first 24 minutes, the
    most crowded part of the run.
  - The lifelong arms' later sessions ran with half as many processes.
  - CTX-1 recorded no per-task timing, so this cannot be confirmed from its data.
  - For S0B, the first divergence is the first cold-start exam task (S0-B-L1-01, solved by REI-best in all 15 CARRY-1 runs at 9.1-14.2 s). That task
    also paid CTX-1's in-exam memory-corpus load and the cold macfac build, both since moved out of the budget.
- **Comparisons with FRESH are invalid as evidence of transfer:** P vs FRESH (+11) and LOCAL vs FRESH (+10).
- **Comparisons among the lifelong arms are only partly controlled:**
  - P vs LOCAL: +1 overall, +3 returning, +5 cold, −2 new.
  - These arms ran concurrently and for about the same length, so they were closer to matched.
  - But each is a single run, and CARRY-1 shows that one fast or slow session moves a total by 3 or more.
  - **No CTX-1 arm difference is distinguishable from this noise.**
- **CTX-1 therefore gives no evidence yet** that contextual memory with activation helps. It does not show that it
  hurts either. CTX-1b decides.

## What this changes

- **For REI's intelligence:** under this protocol, no beneficial carry-over between sessions without explicit
  knowledge was detected (absence of evidence, not evidence of absence):
  - no detectable strategic learning from witness statistics (the mechanism barely fires; witness search exhausts its
    candidates, with 99% of applications rejected);
  - no detectable warm-up effect at 10 s.
- **For measurement:** REI's budgets are wall-clock, and on a shared machine its speed varies by 1.7× from session to
  session. That is larger than every effect measured in CTX-1 and CARRY-1.
- **Requirements for CTX-1b and every later Verda runner:**
  1. **Matched speed.** At most one worker per physical core, pinned (`os.sched_setaffinity`). Read the core layout
     (`lscpu`) during the smoke and record it.
  2. **Measured speed.** Per-task timestamps and a fixed CPU speed probe at every session start, recorded with the
     results. A run with mixed speeds is flagged, not silently pooled.
  3. Replicates, warmed processes and strict per-task exams, as in CARRY-1.
  - Deterministic operation budgets (Astra's earlier suggestion) would remove the problem at its root but mean engine
    changes. Pinning plus measurement is the low-cost fix and is tried first.
- **Earlier results:** any wall-clock experiment whose compared arms ran under different load may contain the same
  effect. The per-experiment exposure audit is in `docs/audit/wallclock-exposure.md` (corrected 2026-12-19: an
  earlier version of this line said ADMIT-1 and STUDY-1 also ran 14 workers on 16 vCPUs; STUDY-1 ran 5 processes per
  machine, and ADMIT-1's actual worker count is not recorded). Nothing in those records is changed here.

## Subsequent research question (recorded; not investigated during CARRY-1)

**PROP-1A in the current pipeline:**
- Backward-witness propagation was historically one of REI's strongest validated mechanisms. Here it contributes few
  solutions: 0-4 recorded paths per session.
- At 10 s the witnesses are tried about 3,800 times per task, 99% are rejected, and the depth-3 search is exhausted at
  20% of its budget.
- **Questions:**
  - Why is the acceptance rate so low?
  - Are the 15 certified witnesses mismatched to these task families?
  - Is depth 3 too shallow?
  - Do the forward-enumerated values give the backward search anything to meet?
- This comes before any witness-selection study. It needs its own plan.

## Next

1. **CTX-1b**:
   - fresh two-session families (written by Sonnet subagents);
   - arms LOCAL, LOCAL+MEM+ACT and RAND (FRESH as a reference);
   - matched and measured machine speed;
   - warmed processes, strict per-task exams, replicates.
   - Witness learning matched or measured per arm.
2. **PROP-1A question** (above): its own plan, after or alongside CTX-1b, without changing the running pipeline.
3. **Publication-readiness audit**, independent of the above: include the speed-lottery exposure of earlier Verda
   results.
