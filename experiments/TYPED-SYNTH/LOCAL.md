# TYPED-SYNTH: local checks (laptop, Python reference, one process; 2026-12-21)

These are not the measurement. The measurement is `verda_typed_synth.sh` with the frozen rule in
`docs/research/typed-synth-design.md` section 2.

**String dev set, single shot, work 10 s** (`local_single.py`; `results/local_strings_10s.json`):

| arm | hidden-valid | wrong fits | solved via POLY |
|---|---|---|---|
| single-shot default | 24 / 30 | 5 | 0 |
| + POLY | 24 / 30 | 5 | 6 |

POLY solved reverse, length, first / last char and drop first / last by exact cross-type reuse of preloaded corpus
procedures. The search finds these anyway, so the solves are identical. This matches the stated expectation: single-shot
reuse sources are the preloaded corpus only.

**Trajectory smoke** (`traj.py --limit 8 --secs 1`; `results/local_traj_smoke.json`):
- 8 integer learning tasks, then 4 string tasks.
- Both arms 2 / 4 hidden.
- In the POLY arm, 2 string solves came via POLY, 1 from a procedure learned on integers in the same trajectory: the
  integrated path, end to end.

**Unit gate (local, `REI_BACKEND=python`):** 38 tests OK (`test_poly`, `test_seqtypes`, `test_lang_str`,
`test_profiles`, `test_to_python`, `test_packing`, `test_import_order`).

**Not run locally:** `bench_mode` needs the native build, which is not built on the laptop.

## Verda result (f6a4ecf; Turin 16V, run by the main session after a clean smoke; `results/verda/full`)

**Single shot, work 10 s, verdict KEEP OFF** (frozen rule 2 fails: no set is higher; rules 1, 3 and 4 hold).

| set | default (hidden-valid / wrong fits) | + POLY (hidden-valid / wrong fits) | solved via POLY |
|---|---|---|---|
| dev592 | 175 / 2 | 175 / 2 | 23 |
| dev83 | 20 / 10 | 20 / 10 | 7 |
| SM55 | 12 / 0 | 12 / 0 | 0 |
| strings | 24 / 5 | 24 / 5 | 6 |

- 0 errors and 0 compiled disagreements.
- POLY uses slightly fewer work units.

**Int → string trajectory (descriptive):**
- exam hidden-valid 16 → 17 (win: `str-upper`; no losses);
- wrong fits 4 = 4;
- 10 exams solved via POLY, 6 of them by procedures learned on integers;
- library 56 vs 51 entries.

**Next:** the lifelong screen (`experiments/TYPED-SYNTH/lifelong.py`, `verda_lifelong.sh`), whose frozen rule is in
`docs/research/typed-synth-design.md` section 4.

## Verda lifelong result (6f971c6; Turin 32V, 16 workers, after a clean smoke; `results/verda-lifelong/full`)

**Verdict: POLY KEEP OFF, TYPED-DEDUCE KEEP OFF.** Rule 1 fails for both. Hidden-valid / wrong fits:

| arm | total | S0 | S1 | S2 | S3 | int → str | str → int | int → state |
|---|---|---|---|---|---|---|---|---|
| L | 182 / 13 | 38 / 2 | 27 / 2 | 34 / 2 | 34 / 1 | 16 / 4 | 28 / 2 | 5 / 0 |
| L+P | 182 / 11 | 38 / 2 | 26 / 2 | 34 / 1 | 35 / 0 | 17 / 4 | 28 / 2 | 4 / 0 |
| L+P+TD | 183 / 10 | 38 / 2 | 26 / 2 | 34 / 1 | 35 / 0 | 18 / 3 | 28 / 2 | 4 / 0 |

**What decides the verdict.** The two losses that fail rule 1 (S1 −1 and int → state −1) are budget displacement, read
from the row fields:

| task | L | L+P | L+P+TD |
|---|---|---|---|
| `S1-B-L0-08` | deduce, total 1.006 reference s | no fit, full allowance spent (1.00e12 units) | same as L+P |
| `SM0-D1-parity-C1` | bidir, 1.56 s | no fit, full allowance spent | same as L+P |

- POLY found nothing in either solve.
- The wrapper passes the remaining time (`seconds` minus POLY's spend) to REI's plan. Every stage's fractional share
  therefore shrinks: deduce's cap goes from 1.0 s to at most 0.95 s.
- So these early-share solves miss their stage, and the rest of the budget does not recover them.

**What POLY added:**
- correct partial reuse (HOLE-1) on integer tasks where L had a wrong fit: `S3-B-L0-04`, `S2-A-L0-04` (`partial:pred`);
- new solves `S2-A-L0-11` and `S2-A-L0-12` (`partial:fn`);
- in the int → str trajectory, `str-upper`. With TD also `str-letters_only`, which was a wrong fit in L.

The S2A stream differs in 8 tasks in both directions (+4 / −4). Those are different learning histories, not
displacement; for example `S2-A-L1-08` ends unexhausted with no fit.

## Verda lifelong run 2, fix 1 (400f6e2; Turin 16V, 8 workers, after a clean smoke; `results/verda-lifelong2/full`)

**Verdict: POLY KEEP OFF, TYPED-DEDUCE KEEP OFF.** The projection was exact, but rule 1 fails on one unit
(int → state). This was the last iteration; it goes to the owner with the other near-misses.

| arm | total | S0 | S1 | S2 | S3 | int → str | str → int | int → state |
|---|---|---|---|---|---|---|---|---|
| L | 182 / 13 | 38 / 2 | 27 / 2 | 34 / 2 | 34 / 1 | 16 / 4 | 28 / 2 | 5 / 0 |
| L+P | 184 / 11 | 38 / 2 | 27 / 2 | 34 / 1 | 35 / 0 | 17 / 4 | 29 / 2 | 4 / 0 |
| L+P+TD | 185 / 10 | 38 / 2 | 27 / 2 | 34 / 1 | 35 / 0 | 18 / 3 | 29 / 2 | 4 / 0 |

**Determinism:** L's rows are identical to run 1's (1,447 / 1,447), across machines (32V with 16 workers vs 16V with
8 workers).

**Why int → state still loses `SM0-D1-parity-C1`: learning history, not displacement.**
- In L, bidir solved it at 1.56 s with a program that calls `d_l5e330b32`, a library entry consolidated from L's own
  integer-phase solutions (row field `calls_learned`).
- In L+P, POLY answered 59 of the 296 integer learning tasks by reusing stored procedures. Examples: exact reuse of
  corpus programs, partial `fn` / `pred` holes, one composition.
- So L+P's solutions differ, and consolidation built a different library: 49 entries vs L's 56, and a pool of 76 vs 80.
- With fix 1, bidir has L's cap. Without that entry, bidir does not reach parity within its share, and the solve ends
  with no fit at the full allowance.

The other int → state change is a POLY win: `SM0-D6-random3x2s11-C1`, solved by `partial:fn` in both arms.
