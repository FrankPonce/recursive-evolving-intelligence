# CONST-1 Stage A result (development static screen, accounting v6)

**Labelled:** development material only (dev9 io, S0A-S3B, all 592 tasks, every level). Accounting **v6** (rates
rome-7b12-2): the code at a0c6084 predates v7's merge into main (8cb096e onward). Python reference backend, 10 s
allowance, one fixed pre-task state per task, each task in its own exam.

**Run:** Verda CPU-TURIN.64V.256G (AMD EPYC 9655), 64 workers, 27 min, launched by the main session. The archive had no
git metadata (`commit-*.txt` = no-git); the main session states it ran a0c6084.

**Rule:** `docs/research/const-1-proposal.md` §6, frozen before any screen result, applied by `gates.py` exactly as
written. Counts: `results/stageA-v6/gates.json` and `results/stageA-v6/full/analysis.json`. Raw rows stay outside git.

## Verdict

| gate | verdict | numbers |
|---|---|---|
| I. Integrity | **pass** | B0 vs OFF 592/592 identical; exam fingerprints unchanged in all 18 arms; max overshoot 0.86 × 10⁸ units (bound 10.6 × 10⁸); 592/592 tasks in every arm; determinism replicate K-SABC 148/148 identical |
| II-A compact literals | **pass** | K-SA vs K-S net +3, K-A vs B0 net +4, no regression in either; units-to-solve where the program holds a constant ≥ 10: 0.55× (K-SA vs K-S, 15 tasks), 0.50× (K-A vs B0, 11 tasks) |
| II-B data-derived constants | **pass (at threshold, see caveat)** | K-SB vs K-S net +2 exactly; WF delta +1 against K-S (11 vs 10) |
| II-C constraint induction | **pass** | K-SC vs K-S net +11, no regression, WF 10 → 2; median hypotheses per stage run 1,175 → 0; stage share exhausted on 12 → 0 tasks |
| II combined (K-SABC) | **pass** | H 130 vs max(B0 114, B1 126): **+4**; per stream against B1: S0 0, S1 +2, S2 +2, S3 0 (2 positive, none negative); WF vs B0 −5 (2 vs 7); losses vs B0 0 (bound 5.7) |

**All CONST-1 gates pass, so the mechanisms go to Stage B (trajectories) under LANG-2b §5.2's rules.**

## Table (H hidden-valid / WF visible-fit hidden-wrong, of 592)

| arm | H | WF | S0 | S1 | S2 | S3 |
|---|---|---|---|---|---|---|
| B0 incumbent | 114 | 7 | 32 | 26 | 29 | 27 |
| B1 DECOMPOSE | 126 | 7 | 36 | 29 | 31 | 30 |
| K-A | 118 | 7 | 34 | 27 | 29 | 28 |
| K-S (stage control) | 115 | 10 | 33 | 29 | 28 | 25 |
| K-SA | 118 | 10 | 35 | 29 | 28 | 26 |
| K-SB | 117 | 11 | 33 | 28 | 29 | 27 |
| K-SC | 126 | 2 | 34 | 30 | 33 | 29 |
| **K-SABC** | **130** | **2** | 36 | 31 | 33 | 30 |
| B1+K-SABC (reported) | **138** | 2 | 38 | 33 | 35 | 32 |

## Readings

- **C is the mechanism.** Constraint solving instantiates only the solutions: the median stage run constructs 0
  hypotheses (most tasks have none), against 1,175 for generate-and-test.
  - It never runs out of its share.
  - It solves 61 tasks by the const1 route, **61 of 61 hidden-valid**: no overfitting.
  - It also removes deduce's own wrong fits (B0's 6 deduce WF → 1), because a correct constant solution now comes first.
- **The WF guard on B and A** (flagged by the main session).
  - Generate-and-test (K-S) raises wrong fits from 7 to 10, and K-SB has 11. All of the extra ones are const1-route
    coincidences, for example `take k` with a domain constant that fits the visible cases only.
  - The frozen A and B gates compare against K-S, so their WF guard is relative to an already elevated control. B passes
    as written (+1 against K-S, ≤ +2), at the minimum net of +2.
  - B alone is therefore **not recommended for adoption**: its WF stays 4 above B0. Its value appears only with C:
    K-SABC − K-SC = +4, at WF 2. The combined gate, whose WF guard is against B0, passes with WF 2.
- **A** helps where constants are large. Units-to-solve is about halved on tasks whose programs hold a constant ≥ 10.
  B0's 16 such programs have median 15 nodes as written, 5 in compact form.
  - Effects on solves are small: +3 and +4.
  - Dev L0-L3 tasks rarely need large constants, so A's real test is construction under large constants (LANG
    concept tasks, I1+CONST).
  - No K-SABC program's expanded form exceeds the caps, so no learned program would have been skipped.
- **Against B1 per task:** K-SABC gains 14 and loses 10. The losses are tasks DECOMPOSE's schedule solves and the
  incumbent schedule does not, which is why the combination with B1 is the strongest arm.
- **Additive with the schedule:** B1+K-SABC = 138, +12 over B1 with 0 losses and gains in all four streams. That
  interaction is reported, not gated.
- **Construction cost:** units-to-solve on commonly solved tasks is unchanged (K-SABC vs B0 median ratio about 1.0). The stage costs
  almost nothing when it finds nothing.

## Caveats

- **Development material:** these sessions are tuned-on, and development is easier than F (CPS-FULL). Benefit claims
  need sealed material. Stage A licenses only Stage B.
- **Accounting v6;** Stage B runs under v7.
- **Margins:** the combined margin (+4 over B1) is one task above the gate. The stream rule holds with two streams at
  0.
