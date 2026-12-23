# P6 VOCAB result: KEEP OFF (lifelong gain, but wrong fits rise); LIB-1 finding: LIB-BOUND is strongly positive

**Run:** code 4168682, measured against the default it branched from (main e1d975a, before COVER-4 and before TEACH).
- Machine: Verda CPU.16V.
- Duration: 295 minutes including the smoke.

**Records:** `results/` holds the verdict, environment, data hashes, run log, archive build metadata and the cascade
analyses of every lifelong arm. Raw rows are at `D:\Repos\rei-build\vp1\out\results\vocab-p6` (and `-smoke`).

**Rule:** frozen in `PLAN.md` before the run.

## Verdict (P6 vs BASE)

Cells are hidden-valid / wrong fits.

| set | BASE | LIB (naive archive) | REL8 (top-8) | P6 |
|---|---|---|---|---|
| dev592 S0 | 49 / 2 | 42 / 1 | 54 / 2 | 53 / 2 |
| dev592 S1 | 40 / 0 | 33 / 3 | 38 / 4 | **37 / 3** |
| dev592 S2 | 43 / 0 | 38 / 6 | 40 / 4 | **40 / 4** |
| dev592 S3 | 43 / 0 | 46 / 0 | 45 / 0 | 46 / 0 |
| dev83 | 20 / 10 | 17 / 7 | 21 / 9 | 21 / 10 |
| SM55 | 12 / 0 | 11 / 0 | 13 / 0 | 12 / 0 |
| lifelong (8 streams) | 1240 / 86 | – | – | 1267 / 88 |

| rule | outcome |
|---|---|
| no set lower | **FAIL** (S1, S2) |
| total higher | PASS (1447 → 1476) |
| single-shot wrong fits not higher | **FAIL** (12 → 19) |
| lifelong wrong fits not higher | **FAIL** (86 → 88) |
| unit gate | PASS |

**KEEP OFF.**

## Attribution (single shot, P6 vs BASE, per task)

| set | lost | won | P6 wrong fits | wrong fits calling a library entry | lost tasks where P6 returned a wrong library fit instead | wins calling a library entry |
|---|---|---|---|---|---|---|
| S0 | 1 | 5 | 2 | 1 | 0 | 5 |
| S1 | 4 | 1 | 3 | 3 | 3 | 1 |
| S2 | 3 | 0 | 4 | 4 | 1 | 0 |
| S3 | 2 | 5 | 0 | 0 | 0 | 4 |
| dev83 | 0 | 1 | 10 (as BASE) | 0 | 0 | 0 |

**Reading:**
- P6's gate works as intended for dilution. It offers archive entries on 22–61 of 148 tasks per group. The naive archive
  loses 7 tasks on S0, P6 gains 4.
- On dev592, 10 of P6's 11 new solves call a library entry.
- **The wrong fits are the problem.** Every dev592 wrong fit that P6 adds calls a library entry. In 4 of the 7 lost tasks,
  BASE had a correct solution, but the gated archive entry let the search fit the visible cases first with a program that
  does not generalize.
- An archive-entry fit should therefore be an alternative, not the automatic incumbent. VOCAB-P7 takes this up: a solve
  first runs without away entries; archive entries are a fallback, and compression admission decides what is home.
- The archives held 119–154 entries (`results/archive_*.pkl.json`).

## LIB-1 (lifelong; `experiments/LIB-1/PLAN.md` arms on the same 8 streams)

Hidden-valid = learning hidden-valid + cold + eval L3 + controls.

| arm | hidden-valid | wrong fits | exams (cold + L3 + controls) | learning hidden-valid | library |
|---|---|---|---|---|---|
| BASE | 1240 | 86 | 379 | 861 | 364 |
| P6 | 1267 | 88 | 393 | 874 | 373 |
| **LB (LIB-BOUND)** | **1324** | **65** | **409** | **915** | 340 |
| LBS (+ structural) | 1305 | 65 | 406 | 899 | 307 |
| CM (CONSOLIDATE-MEM) | 1237 | 96 | 354 | 883 | 561 |
| ALL | 1304 | 66 | 407 | 897 | 546 |

LIB-BOUND, against BASE:
- **Families:** every one is up: S0 +31, S1 +12, S2 +20, S3 +21.
- **Wrong fits:** 21 fewer.
- **Exams:** +30 in total. Per stream: +8, +3, +8, +1, +5, +4, +3, −2.
- **Controls:** at most −1 per stream.
- **Learning solves:** up on every stream.

LIB-1's frozen rules:
- **Adopt-safe narrowly fails.** "No stream more than 1 below" fails on one stream: ZYXW has exams −2, although its
  hidden-valid total is only −1.
- The determinism replicate has not run.
- **Improvement:** +30 exams, against a ≥ +3 threshold.
- **Interference control:** the library is smaller (340 vs 364), and learning solves are not lost.

Strictly, LB is therefore not yet adoptable under LIB-1's rule. It is the strongest lifelong result of this line, and a
replicate (`verda_lib1.sh replicate`) plus a confirmation on the current main default are the obvious next step.

Other arms:
- **Structural retrieval (LBS)** adds nothing over LB.
- **CONSOLIDATE-MEM (CM)** hurts: −3 hidden-valid, +10 wrong fits, 561 library entries.
