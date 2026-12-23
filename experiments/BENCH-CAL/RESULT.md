# BENCH-CAL result: one pinned worker per physical core removes the speed lottery

Run 2026-12-19 on Verda, with the owner's go-ahead, under `PLAN.md`. The harness was committed at `c5c5368`; the full run
used `a42c810`, after the probe-size fix found by the smoke test. Tuned-on material only.
- **Machines, all on-demand and deleted afterwards (watchdog confirmed):**
  - **m1, m2:** CPU.16V.64G in FIN-02, the type and location of CTX-1 and CARRY-1;
  - **t1:** CPU-TURIN.16V.64G in FIN-03.
- **Time and cost:** 35-37 min each, **$0.36** for the three. Verda smoke $0.07.
- **Outputs:**
  - `results/cal-m1.json`, `cal-m2.json`, `cal-t1.json`, `verda-smoke.json`;
  - analysis `results/analysis.txt` (`analyze.py`, written before the full results arrived).

## Topology (recorded; it was missing for every earlier experiment)

| machine | CPU | logical CPUs | physical cores | threads per core | sibling pairs |
|---|---|---|---|---|---|
| m1, m2 (CPU.16V.64G) | AMD EPYC 9654 (Genoa) | 16 | 8 | 2 | (0,1), (2,3), … (14,15) |
| t1 (CPU-TURIN.16V.64G) | AMD EPYC 9655 (Turin) | 16 | 8 | 2 | same layout |

- Verda lists CPU.16V.64G as "AMD EPYC Rome or Milan". The smoke machine and both full-run machines were Genoa.
- All three are QEMU guests (hypervisor flag set).
- Steal time was negligible: at most 0.06 %. CPU/wall was 1.000 in every configuration.

## Calibration

Median per-worker enumeration throughput relative to the single-worker baseline, taking the worse of the two rounds:

| workers | m1: physical | m1: none (unpinned) | m1: siblings | t1: physical | t1: none | t1: siblings |
|---|---|---|---|---|---|---|
| 1 | 1.00 | 1.00 | — | 1.01 | 0.95 | — |
| 2 | 1.00 | 0.99 | **0.61** | 0.99 | 1.01 | **0.54** |
| 4 | 1.00 | 0.99 | 0.61 | 0.99 | 0.99 | 0.54 |
| 8 | 1.00 | 1.00 | 0.61 | 0.93 | 0.93 | 0.56 |
| 10 | — | 0.99 (**CV 0.20, fast/slow gap 0.39**) | 0.60 | — | 0.92 (CV 0.23, gap 0.45) | 0.53 |
| 12 | — | **0.63** (CV 0.25, gap 0.40) | 0.60 | — | 0.53 (CV 0.29, gap 0.45) | 0.53 |
| 14 | — | **0.61** (CV 0.23, gap 0.31) | 0.60 | — | 0.52 (CV 0.29, gap 0.36) | 0.52 |
| 16 | — | 0.60 (CV 0.02) | 0.60 | — | 0.52 (CV 0.06) | 0.51 |

m2 matches m1 within about 1 % in every cell (`results/analysis.txt`).

**Findings:**
1. **Two processes on one core's two hardware threads each run at 0.60 of full speed on Genoa (1.65× slower) and
   0.51-0.56 on Turin (1.8-1.95×).** This is SMT core sharing, measured directly. On Genoa it matches CARRY-1's
   bimodal 1.65-1.75× exactly.
2. **With more unpinned workers than physical cores, workers split into fast and slow:** 10-14 workers give a
   coefficient of variation of 0.20-0.29 and a gap of 0.31-0.45 between the fastest and slowest quartiles. Some
   workers get a core to themselves, others share one. **This is CARRY-1's speed lottery, reproduced under controlled
   conditions.** CARRY-1 and CTX-1 ran 14 unpinned workers on these 8-core machines.
3. **Up to 8 workers, pinned or not, every worker runs at full speed** (Genoa ratio ≥ 0.99, CV ≤ 0.018). The Linux
   scheduler spreads 8 or fewer processes across cores by itself. Pinning makes this guaranteed rather than incidental
   (criterion 4: pinning showed no measurable difference at 8 or fewer workers; it is kept because it costs nothing).
4. **With all 16 threads busy, workers are uniformly slow** (0.60, CV 0.02). Uniform slowness is fair between arms but
   costs 40 % of throughput per worker for a 2× worker count: only about 1.2× more total throughput than 8 workers, in
   exchange for the risk of finding 2.
5. **Instances of one type match:** m1 vs m2 single-worker throughput 25,228 vs 25,057 candidates/s (0.7 %), below
   the 5 % counterbalancing threshold. **Types differ a lot:** Turin is 1.43× faster than Genoa (35,864/s).
6. **Turin degrades a little at 6-8 pinned workers** (0.93), probably shared power or frequency limits. It still passes
   the 90 % criterion.

**Decision (frozen rule):** on all three machines, `physical` affinity with **8 workers**, one per physical core. It
meets every criterion: ratio ≥ 0.93, CV ≤ 0.022, CPU/wall 1.000, fast/slow gap ≤ 0.032.

## Stability at the chosen configuration

Eight concurrent LOCAL lifelong REIs per machine, pinned one per physical core. Each ran S0A then S1A at 10 s per task,
with CARRY-1's `run_session` unchanged and strict per-task exams.

| machine | attempts differing across the 8 replicates | L1-L3 solves per replicate (S0A; S1A) | probe spread within sessions | exam state changes |
|---|---|---|---|---|
| m1 (Genoa) | **0 of 148** | 8 ×8; 2 ×8 | 3.1 %; 4.4 % | 0 |
| m2 (Genoa) | **0 of 148** | 8 ×8; 2 ×8 | 4.4 %; 4.8 % | 0 |
| t1 (Turin) | **0 of 148** | **9** ×8; 2 ×8 | 8.7 %; 14.7 % | 0 |

- **CARRY-1, for comparison** (14 unpinned workers): 1.1 % of attempts differed across replicates, and 21 of 105
  session-runs were fast. At the calibrated configuration, all 24 replicates agree on every attempt within each machine
  type.
- **All sessions pass the adopted validity criterion:** every probe was within 10 % of its configuration's
  calibration median. Turin's in-session probe varies more (up to 14.7 %), so its validity flags would bind more often.
- **Turin solves one more S0A task than Genoa** (9 vs 8). Machine type changes results under wall-clock budgets.
- **Scope:** two sessions of tuned-on material. This shows that the calibrated configuration removes the variation
  CARRY-1 found on this material. It does not show zero noise everywhere. CTX-1b will measure its own replicate noise.

## Consequences (adopted)

1. **The standard Verda configuration:** CPU.16V.64G (Genoa, 8 physical cores), **8 workers pinned one per physical
   core** (`rei.bench.plan_affinity(8, 'physical', topology())`). Probes run at every session's start and end; the
   validity flags of `PLAN.md` apply.
2. **Never mix instance types within an experiment.** Turin is 1.43× faster and solves more. If an experiment spans
   machines, all are the same type, and arms are counterbalanced across machines anyway.
3. **Every runner records topology, affinity, probes, per-task timestamps and CPU time** (`rei.bench`). The CTX-1b
   runner uses the harness directly.
4. **Earlier results:** the experiments marked HIGH in `docs/audit/wallclock-exposure.md` ran with more unpinned
   workers than physical cores, or with arms at different times. BENCH-CAL measured that regime directly as the
   fast/slow split. Their records are unchanged and stay provisional until replicated under this configuration.
5. **SMT is no longer only a plausible explanation:** on this machine type, sibling sharing costs 1.65× and unpinned
   oversubscription produces exactly the fast/slow split. Whether CARRY-1's own instance had the same topology is still
   unrecorded. It was the same type in the same location, and every instance measured since has been Genoa with
   2 threads per core.

## Deviations

As recorded in `PLAN.md` before the run:
- an execution probe instead of a fixed REI replay;
- `siblings` instead of `logical`;
- the probe-size fix after the smoke test.

No other changes.

## Addendum (2026-12-19, later): one instance type can deliver different CPU generations

A later CPU.16V.64G instance in FIN-02, used for the REI-NATIVE measurements, was an **AMD EPYC 7B13 (Milan)**. The smoke
machine and both full-run machines here were Genoa (9654).
- So finding 5 ("instances of one type match") holds for Genoa instances only.
- The adopted standard now pins the CPU model, not just the type. Jobs check `lscpu` before timed work and stop on a
  mismatch (`docs/methodology.md`).
- This calibration is valid for Genoa. A Milan machine would need its own calibration before it is used for timed
  comparisons.
