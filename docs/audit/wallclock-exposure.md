# Wall-clock exposure audit (2026-12-19)

**Why.** CARRY-1 showed that REI's wall-clock budgets make results depend on how fast a process happens to run:
- on a shared Verda machine, sessions ran either fast or about 1.7× slower;
- one slow or fast session moves an arm total by 3 or more solves.

**The question for every earlier result:** could the compared arms have run under different load, by an amount that
matters next to the effect?

**What this file is:**
- A read-only audit. No result record is changed.
- Records stay as written. This file separates **provisional** results (exposed) from those whose design already
  controls the problem.
- Prepared for the publication-readiness audit.

**Method:**
- For every experiment under `experiments/`, and the imported ledger rows that state their conditions, I read the
  PLAN, RESULT and runner and recorded where it ran, workers, budget type, arm scheduling, replicates and headline
  effect.
- An independent subagent read the sources. I spot-checked the claims below that carry the most weight: LIFE-1's
  fresh baseline, DEV-1's corrected rerun, STUDY-1's 5 processes, ADMIT-1's arm-major job list. All four were as
  reported.

**Exposure ratings:**
- **HIGH:** compared arms could have experienced systematically different load, and the effect is comparable to a speed
  effect.
- **MEDIUM:** concurrent with plausibly similar load but a single run, or an effect close to its threshold.
- **LOW:** deterministic budgets, shuffled or interleaved arms, or an effect far larger than any speed effect.
- **UNKNOWN:** conditions not recorded.

## Experiments produced in this repository

| id | where, workers | budget | arm scheduling | reps | headline effect | exposure | reason |
|---|---|---|---|---|---|---|---|
| R0 | local, 1 process | deterministic counts (CPU ceiling 1,200 s) | sequential, one process | 1 (+1 under load) | exact reproduction | LOW | counts are deterministic; the loaded run hit the ceiling and is recorded as such |
| ISO-1 | local, then Verda shards | counted candidates | mixed machines | 3 seeds | headroom +0.118 / +0.126 AUC | LOW | deterministic coverage |
| ISO-2 | Verda | work units | different machine types | 2 × 3 seeds | no arm beats V10 | LOW | judged values deterministic (EXPERIENCE's proposal stream reads step CPU) |
| A1-1/2/3 | local | none (inference) | one invocation | 1 | e.g. A1-2 33 vs 28 of 71 | LOW | no time budget in the outcome |
| AB-1 | local, 18 workers | 10 s wall | arms shuffled into one pool per level | 1 | recursive − onestep +7 (7/0); primary failed by 1 | MEDIUM | load matched by shuffling, but 18-way oversubscribed, single run, missed by 1 |
| **AB-2** | local, 18 workers | 10 s wall | shuffled per level | 1 | **P2 +31 (31/0)**; P1 +5 vs +6 needed | **LOW (P2)** / MEDIUM (P1) | P2 large and one-sided under shuffled load |
| DEV-1 (corrected) | local; original 5 workers, corrected 4 | 10 s wall | **REI arms rerun at another time with 4 workers; AB-2 arms keep their original 5-worker rows** | 1 | `Rei` 49 vs 44 (+5) | **HIGH** | headline crosses two runs with different concurrency |
| DEV-2 (corrected) | local, 4 | 10 s wall | all arms in one run | 1 | library +11 (11/0); policies 0, −2 | MEDIUM | same run; policy differences noise-sized |
| DEV-3 | local, 5 | 10 s wall | family-major; some M1 arms start a wave later | 1 | named − inline +4 at L3 (4/0) | MEDIUM | close to one session's speed swing; now REI's default |
| DEV-4 | local, 5 | 10 s wall | family-major | 1 | +1; decompose-v1 solves 0 | MEDIUM | RESULT itself attributes the +1 to timing; the 0-solve finding is structural |
| LIFE-1 | local; lifelong 1 process, fresh rows reused from the DEV-1/2 corrected runs (4 workers) | 10 s wall | **arms from different runs, times and concurrency** | 1 | lifelong − fresh −21 (5/6 negative) | **HIGH** | cross-run; per-curriculum differences speed-sized |
| LIFE-2 | local; fresh 3-worker pool, lifelong 2 processes | 10 s wall | separate runs | 1 | decisive relevant − fresh −8; ±44, −52 | **HIGH (−8)** / LOW (±44, −52) | the decisive −8 is cross-run |
| ORACLE-1 | local, 1 process per family, 3 at a time | 10 s wall | conditions sequential in one process | 1 | B − A +59; D − A +103 | LOW (MEDIUM for C − A −2 and D's 4-task margin) | very large effects |
| LANG-1 | local, concurrency not recorded | 10 / 120 s wall | — | 1 | class counts | MEDIUM | borderline concepts speed-dependent |
| SCREEN-1 | local, 5 | 10/30/120 s wall | strategies queued together | 1 | inclusion at exactly the threshold (dec1 2) | MEDIUM | threshold decisions |
| STUDY-1 | Verda, 3 machines, **5 processes on 16 vCPUs** | 10 s wall; study 120 s | same machine, very unequal arm lengths | 1 | D − A −3; B − A −5 | MEDIUM | unequal lengths; 5 processes makes core sharing less likely (topology not recorded) |
| ADMIT-1 part 1 | Verda, ≤ 14 planned (runner default 15), actual not recorded | 10 s wall | **56 jobs submitted arm-major** | 1 | active library −5 to −7; relevant vs random 17 vs 18 | **HIGH** | arms occupy different time windows |
| ADMIT-1 part 2 | Verda, 8 jobs | 10 s wall | 4 long chains + 4 short FRESH jobs (CTX-1's structure) | 1 | C-D − FRESH −7 (decisive) | MEDIUM | bias direction favors lifelong arms; three identical arms scored identically, suggesting low noise at this load |
| CTX-1 | Verda, 14 on 16 vCPUs | 10 s wall | FRESH ran in the first, most crowded 24 min; no per-task timing | 1 | vs FRESH +10/+11 | **HIGH** | annotated after CARRY-1 |
| CARRY-1 | Verda, 14 on 16 vCPUs, not pinned | 10 s wall | 9 chains + 42 single jobs | 3 | E − A +0.33 (null) | **HIGH** (self-diagnosed) | the null is measured under the speed lottery it found; effects of about 3 or less could be masked |

## Imported results (as recorded by their sources)

| id | conditions | headline | exposure | reason |
|---|---|---|---|---|
| **PROP-1A** (-C, -EXT) | laptop, 12 workers, 10 s wall, **pre-run load gate, throughput probe, in-run sentinel** (0.94, 0.966); shuffled job list | 359 → 611 of 800 (261/9); 46 → 99 of 166 (53/0) | **LOW** | shuffled, machine health gated, effect far beyond speed effects |
| CA2 (-C) | laptop, 12 workers, 10 s wall, shuffled | +9 of 60 (9/0) | LOW | shuffled, one-sided |
| E1 / E2 / E5 | counted trials | +1.02 deep tasks; Heaps 0.45 vs 0.17 | LOW | counted budgets |
| A0-B2, A0-B3 | counted expansions / exact counts | recall −48.9 %; exact reproduction | LOW | deterministic |
| Pilot 1 §49.1 | local, 6 workers, CPU-time budget, load 71-76 % | optimizers "won by searching less" | LOW | R0 reproduced the deterministic counts in a quiet run |
| EXT-2 | REI on Verda at 20 s, workers not recorded; Qwen on a GPU | 38 vs 53 of 120 | UNKNOWN | concurrency not recorded; compute unmatched by design |
| other imported rows (H28, RS1, OB1, OURO-0, IE-1/2, STAGED-1, REACH-1A, M4A, G3, E0-a, M2, R1-rep, PROP-0, CUMULUS; REI II rows) | not recorded in the ledger | — | UNKNOWN | sources not audited here |

## Most at risk

1. **CTX-1**, every comparison with FRESH (already annotated).
2. **LIFE-1 −21** and **LIFE-2's decisive −8.** The lifelong and fresh arms came from separate runs.
3. **DEV-1 corrected +5.** REI arms were rerun with different concurrency from the AB-2 rows they are compared with.
4. **ADMIT-1 part 1.** Its arms were submitted arm-major.
5. **CARRY-1's null.** It cannot exclude effects of about 3 solves or less.
6. **MEDIUM:**
   - DEV-3 (REI's current default, +4);
   - STUDY-1's small negatives;
   - AB-1's and AB-2 P1's 1-task misses;
   - SCREEN-1's threshold inclusions.

**Least exposed:** AB-2 P2, ORACLE-1's main gaps, PROP-1A and CA2. Their arms were shuffled or interleaved, and their
effects are very large and one-sided. These are the strongest candidates for the corrected-infrastructure replications
the advisor prioritized, alongside CTX-1b.

## Conditions missing from the record

- **Concurrency:**
  - ADMIT-1's worker count;
  - how many LANG-1 processes ran at once;
  - SCREEN-1's and DEV-4's worker counts in their outputs;
  - whether LIFE-2's runs overlapped;
  - background load during LIFE-1;
  - REI's concurrency in EXT-2.
- **Hardware:** no local CPU model or core count in any experiment, and no Verda core topology anywhere.
  - The owner's laptop is a 13th-gen Intel Core i5-13500HX (14 cores, 20 threads; Windows reports a 2,500 MHz
    clock).
  - On 2026-12-19 its throughput fell about 2.5× within hours, with no code change. This is consistent with a power
    or thermal limit; the measurements are in `HANDOFF.md`.
- **Background load:** recorded only by the imported PROP-1A and Pilot 1 runs, which had a load gate.
- **Per-task timing:**
  - absent in CTX-1;
  - AB-1/AB-2's in-repo results are aggregates (rows outside git);
  - DEV-1/2/3, LIFE-2's fresh arm, ORACLE-1, ADMIT-1, STUDY-1 and SCREEN-1 keep per-task `wall`.
  - For the runs that keep `wall`, a post-hoc speed index like CARRY-1's (wall of deduce solves common to all runs) is
    feasible without rerunning anything.

## Recommended handling

- Mark the HIGH rows "provisional, wall-clock exposed" in any paper draft. Do not cite them as evidence until they are
  replicated under BENCH-CAL conditions.
- Compute post-hoc speed indices for the exposed runs that keep per-task wall (cheap, no compute).
- Replicate under the calibrated infrastructure, in the advisor's order: PROP-1A, AB-2, then CTX-1b.
- Every future runner records the CPU model, topology, worker count, affinity, per-task timestamps, CPU time and a speed
  probe (BENCH-CAL).
