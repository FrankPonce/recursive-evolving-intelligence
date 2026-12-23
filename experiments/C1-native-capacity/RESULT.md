# C1 (diagnostic C): native REI at matched wall-clock allowances

Run 2026-12-19 on Verda (AMD EPYC 7B12, CPU.16V.64G, FIN-01).
- 113 min. Development diagnostic on tuned-on material, not a pre-registered experiment.
- The runner (`run.py`) was committed before the run. A Verda smoke ran first (3.4 min), followed by early and mid-run
  liveness checks.
- Results: `results/c1.json`; smoke: `results/verda-smoke.json`.

**Process note.** Two earlier launch attempts never started: a shell syntax error in an inline remote command. The second
of them sat idle for about 90 min before an early check found it, and it was deleted by hand. Remote steps are now
committed scripts, and the launcher detects a dead job within about 30 s.

## Design

- **Arms:**
  - `python`: the reference REI as earlier experiments ran it;
  - `native`: native forward enumerator, native reference execution including strict-v1, native pool builds, concept
    memo; all exact (WORK-1).
- **Budget:** both arms get 10 s of real wall clock per task. The native arm's work meter only counts.
- **Stream:** the CTX-1 stream, 7 sessions (S0A S1A S2A S0B S3A S1B S2B), LOCAL lifelong REI. CARRY-1's `run_session`
  with strict per-task exams.
- **Replicates:** 3 per arm, each pinned to its own physical core, all 6 concurrent on one machine.

## Results

**All three replicates of each arm are identical:** same rows, libraries and counts, even under wall-clock budgets. With
pinned cores and matched load (the BENCH-CAL configuration), this setup has no replicate noise.

| measure | python | native | difference |
|---|---|---|---|
| L1-L3 per session (S0A … S2B) | 8, 2, 5, 8, 8, 1, 3 | 8, 2, **6**, 8, 8, **4**, 3 | S2A +1, **S1B +3** |
| L1-L3 sessions 2-7 | 27 | **31** | **+4 (+15 %)** |
| cold starts (returning contexts) | 11 | 12 | +1 |
| controls (all sessions) | 21 | 22 | +1 |
| library entries at the end | 63 | 65 | 39 shared, **26 native-only**, 24 python-only |
| solved by (L1-L3) | bidir 19, macfac 7, deduce 5, conceptgraph 4 | bidir 21, deduce 8, macfac 6, conceptgraph 4 | |
| exam state changes | 0 | 0 | |
| wall time for the stream | 6,554-6,611 s | 5,823-5,840 s | native stops early on solved tasks |

**Realized work.** The native arm performed **14,324 reference seconds** of work (rates `rome-7b12-2`) in 5,830 s of wall
time: **about 2.5× the Python path's reasoning in the same time.**
- 40.8 M candidates generated and 91 M reference executions; 80 M of those ran natively, 28.5 M in Python.
- 75 k concept memo hits.

## Reading

- **Speed became acquired capability.** The S1B gain is the learning cascade CARRY-1 found: S1-B-L0-09 is solved only
  with more search per unit of time, and what REI learns from it unlocks three later solves (S1-B-L1-02, L2-04, L3-04).
  - In CARRY-1 that came from lucky scheduling on a fast core.
  - Here it comes from REI's own efficiency, and it is reproducible: 3 of 3 replicates.
- **The learning trajectories diverge.** The final libraries share only 39 of about 64 entries. More search finds
  different first solutions, and consolidation builds a different vocabulary from them. Faster search changes what REI
  learns, not only how many tasks it solves.
- **Size and scope.**
  - This is one stream of tuned-on material at one budget. The effect is +4 L1-L3 solves, +1 cold start and +1
    control. It is a diagnostic, not a claim.
  - The native arm is still only about 1.7-2.5× faster end to end (WORK-1 timing). REI-best's Complete/Factorial
    enumerators, deduce and backward search are still Python.
  - Whether larger speedups produce proportionally larger acquisition gains is open.

## Next

- Replicate C on fresh material within an experiment that is designed for it, rather than reusing this stream.
- Continue native migration of the remaining hotspots.
- Measure C again at each step.
