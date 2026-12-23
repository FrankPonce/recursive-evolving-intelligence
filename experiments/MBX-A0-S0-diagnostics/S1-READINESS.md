# MBX-S1 readiness: static verdict from S0 (2026-12-20; LABELLED DIAGNOSTIC)

**Question** (Astra, 02:00 decisions): is there a case for a *learned* strategy controller (MBX-S1)? It must beat the
strongest fixed schedule, not the incumbent. If one fixed schedule dominates, the outcome is to adopt that schedule
after independent validation, not to build a learned controller.

**Verdict on the static S0 data: NO-GO for a learned S1 controller. DECOMPOSE dominates.** The next step is to
validate DECOMPOSE as a fixed schedule, on independent material. The S0 cascade can still reopen S1 (section 3).

Data: S0 static, development (64 binding tasks) and spent F (235), native2, accounting v6, equivalence gate passed
(`RESULT.md`, `results/{DEV,F}/analysis.md`).

Schedules (DEDUCE, BIDIR, FORWARD shares; BESTD plan):
- FIXED (incumbent): 0.2, 0.3, 0.2; macfac 0.25 / conceptgraph 0.15 / decompose 0.60.
- DECOMPOSE: 0.1, 0.2, 0.2; macfac 0.1 / conceptgraph 0.1 / decompose 0.8.

## 1. Astra's criteria against the static data

| criterion | development | F | met? |
|---|---|---|---|
| **gains beyond the best static allocation** (per-task oracle minus DECOMPOSE, hidden-valid solves) | 18 − 17 = **1** (1.6 %) | 68 − 65 = **3** (1.3 %) | **no**: an optimistic upper bound, before a controller's errors and costs |
| task-level schedule heterogeneity (tasks where schedules disagree) | 6 mixed of 64 | 12 mixed of 235 (learning 7 of 140) | weak: nearly every mixed task is one DECOMPOSE gets |
| DECOMPOSE's own losses (tasks some schedule solves that DECOMPOSE does not) | 1 (learning L2) | 3, all FORWARD (2 controls; 1 learning L0) | 4 events total |
| tasks DECOMPOSE solves that some other schedule loses | 5 | 9 | (DECOMPOSE is the robust choice) |
| predictability from permitted observations | 1 positive event | 3 positive events | **untestable**: there is nothing to predict |
| enough decision opportunities with feedback | 64 decisions, 1 informative | 235 decisions, 3 informative | **no**: almost every decision has the same right answer |
| acquisition and later-capability gains | **pending:** the S0 cascade (DECOMPL vs ORACLE) | not planned (DEV first) | pending |

Other observations:
- DECOMPOSE matches FIXED at 4× (+4, 0 losses on F) at one allowance.
- On tasks every schedule solves, the median charged units are identical (F), so DECOMPOSE carries no hidden cost there.
- DECOMPOSE's visible fits exceed its hidden solves (71 vs 65 on F). A validation must track wrong generalization
  as well as solves.

**Reading.** A per-task oracle over six schedules adds 1-3 hidden solves to the best single schedule. No learned
controller can recover more than that, and with ≤ 3 positive training events it could not learn when to deviate.
"One fixed schedule dominates" is the operative branch of Astra's rule.

## 2. Validating DECOMPOSE as the fixed schedule

DECOMPOSE was chosen on development and spent F, so neither can validate it. Proposal for the owner and advisor:
1. **Material:** fresh development streams (new seeds of the development families) and the CTX-2 authored families
   once they are frozen. Never sealed material.
2. **Primary comparison** (preregistered before the run): DECOMPOSE vs FIXED, native2, current accounting, the
   CTX-1b-style LOCAL+MEM+ACT trajectory with the schedule applied to every solve. Outcome: hidden-valid solves on the
   exams (cold, L3, controls).
   - Adopt if DECOMPOSE ≥ FIXED overall;
   - no stream worse by more than one solve;
   - wrong generalizations not higher by more than one.
3. **Secondary:**
   - FIXED at 4× as a reference (does DECOMPOSE still match it?);
   - per-cell results (learning vs exams);
   - charged units on tasks both solve;
   - library and memory growth.
4. **Cascade evidence first:** if DECOMPL (learning under DECOMPOSE) does not beat FIXED in the S0 cascade on
   later capability, adopting DECOMPOSE is a static-solve change only, and its validation reports it as such.

Any change of REI's default schedule is a living-lineage change and is the owner's decision; nothing here changes
it.

## 3. What would reopen a learned S1 (cascade pending)

The cascade (`cascade.py`) now has a **DECOMPL** arm: learning tasks under DECOMPOSE at the ordinary allowance, exams
under the ordinary FIXED solver, as in every arm. ORACLE's trajectory is a 1× rerun of the schedule that the
private branches found to fit visibly. So it is exactly what a perfect per-task selector at 1× would produce, and
**ORACLE − DECOMPL is the most a learned S1 controller could add beyond the best fixed schedule** (before its own
errors and costs).

Proposed reopening rule (for the advisor to confirm before the cascade's DEV results are read):
- ORACLE − DECOMPL on later capability (exam hidden-valid solves: cold + L3 + controls) is positive in at least
  3 of 4 development streams, and totals at least 5 % of DECOMPL's exam solves; **and**
- ORACLE chooses a non-DECOMPOSE schedule on at least 10 learning tasks with a downstream effect. Without that, a
  predictability test remains impossible.

Then S1 would be an acquisition-time controller. Its design must include a "DECOMPOSE unless confident" fallback,
and its evaluation must use DECOMPOSE as the baseline.

Otherwise S1 stays closed, and the result is DECOMPOSE (if validated) as a static schedule.

## 4. Status

- Static analysis: complete (this file).
- Cascade DEV: **landed; see section 5 (S1 stays closed).** Originally the main session's Verda run.
  - DECOMPL needs adding to it: `cascade.py OUT run --arms DECOMPL ...`. It can be added to an existing OUT
    directory after the other arms.
  - The results get appended here when they land.
- S1 design: **not started**, per the verdict. It starts only if section 3's rule is met.

## 5. Cascade-DEV result and the reopening rule (2026-12-20; LABELLED DIAGNOSTIC)

**Run.**
- Development stream S0-S3:XYZW, families S0-S3, 8 sessions, native2, 10 reference seconds.
- Arms FIXED, ORACLE, FIXED7, FIXEDM (main session, from 6d7cd93) and DECOMPL (from 9785b47; nothing on the solve path
  differs between the two commits).
- Coverage 352 / 352 learning solves in every arm. Contamination 0 and rerun mismatches 0 in every arm.
- Analysis regenerated with DECOMPL merged: `results/cascade-DEV/analysis.md`.

| arm | learning fits, hidden-valid | exams: cold / eval L3 / controls (sum) | learning units realized | library / memories acquired | successful reuse direct / transitive / memory |
|---|---|---|---|---|---|
| FIXED | 100 | 8 / 1 / 25 (34) | 2,586 | 43 / 64 | 7 / 0 / 26 |
| **DECOMPL** | **107** | 9 / 2 / 25 (**36**) | **2,298** | 41 / 66 | 8 / 0 / 34 |
| ORACLE | 119 | 9 / 4 / 25 (**38**) | 16,156 | 63 / 81 | 12 / 0 / 35 |
| FIXED7 | 134 | 11 / 6 / 25 (42) | 15,998 | 61 / 90 | 13 / 7 / 36 |
| FIXEDM | 128 | 11 / 5 / 25 (41) | 15,230 | 55 / 83 | 9 / 8 / 43 |

**Readings.**
- **DECOMPL − FIXED.** The strongest fixed schedule during learning gives +7 hidden-valid learning fits, with *fewer*
  units (2,298 vs 2,586). Exams +2.
- **ORACLE − DECOMPL.**
  - +12 learning fits and +2 exams, at about 7× the learning units.
  - ORACLE chose a non-DECOMPOSE schedule on 128 learning tasks. On 14 of them, DECOMPL's corresponding solve was
    not hidden-valid and ORACLE's was. The trajectories differ, so this comparison is approximate.
  - 224 learning tasks had **no** schedule fitting visibly, which is consistent with the acquisition gap
    (ACQUIRE-1-EVIDENCE).
- **Compute dominates choice.**
  - FIXED7 − FIXED = +34 learning and +8 exams.
  - ORACLE trails FIXED7 by 15 learning and 4 exams at the same nominal maximum (similar realized units).
  - ORACLE trails FIXEDM by 9 learning and 3 exams, while FIXEDM spends fewer units.

**Reopening rule (§3, committed before any cascade result existed), applied as written:**

1. *ORACLE − DECOMPL on later capability (exam hidden-valid solves) positive in at least 3 of 4 development streams,
   totaling at least 5 % of DECOMPL's exam solves.*
   - Total +2 of 36 = 5.6 %: the size bar is met, barely.
   - **Deviation (recorded):** cascade-DEV has one stream, not four, so "3 of 4 streams" cannot be evaluated
     literally. Its four families are used as the unit: ORACLE − DECOMPL by family is S0 +1, S1 0, S2 +1, S3 0.
     That is positive in 2 of 4, so **not met**.
2. *ORACLE chooses a non-DECOMPOSE schedule on at least 10 learning tasks with a downstream effect.* 14 tasks, using a
   learning-level effect: met.

**Verdict: S1 stays closed.** Clause 1 fails on spread, and both clauses are required. Independently of the rule,
ORACLE does not beat the compute-matched fixed arms: FIXED7 and FIXEDM both do better at equal or lower realized
work. Astra's condition, that S1 must beat the strongest fixed schedule, is therefore **not met on development
material**. Extra computation during learning, not schedule choice, carries the cascade's gains.

**What it supports instead:**
- **Adopting DECOMPOSE as a fixed schedule after independent validation (§2) is reinforced.** During learning it adds
  +7 fits and +2 exams at fewer units, with more memory reuse (34 vs 26).
- **Learning-time allocation as compute** (FIXED7 / FIXEDM) is a lever, but a compute one, outside a learned
  controller's scope.
- **The 224 learning tasks where no schedule fits** point back to acquisition: LANG-2b and the CONST / COMPOSE work.
