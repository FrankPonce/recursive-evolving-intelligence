# COMPONENT-2: does piece-first search teach more concepts it was not designed on?

**Status: FROZEN 2026-12-23** with the commit that adds this file. Not run. Design approved by the main session. Frozen while COMPOUND-1's run cp1 was under way or about to start; **the builder (sm0) had seen no result of cp1** and reads none of its rows before this commit. Development evidence (same-vendor author, material shared with COMPOUND-1).

**Question.** COMPONENT-1 added a stage to the lesson procedure. On a step with sub-steps, REI first searches programs that use **every** piece she kept at those sub-steps, then runs the ordinary solver on the rest of the step's 10 s. On LESSONS-3's spent 80 concepts it acquired 45 against 33, 12 won and 0 lost
(run co2; figures from the main session, recounted from its rows by the builder). The stage was designed from the failures on those same 80. Does it also help on concepts nobody looked at?

## 1. Arms and material

| arm | lesson |
|---|---|
| **SEEDED+H** | the baseline, LESSONS-3's chosen procedure |
| **SEEDED+H+PIECES** | the same, with the piece-first stage |
| CONTROL | no lesson: the concept's own cases, at the larger work of the two lessons, at least 10 s and at most 300 s (LESSONS-3's control) |

**The procedure is exactly the one co2 measured.** Every lesson is `comp1.chain` from commit 1286aa7, unmodified. The runner only feeds it the material. A unit test compares ten files of the procedure with their hashes (`procedure.sha256.json`), so a later fix cannot slip in.

**Material:** COMPOUND-1's 25 domains, final by hash (`experiments/COMPOUND-1/material.sha256`), author and custodian as there. **Batch B, 95 concepts, decides. Batch A, 64 concepts, is reported beside it.** Every concept gets the **full** lesson and starts from an empty REI: nothing from any earlier lesson is held, and
where a batch B program uses an A concept, that part is written out and taught like the rest. The builder has not seen the material, only its counts.

**Why batch B decides.** In co2 the gain grew with the length of the lesson. Batch B asks 7.4 steps on average, batch A 3.5.

| co2, asked steps | concepts missed without a lesson | SEEDED+H | with PIECES |
|---|---|---|---|
| up to 4 | 14 | 8 | 9 |
| 5 to 8 | 37 | 14 | 19 |
| more than 8 | 20 | 2 | 8 |

This was found after co2, by the builder, and is the reason for the choice. Batch A is therefore not expected to show much.

## 2. Rule

Over the 95 batch B concepts, paired: **net = concepts won - concepts lost - 2 x extra concepts kept wrong**, and a one-sided sign test over won and lost concepts.

| verdict | condition |
|---|---|
| **GO** | net above 0 and p < 0.05: recommended as the lesson procedure |
| **PROMISING** | net above 0, p not below 0.05 |
| **DROP** | net 0 or below |

**INVALID** if any job fails, a row is missing, or more than 1 % of the asked steps end in an error.

**Beside the verdict, never instead of it:**
- the same score with the **domain** as the unit. Concepts of one domain share a topic, and often an A concept that is taught in several lessons, so the test over concepts overstates the certainty;
- batch B without the concepts that CONTROL acquires, and without those marked as known from earlier sets;
- batch B that uses an A concept, and that uses none;
- batch A, whole and without what CONTROL acquires;
- both batches by asked steps (up to 4, 5 to 8, more than 8);
- work, pieces kept wrong, how often the stage ran, found a program, and had it rejected by the gate.

## 3. Chance of a clear result

Applying co2's win rates by length (6 %, 12 %, 30 %) to each domain's mean lesson length gives about **17 wins expected of 95**. The means hide the spread within a domain, and co2's material shaped the method, so fewer are likely.

Chance of GO, simulated with a spread between domains (20,000 runs per cell, no extra wrong pieces):

| concepts won | none lost | 2 % lost | 5 % lost |
|---|---|---|---|
| 5 % (about 5) | 0.65 | 0.23 | 0.04 |
| 8 % (about 9) | 0.93 | 0.57 | 0.20 |
| 10 % (about 11) | 0.98 | 0.76 | 0.36 |
| 15 % (about 16) | 1.00 | 0.96 | 0.74 |
| 20 % (about 21) | 1.00 | 1.00 | 0.92 |

So the test is strong if the gain is near co2's, and weak if it is halved and some concepts are lost.

## 4. Selection effects

- **Batch B was chosen for its use of A.** 75 of 95 concepts build on a batch A concept, by request to the author. Such programs have a clear part that is a concept of its own. That may suit a stage that combines parts. The 20 concepts that use none are reported apart; they are too few for a test.
- **Batch B was not screened.** Some of its concepts REI may find without a lesson. CONTROL says which; the verdict keeps them, because leaving them out would use a result to choose the material.
- **Batch A was screened:** the concepts REI acquired alone were removed. So it is hard for her by selection, and its rates are not those of ordinary short concepts.
- **Every batch B concept has an exact witness of at most 28 nodes in REI's operators.** Concepts outside her language are not represented.
- **Same vendor:** author, witnesses and tasks come from models of one vendor.
- **The material is shared with COMPOUND-1.** Its NONE-FULL arm teaches the same 95 lessons with SEEDED+H. After this freeze and both runs, `comp2.py identity` compares the two row by row, and batch A with cp1's phase A. It is a check of the harness and replaces no arm here.

## 5. Known differences and limits

- **The stage never tries `d_last`, `d_tail` and `d_take`.** A name filter meant for other kept pieces catches these three operators too (found by the builder after co2). The solver that follows still has them. It stays as measured; a fix is a later change with its own check.
- **The teacher helps more here:** that every kept piece must be used comes from how the teacher cut the program. A GO says that lessons work better with this help, not that REI searches better alone.
- **The stage takes time from the solver,** up to about 5 of the step's 10 s, and in small budgets more, since sizes up to 3 always run. If a sub-step failed, it searches with an incomplete set of pieces. Concepts can be lost this way: on COMPOUND-1's made-up domains, at 2 s a step, it acquired 3 of 4
  where SEEDED+H acquired 4. That is a harness test and no evidence, but it shows the mechanism.
- **Not COMPOUND-1's code in one point:** both lesson arms store pieces with `rei.lessons.keep_step`, as co2 did. It keeps a step whose inputs have no single type, where COMPOUND-1 does not. Rows count how often that happened, and the identity check treats those concepts apart.
- The library fix under test in LIB-RESTORE is part of 1286aa7 and on in every arm.
- The result says nothing about whether earlier lessons help later ones. That is COMPOUND-1, which runs with SEEDED+H.

## 6. Run

- **Command** (main session): `WORKERS=8 MATERIAL=<the custodian's folder with 25 domains> bash experiments/COMPONENT-2/verda_comp2.sh`, after `SMOKE=1`.
- **Machine and time:** 8 vCPU, about 10 to 15 minutes. co2 ran 240 lessons in under 5 minutes on that size; here there are 318 lessons and 159 controls.
- The script refuses other material. The smoke uses COMPOUND-1's made-up domains and fails on any error, on another backend than the native one, or if the stage never ran.
- **Commit afterwards:** `verdict.json`, `rows.jsonl`, `env.txt`, `data_sha256.txt`, `unit.log`, `run.log`. They hold ids, flags and counts.

Files: `comp2.py` (run, verdict, identity), `verda_comp2.sh`, `procedure.sha256.json`, `tests/test_component2.py`.
