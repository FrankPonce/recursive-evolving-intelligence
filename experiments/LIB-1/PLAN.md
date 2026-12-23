# LIB-1: batched integration evaluation of LIB-BOUND, structural retrieval (RELATE-1) and CONSOLIDATE-MEM

**Status:** plan with decision rules fixed before any result (2026-12-20). Development material only.

**Base:** REI's new defaults (DECOMPOSE on every solve and STORE_TRANSLATE; `rei/defaults.py`), native2, accounting
v7, 10 reference seconds. Development rotations S0-S3: XYZW, ZWXY, YZWX, WXYZ × 8 sessions.

| arm | flags |
|---|---|
| BASE | the new defaults |
| LB | + `--lib-bound`: bounded active vocabulary, probation, demotion, incumbent reserve 0.4 |
| LBS | + `--lib-bound --lib-structural`: LB with RELATE-1 structural ranking |
| CM | + `--consolidate-mem`: library abstractions over stored memories, private dependencies |
| ALL | + all three |

## Decision rules (per mechanism, against BASE; exam hidden-valid = cold + eval L3 + controls)

- **Adopt-safe:**
  - exams ≥ BASE in total;
  - no stream more than 1 below;
  - controls not lower by more than 1 per stream;
  - determinism replicate identical.
- **Improvement:** adopt-safe, and ≥ +3 exams in total.
- **Interference control (LIB-BOUND's purpose):**
  - LB's library and memory growth is reported against BASE;
  - the median number of operators offered per solve must be lower under LB;
  - LB must not lose learning solves by more than 2 per stream.
- **CONSOLIDATE-MEM's mechanism evidence:**
  - memory-dependent entries created (`ctx['consolidate_mem']['admitted']`) ≥ 5 in total;
  - ≥ 3 later hidden-valid solves calling them (directly or transitively);
  - maximum library depth reported.
  - Fewer than 5 entries makes it inconclusive.
- **ALL:**
  - reported against the best single arm;
  - combinations are adopted only if ALL ≥ the best single arm (no interference).

**Caveats** (as in LANG-2b Stage B): the four streams are rotations of the same families. They are not independent
samples, and they add no family diversity.

**Run:** `bash experiments/LIB-1/verda_lib1.sh` (5 arms × 4 streams), and `... replicate` for the determinism check
of the adopted arm(s).
