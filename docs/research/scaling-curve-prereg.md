# SCALE-1: intelligence–compute scaling curve, preregistration (DRAFT, 2026-12-20)

**Status: draft, not frozen, nothing run.** Drafted at the advisor's request (spec relayed by the coordinating session
while the owner was away). The main session freezes it later, after accounting v7 and the native equivalence checks.
Everything marked **[TBD at freeze]** is a placeholder: backends, numerical thresholds, family counts, machine type.

Proposed ID: **SCALE-1**, folder `experiments/SCALE-1-compute-curve/` (convention: `AGENTS.md`).

## 1. Question

How does REI's capability change with the computation it is given, and does extra computation spent **while
learning** become persistent capability that REI can use later **at low computation**?

Two tracks answer two different questions:
- **Track A, fixed-state scaling:** with knowledge held fixed, how does immediate hidden-valid performance change with
  the per-task allowance?
- **Track B, learning-capacity scaling:** with exam allowances held fixed, how does the allowance given during learning
  change what REI keeps, and how well it later reasons with it?

**Solve rate is the primary metric** (hidden-valid solves per task attempted), following the owner's priority.
Everything else is secondary or diagnostic.

## 2. Why now, and what is already known

- **Budgets are now a controlled variable.** Under work budgets, a given allowance gives the same search on any machine
  and in any backend (`docs/research/work-budgets-design.md`; `experiments/WORK-1-budgets/NOTES.md`). Under accounting
  v6 this held for all five contextual-memory arms across process histories and checkpoint restores
  (`experiments/GATE-0-determinism/RESULT.md`: 20 cross-condition groups, 0 differing).
- **Extra compute has changed results before, but not always for the better:**
  - C1 (development diagnostic, tuned-on material): at matched nominal wall-clock allowances, the native arm did about
    2.5× the reasoning per unit time in calibrated reference-work units and solved +4 level 1-3 tasks (31 vs 27); its
    library diverged from the Python arm's (`experiments/C1-native-capacity/RESULT.md`).
  - CARRY-1: one elementary solve, found only with more search per unit time, unlocked three later solves
    (`experiments/CARRY-1-carryover/RESULT.md`). Early acquisitions can cascade.
  - SCREEN-1: deduce rose from 26 to 35 correct concepts between 10 and 120 s; the other strategies gained only 3-7
    (`experiments/SCREEN-1-strategies/RESULT.md`).
  - LANG-1: of 60 concepts, 6 were found alone only at 120 s, not at 10 s (`experiments/LANG-1-expressibility/RESULT.md`).
  - STUDY-1: compute-matched extra inline time per task was **−5** against current REI (1 win, 6 losses)
    (`experiments/STUDY-1-studying-mode/RESULT.md`). **More time did not help, and hurt slightly.**
  - NATIVE-2: at equal wall clock, the native factorial search reached one more enumeration level than Python at 1, 3
    and 10 s (`experiments/NATIVE-2-factorial/NOTES.md`, "Reach at equal wall clock"; laptop timing, ratios only).
- So **no smooth or monotonic curve is assumed.** The design records where more compute changes candidate selection,
  produces wrong generalizations, or starts or stops an acquisition cascade.
- **Not known:** how solve rate depends on allowance below 1 s or above 10 s for the current solver; whether learning-
  phase compute persists; REI's memory footprint (not measured anywhere in this repository).

## 3. Allowances

Seven strict per-task allowances: **0.1, 0.5, 1, 2, 5, 10, 30** seconds.
- In work-budget mode these are **reference seconds** (calibrated rates `rome-7b12-2`, accounting v7 once adopted;
  `rei/work.py`). The per-solve allowance is strict: under v6 an acceptance guard returns no program past the allowance
  (`experiments/CTX-1b-context/DIAGNOSIS.md`); v7 adds an exact candidate-level stop
  (`experiments/NATIVE-2-factorial/NOTES.md`, "Rule (accounting v7)"). **The freeze requires v7.** v7 was
  **validated** on 2026-12-20 and merged into main with NATIVE-3 (`8cb096e`; `docs/status/2026-12-20-overnight.md`);
  a confirmation Gate 0 with the native3 backend passed (`experiments/GATE-0-determinism/RESULT.md`).
- In wall-time mode they are real seconds per task (Section 6).
- 10 s has been the standard per-task allowance since AB-1; 1 s is the common short exam allowance (Track B).

**Known boundary effects to record, not to avoid:**
- At 0.1 s the plan's later stages may receive almost nothing: the plan passes unused allowance on in a fixed order
  (deduce → bidir → REI-best; `rei/solver.py`), so the share each stage receives changes with the allowance.
- The enumerator checks real time at batch boundaries; under v7 work stops at a candidate boundary, but fixed per-task
  overheads (setup, recall) form a larger share at small allowances. Overheads are recorded per solve.

## 4. Material

| use | material | visibility |
|---|---|---|
| calibration, runner tests, smoke | development families already in the repository (for example the S0-S3 streams used by CTX-1 and Gate 0) | tuned-on; development evidence only |
| confirmation | **fresh sealed families** authored for this purpose by blind subagents under a brief, validated and hashed before the freeze | never visible to the implementer; the runner reports aggregates only (`docs/methodology.md`, rule 5) |

- **Family structure** as before: six hidden concepts; L0 12, L1 12, L2 20, L3 20, controls 10
  (`experiments/AB-1-recursive-abstraction/PREREG.md`, section 2). Two task sets per family (A, B) where Track B needs
  returning contexts (as in `experiments/CTX-1b-context/PLAN.md`).
- **Number of families:** [TBD at freeze]. CTX-1b's 4-of-8 family criterion failed on a concentrated gain, so family
  heterogeneity is expected; at least 8 is proposed.
- **Status of fresh material (2026-12-20):** 18 sealed families now exist, but they are allocated: G0-G11 to CTX-2's
  confirmatory evaluation and H0-H5 to the native capability comparison C2-SEALED (`experiments/CTX-2/MATERIAL.md`).
  Using either pool here would spend it for its own experiment. SCALE-1 therefore needs its own fresh families, or an
  allocation decided before either experiment runs [TBD at freeze, advisor's decision].
- **Evidence scaling (option):** CTX-2's materializer produces nested variants with 8, 16 and 32 visible cases whose
  first 8 visible and all hidden cases are identical (`experiments/CTX-2/MATERIAL.md`). The same construction would let
  SCALE-1 cross allowance with the amount of evidence, which bears on wrong generalizations. Proposed as an optional
  factor [TBD at freeze].
- **Authorship disclosure:** so far every sealed author has been a same-vendor model subagent. Section 9 needs this to
  change for any comparison with language models.
- No fresh material may be read, sampled or summarized by the implementer, including for threshold setting.

## 5. Design

### Track A: fixed-state scaling

- **States.** A fixed set of REI states, each a verified capture of the exact pre-task state (`rei/intervene.py`:
  capture, verify, branch). Proposed states [TBD at freeze]:
  - S0: a fresh REI (checkpoint 14 fork, `rei/solver.py`), no learned library;
  - S1: the state after a standard learning session at 10 reference s on the same family (the historical condition).
- **Procedure.** For every task of the exam phases (L1-L3 and controls) and every state, branch the identical
  pre-task state and solve it once at each of the seven allowances. Branches never learn and never touch the trunk.
  - The allowance intervention exists: `rei.intervene.branch(cap, seconds_scale=k)` re-solves a captured pre-task
    state at k times the captured allowance, and `allowance_units` is recorded in branch and trunk records
    (`rei/intervene.py`; main from 104acf4). `seconds_scale=1` reproduces the trunk, which `verify` checks. Track A
    scales each capture to the seven allowances from its captured allowance [TBD at freeze: capture allowance,
    for example 1 or 10 reference s].
- **Measures per task × state × allowance:**
  - hidden-valid solve (primary), fit on visible cases, route (which stage), program hash and size;
  - charged work (integer units), exhausted flag, overshoot (per-solve records, v6);
  - real CPU and wall time (recorded, not budgeted), and excluded cache-build cost;
  - peak resident memory per solve (**new instrumentation; not yet implemented**).
- **Selection-change records** (descriptive, pre-registered as counts):
  - **inversions:** tasks solved hidden-valid at allowance *a* but not at a larger allowance *b* > *a*;
  - **candidate changes:** tasks whose returned program changes between consecutive allowances, split into
    valid → valid, valid → wrong, wrong → valid, wrong → wrong;
  - **wrong generalizations:** returned programs that fit the visible cases but fail hidden cases, per allowance.

### Track B: learning-capacity scaling

- **Trajectories.** For each family stream and each learning allowance *L* in the seven-point grid, run the session
  protocol (`experiments/CTX-1b-context/PLAN.md`): cold start (learning off), learning on L0-L2 with consolidation at
  allowance *L*, then L3 and controls with learning off. Streams span several sessions so that later sessions test
  transfer (returning contexts and new families).
- **Exams at fixed allowances.** Every learning-off phase (cold starts, L3, controls, later sessions) is scored at
  **E = 1 s** and **E = 10 s**, in strict per-task exams that restore state afterward (`Rei.exam()`), so exams never
  feed learning. Both exam allowances are run from the same captured states by branching.
- **Arm configuration.** One REI configuration, fixed at the freeze [TBD at freeze: LOCAL, or the CTX-2 configuration
  if adopted by then; `docs/research/ctx-2-proposal.md`]. A FRESH reference (a new REI per session at the same *L*)
  measures negative transfer.
- **Measures:**
  - **later reasoning (primary):** hidden-valid solve rate on L1-L3 of later sessions at E = 1 s, by *L*;
  - the same at E = 10 s;
  - **acquired concepts:** library entries that behaviorally match an author concept on cases the runner holds
    (computed by the runner; aggregates only for sealed material), as in ORACLE-1 and LANG-1
    (`experiments/ORACLE-1-factorial/RESULT.md`, `experiments/LANG-1-expressibility/RESULT.md`);
  - **abstraction depth:** mean and maximum depth of named entries calling named entries (`rei.solver.calls`);
  - library size, and solutions that call learned entries;
  - **transfer:** later-session solve rate minus the FRESH reference at the same *L* and *E*, split into returning and
    new contexts;
  - **negative transfer:** the same difference where it is below zero, and controls;
  - **cascades:** the order of first acquisitions and, for each acquired entry, the later solutions that depend on it
    (directly or through dependencies). Counterfactual knockouts are CASCADE-1's job
    (`experiments/CASCADE-1/PLAN.md`), not this experiment's.

## 6. Budget kinds and hardware

- **Work budgets (controlled comparisons; primary for both tracks).** Deterministic by design and verified by Gate 0
  under v6; the freeze re-runs Gate 0 under v7 with the frozen backend (`AGENTS.md`, known traps).
- **Fixed wall time (practical capability; secondary).** The same grid in real seconds, on the frozen backend
  [TBD at freeze: `native2` is the current candidate; Gate 0 showed it identical to `native` at 2.4× less wall time].
  - Follows the benchmarking standard (`docs/methodology.md`): one instance type and one CPU model for the whole track,
    one worker per physical core, pinned, speed probes at session start and end, outcome-blind flag-and-rerun.
    BENCH-CAL found SMT sibling sharing costs 1.65× and instance types differ by 1.43× (`experiments/BENCH-CAL/RESULT.md`).
  - Under wall time, results depend on the machine by construction; they are reported as "on machine X", never pooled
    across CPU models.
  - Cache builds that work budgets leave uncharged are real computation (Gate 0: about 982 s of value-pool and 194 s
    of row-pool builds over 70 sessions); in wall mode they fall inside the allowance unless processes are warmed
    first (`warm_process`, `rei/solver.py`). The warming policy is fixed at the freeze [TBD].
- **Mobile memory track (separate, exploratory).** Re-run Track A at the 1 s and 10 s allowances under memory ceilings
  typical of phones [TBD at freeze: for example 1, 2 and 4 GB, enforced by a Linux cgroup `memory.max` on the worker],
  recording peak memory, out-of-memory aborts and solve rate.
  - **Untested:** REI's memory footprint has never been measured, and REI's Python core has never run on a phone. The
    REI II lineage ran its Kotlin core on a phone (`docs/results-ledger.md`, imported row PERSIST-1), which is a
    different system.

## 7. Readings and decision rules (thresholds are placeholders)

Units of analysis: **family blocks**, not tasks, because acquisitions cascade inside a session
(`experiments/CTX-1b-context/PLAN.md`). Intervals: paired bootstrap over families; Wilson intervals for proportions
(`docs/methodology.md`, rule 7).

**Track A (descriptive curve with two pre-registered readings)**
- **A1, curve shape.** Report hidden-valid solve rate by allowance, per level and state, with intervals. No functional
  form is fitted as a claim; a fit (for example solve rate against log allowance) may be reported as descriptive.
- **A2, non-monotonicity.** Report the inversion count per allowance pair. A curve is called "monotone at the family
  level" only if no family's solve count falls between consecutive allowances by more than [TBD at freeze].
- **A3, wrong generalization.** Report the wrong-generalization rate by allowance. Pre-registered question: does it
  rise with allowance (more search finds more visible-fitting but wrong programs)? Threshold [TBD at freeze].

**Track B (primary question)**
- **B1, persistent capability (primary).** Learning at a higher allowance becomes persistent capability if later-
  session solve rate at **E = 1 s** increases with *L*: specifically, (*L* = 10) minus (*L* = 1) > [TBD] solves per
  family-stream, positive in at least [TBD] of the families, with no loss on controls beyond [TBD].
- **B2, diminishing or reversing returns.** Report the same contrast for each consecutive pair of *L*; name any pair
  where it is negative.
- **B3, negative transfer.** Lifelong minus FRESH at each *L*; flag any *L* where new-context or control performance
  falls below the FRESH reference by more than [TBD].
- **B4, cascades (descriptive).** Number of acquisitions and dependent later solves per *L*; whether high-*L*
  trajectories acquire concepts earlier, more deeply, or different ones.

A negative B1 is recorded as a negative result. Track A results are never used to choose Track B's thresholds after
the freeze.

## 8. Integrity (every count must be 0 unless stated)

- exam state changes; restore fingerprint mismatches; task errors; trajectory inconsistencies;
- over-allowance accepts (programs returned with spend above the allowance);
- under v7: candidate-level overshoot above one candidate's charges;
- determinism replicate: one prespecified stream per track, run twice in different process histories, must match in
  rows (with program hashes), per-solve records, counters and state fingerprints (the CTX-1b and Gate 0 checks);
- branch verification: every Track A capture reproduces its trunk solve before any branch is used;
- missing dependencies in stored memories.

Overshoot distributions, speed flags (wall track) and excluded cache costs are reported, not thresholded.

## 9. Proposal: an external benchmark track next to the curve

**Purpose.** Place REI's compute curve next to language models' compute curves on the same tasks, scored identically,
so that the owner's longer-term question (how REI compares with language models on logic and reasoning) gets a fair,
pre-registered answer. **Proposal only; not part of SCALE-1's freeze.**

- **Material.**
  - A standard list-function benchmark: Rule et al.'s 250 list functions, distributed as BIG-bench's `list_functions`.
    The source project drafted a preregistration for it (EXT-1): 8 visible examples, solved when all 24 hidden
    examples are reproduced, a development/evaluation split fixed in advance
    (`docs/imported/exnihilo/from-other-branches/PAPER1_DRAFT.md`, section 4.2).
  - A logic-and-reasoning set expressible as input-output tasks [TBD: candidates to be checked and cited before any
    use].
  - The fresh sealed families of this experiment, if their authors are not of the same vendor as any language model
    under test.
- **Identical scoring.** Same visible examples; no task descriptions; a task counts only if the returned answer (REI:
  a program; language model: a program or direct outputs, declared in advance) reproduces every hidden case; same
  attempt limits.
- **Compute on both axes.** REI at the seven allowances (reference seconds and wall time); each language model at
  matched budgets of its own kind (output tokens or thinking budget, attempts), with wall time, hardware and energy
  where measurable. The comparison is between two curves, not two points.
- **Known risks.**
  - **Contamination:** public benchmarks may be in language models' training data; sealed fresh families avoid this
    but carry author-vendor bias. Both are reported.
  - **Prior evidence:** the imported EXT-2 comparison found canonical REI at 31.7 % against a 4B local model at 44.2 %
    (plain search 11.7 %) on 120 language-model-authored tasks; parity was not supported, and compute was unmatched by
    design (`docs/results-ledger.md`, imported row EXT-2; `docs/audit/wallclock-exposure.md`).
  - Lifecycle cost (REI's learning, a model's training) is reported separately from per-task cost.
- Model downloads, API spending and any cloud compute need the owner's explicit approval (`AGENTS.md`, rule 7).

## 10. Compute estimate (rough, for planning)

- Track A worst case per task and state: the sum of the allowances, 48.6 reference s (unsolved tasks tend to use their
  whole allowance; solved ones stop early).
- Per family (62 exam tasks: L1 12, L2 20, L3 20, controls 10) and state: at most about 3,000 reference s.
- With 8 pinned workers per machine, wall time ≈ reference seconds × (wall per reference second of the backend) / 8.
  Gate 0 ran 70 sessions at 10 reference s in 47 min on `native2` (`experiments/GATE-0-determinism/RESULT.md`).
- Track B multiplies one stream's cost by 7 learning allowances, plus two exam allowances per learning-off phase.
- A costed plan, a Verda smoke and the owner's approval come before any run (`AGENTS.md`, rule 7). No heavy local runs.

## 11. Prerequisites before freezing

1. Accounting v7: validated and merged (2026-12-20); Gate 0 passed with native2 and native3. Remaining: re-run Gate 0 if
   the frozen backend differs from both.
2. Peak-memory instrumentation per solve.
3. Fresh sealed families authored, validated and hashed for SCALE-1 itself (the G and H pools are allocated elsewhere).
4. The configuration for Track B decided (LOCAL or the CTX-2 outcome).
5. Backends frozen; thresholds, family count, machine type and warming policy filled in; runner committed with the
   plan.

## 12. Open questions for the advisor and the owner

- Is B1's primary exam allowance E = 1 s the right low-compute target, or should it be 0.5 s?
- Should Track A also include a state learned at 30 s, to separate "more knowledge" from "more search"?
- Should the wall-time track run on the standard Genoa type (`docs/methodology.md`) or on the Rome type used for rate
  calibration and Gate 0?
- Which logic-and-reasoning benchmark, and which language models (sizes, local or API), for Section 9?
