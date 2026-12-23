# LIB-BOUND confirmation on the current main default: KEEP OFF by one condition (owner decision pending)

**Run:** code 2e7d90d (`claude/libbound-confirm`, main b3c76dc + the REI_LIB_BOUND switch).
- Machine: Verda Turin 16V.
- Duration: 68 minutes including the smoke.

**Records:** `results-confirm/` holds the verdict, environment, data hashes, unit log, run log and the cascade analyses of
the three lifelong arms. Raw rows are at `D:\Repos\rei-build\lbc\out\results\lib1-confirm` (and `-smoke`).

**Rule:** frozen in `CONFIRM.md` before the run.

## Verdict

| condition | outcome |
|---|---|
| exams ≥ BASE in total (379 → 409) | PASS |
| **no stream more than 1 exam below** | **FAIL** (ZYXW 51 → 49) |
| controls not lower by more than 1 per stream (237 → 231; at most −1 per stream) | PASS |
| determinism replicate identical (LB = LB_rep, every solve row) | PASS |
| improvement: exams ≥ BASE + 3 | PASS |
| median operators offered per learning solve lower (11 → 10) | PASS |
| learning hidden-valid not lower by more than 2 per stream (861 → 915; every stream up) | PASS |
| lifelong wrong fits not higher (86 → 65) | PASS |
| single shot not lower on any set: dev592 181/2, dev83 24/6, SM55 36/1, identical in both arms | PASS |
| single-shot wrong fits not higher | PASS |
| unit gate | PASS |

**KEEP OFF** under the frozen rule. The main session has put the adopt-despite-ZYXW decision to the owner, and no
default changes until that decision is relayed.

**The lifelong rows equal P6's run.** All 16 BASE and LB stream files have the same solve rows as P6's run on e1d975a.
The cascade's lifelong (CTX) path is unchanged between e1d975a and b3c76dc: TEACH is not active with CTX, and COVER-4 /
MH2V are single-shot mechanisms. This run therefore replicates P6's LIB-1 numbers exactly, as well as confirming them on
the current default.

## What happens on ZYXW (from the rows)

ZYXW's exams: BASE has 5 hidden-valid solves that LB does not; LB has 3 that BASE does not (net −2).

| session | task | phase | BASE | LB |
|---|---|---|---|---|
| 3 | S2-B-L3-14 | cold | conceptgraph-v1 at 9.35 s, memory d_m22035fef65 | not found (10 s) |
| 4 | S3-A-C-02 | control | deduce at 0.96 s, no library or memory | not found (10 s) |
| 6 | S0-B-L1-08 | cold | decompose-v1 at 7.70 s, memory d_m0ae2a8ef48 | not found (10 s) |
| 6 | S0-B-L3-04 | eval | conceptgraph-v1 at 9.16 s, memory d_m2c41d4e19d | not found (LB solved this task in the cold phase instead, with memory d_m9bd62e7640) |
| 7 | S3-B-L1-07 | cold | decompose-v1 at 8.25 s, memory d_m0ae2a8ef48 | not found (10 s) |
| 6 | S0-B-L1-06 | cold | not found | decompose-v1 at 4.87 s |
| 6 | S0-B-L3-04 | cold | wrong fit (bidir) | conceptgraph-v1 at 8.77 s, memory d_m9bd62e7640 |
| 6 | S0-B-L3-07 | eval | not found | bidir at 7.26 s, memory d_m4bca246273 |

There are two causes, both visible in the rows.

### 1. Learning-history divergence decides which memories exist
- The four memory-based losses use memories that never exist in LB's store: d_m0ae2a8ef48, d_m22035fef65 and
  d_m2c41d4e19d never appear in any LB row.
- Their ids are the program hashes of BASE's learning solutions:
  - S3-A-L1-07 (session 4): LB solved it, but with a different program (d68f81b9bf3f, not 0ae2a8ef483d);
  - S0-A-L2-04 (session 2): LB solved it with a different program, 9bd62e7640c5. That program's memory then gave LB its
    S0-B-L3-04 cold win;
  - S2-A-L2-09 (session 0): LB did not solve it.
- The streams first diverge at solve 18 of session 0 (S2-A-L1-07, which LB did not learn).
- **This is not "the bound hides a needed entry".** The needed entry was never created, because LB learned different
  programs. The same mechanism produces LB's wins.

### 2. The incumbent reserve splits the allowance even when nothing was cut
`libbound.solve` always runs the bounded phase with 60 % of the allowance, then the full vocabulary with what is left.
- All four memory-based losses were BASE solutions found after 7.7–9.4 s. Neither LB phase can reach that point.
- In three of them, the operators offered were the same in BASE and LB (4 = 4). The bound removed nothing, yet the solve
  was still split.
- The control loss is the same effect for deduce: BASE's deduce needed 0.96 s of its 1.0 s share. Under LB, deduce gets
  0.6 s in the bounded phase and 0.4 s in the reserve phase, and finds it in neither.

Across all 8 streams, LB loses 29 exams and wins 59:
- 17 of the 29 losses were BASE solutions found after 6 s, which a 60 % phase cannot reach;
- 16 solves lost overall (learning and exam) were BASE deduce solutions.

## A small fix exists (not applied; no default changes)

Run `libbound.solve` as ONE phase with the whole allowance when the bound cut nothing: the selected abstractions equal
the context vocabulary, and the selected procedures equal the default activation set. Split only when something was
actually removed. P6's `vocab.solve_ctx` already does this.

This removes cause 2 for uncut solves, including the deduce-share and late-solve losses above. Cause 1 is the nature of
lifelong learning and goes both ways.

This would be a new mechanism version (LIB-BOUND v2). It needs its own frozen-rule run, together with or after the
owner's decision; it is not a reinterpretation of this result.
