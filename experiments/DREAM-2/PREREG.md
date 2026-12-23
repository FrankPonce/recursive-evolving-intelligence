# DREAM-2 (COMPASS-1 D): targeted autonomous study. Preregistration (frozen 2026-12-21, before any DREAM-2 number)

**Goal.** REI studies on her own: she generates exercises around her newly acquired and underused procedures, tries to
reconstruct them with her ordinary solver, extracts the steps she missed, and folds what she learns into the next taught
store (`teach_store_v2`). Training stays Autonomous: every exercise program is composed from REI's own knowledge, and
its labels come from executing that program. No external teacher is used (the Educated profile stays separate and is not
used), and no evaluation material is learned from.

## 1. Sources, exercises, disjointness

**Skills (REI's own knowledge only):**
- the 64 entries and 621 memories of `rei/knowledge/teach_store_v1.json` (newly acquired, 2026-12-21);
- **underused** procedures: v1 memories whose behavior no v1 entry reproduces (taught, but never offered as entries);
- **MH2 alternatives** (`rei._multihyp_last['groups']`): alternative programs MH2 finds while REI reconstructs an
  exercise. They are kept only if valid on the exercise's generated hidden cases.

**Exercises** (`rei/dream2.py`), in progressive levels:
- **L1 replay:** each skill on fresh generated inputs (periodic replay of earlier knowledge);
- **L2 compositions:** q o p and splices of two skills (DREAM-1);
- **L3 combinations:** NEURO-C2's multi-argument operators over two or three skills (for example `concat(p(x),
  q(x))`, element-wise `zip_add / zip_max / ...` of two lists, `d_take(p(x), n(x))`, `d_cons(n(x), p(x))`,
  `d_ifl(b(x), p(x), q(x))`). L3 also uses the skills acquired at L1-L2 (reconstructions and MH2 alternatives).

Each exercise has 8 visible and 12 hidden generated cases. Inputs are integer lists of length 0 to 10, values 0 to 9 or
0 to 99, plus DREAM-1's probe scales. Exercises are rejected under DREAM-1's rules: ill-typed, erroring, constant or
near-constant, identity, oversize or expensive, or a duplicate behavior (the shortest program per behavior wins).

**Disjoint by construction.** An exercise whose program reproduces all visible outputs of any dev592 / dev83 / SM55
task is dropped. This is TEACH's filter, and it reads only evaluation VISIBLE cases. No hidden case of any evaluation
set is read anywhere in DREAM-2.

## 2. Study (time-boxed)

For each level in order:
- **Reconstruction:** REI's ordinary solver (the current main default, single-shot, TEACH v1 on) solves every exercise
  in its own `exam()` at work 10 s. Outcomes: *fast* (visible fit within half the allowance), *slow* (fit, more than
  half), *failed* (no fit, or invalid on the generated hidden cases).
- **Missed-step traces (CrossBeam):** for every exercise, the generating program is decomposed into NEURO-C2 operator
  applications (`(task, trace)` in `rei.neuro_c2.generate_task`'s format). For slow and failed exercises with a
  non-empty trace, NEURO-C2's on-policy collection (when `rei.neuro_c2` is importable) records each decision: operator,
  position, the competing candidates' feature rows, the positive, and whether it was missed (absent from the beam).
- **Output:** traces and samples are written as JSONL (`nc2_tasks.jsonl`, `nc2_samples.jsonl`) for NEURO-C2's trainer,
  and later for NEURO-B. DREAM-2 trains no search model and changes no search component.
- **Time box:** each level has a wall-clock box (full run: L1 15 min, L2 25 min, L3 25 min on 16 workers). After the box
  no new exercise starts, and the rows written so far are used. All steps are resumable (`RESUME=1`).

## 3. Re-distillation: teach_store_v2 (a new file; v1 is unchanged)

- **Replay:** all 64 v1 entries are kept as they are.
- **New entries:** at most 32. Candidates are list-to-list subtrees of:
  - REI's verified reconstructions;
  - the generating programs of failed or slow exercises (legitimate labels: they are executed, and they are REI's own
    compositions);
  - verified MH2 alternatives.

  They are ranked by recurrence x (size - 1), the AB-1 rule. A candidate is dropped if its behavior on the probe set
  equals any v1 entry's (no duplicates). At most 8 new entries may share one top-level operator (diversity).
- **Memories:** v1 memories plus the verified new programs. They are not loaded by default (TEACH's TAUGHT+M was worse).
- **Activation:** unchanged: TEACH's visible-case gate, cap 4, score at least 1, charged.

## 4. Evaluation (v8, seq-8192, native3)

| arm | what |
|---|---|
| BASE | the current main default (`NEW+ALL+M2r+W2`, TEACH v1 on) |
| D2 | the same default with teach_store_v2 in place of v1 (`NEW+ALL+M2r+W2-noTEACH` + `--taught teach_store_v2.json`) |

The sets:
- single-shot work 10 s: dev592, dev83 (77), SM55;
- single-shot wall 10 s: dev83;
- lifelong work 10 s: the 8 dev592 session streams (BASE = REI's lifelong default; D2 = v2 in place of v1).

## 5. Frozen default-on rule

teach_store_v2 replaces v1 in the defaults (both profiles) only if ALL of the following hold, D2 against BASE:
- (a) hidden-valid is not lower on any single-shot set (work dev592, work dev83, work SM55, wall dev83) and not lower in
  any lifelong group (S0, S1, S2, S3);
- (b) hidden-valid is higher in total: the single-shot work sets + wall dev83 + lifelong, summed;
- (c) wrong fits are not higher in total, in single-shot (the four sets) and in lifelong, each;
- (d) the unit gate passes (`tests.test_dream2`, `tests.test_teach`, `tests.test_replay`, `tests.test_profiles`,
  `tests.test_import_order`).

If the rule is met, `rei/defaults.py` loads teach_store_v2 (the manifest pins it), and REI_LEGACY_DEFAULTS=1 and
REI_TEACH=0 behave as today. If it is not met, v1 stays, and the v2 store, traces and verdict are recorded.

Wall 10 s is real time and noisy. It enters only through (a), as "not lower", exactly as written. No rerun, no
re-tuning of the box, cap or entry count, and no change of sources after any evaluation number counts toward this
decision. The NEURO-C2 traces are a data product: whether a model trained on them is adopted is NEURO-C2's own decision,
under its own rule.
