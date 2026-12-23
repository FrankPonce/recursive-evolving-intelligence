# Methodology

This repository follows the discipline both source projects converged on, written up as the PRISM research-methodology
skill (`D:/prism`, local; not duplicated here) and EX NIHILO's `docs/imported/exnihilo/METHODOLOGY.md`.

## Rules for every experiment

1. **Pre-register.** `experiments/<ID>/PREREG.md` states the question, material, arms, budgets, seeds, readings with
   thresholds, integrity rules and disclosures (everything known before freezing, including smoke runs).
2. **Freeze.** The pre-registration and the exact runner are committed together before the reporting run. The run
   records the commit, whether the tree was clean, and SHA-256 of its inputs.
3. **Run once.** One reporting run. Smoke runs use tiny budgets, write outside the repository and are disclosed.
4. **Keep negatives.** Every reading goes into `docs/results-ledger.md`, whatever it says.
5. **Independent evaluation.** Development numbers come from material the implementer wrote, generated or tuned on.
   Claims beyond development need material from an author who never saw the development data, held by a custodian
   (the owner) so the implementer never sees the items. Spent held-out sets are marked spent.
6. **Controls.** Ablations, sham/random controls of matched size and cost, oracle ceilings and headroom checks before
   comparisons (lessons ID1, G3, E0-a).
7. **Intervals.** Wilson intervals for proportions; seed spread or paired bootstrap for differences; the unit of
   independence (seed, family, world) is stated.
8. **Compute honesty.** Deterministic work (candidates) is separated from measured CPU; budgets that bind are reported;
   concurrency is limited because it inflates CPU (§53.1) and, under wall-clock budgets, changes results.
   - **Local laptop:** at most 5 workers, and never for timing-sensitive comparisons.
   - **Verda:** the benchmarking standard below applies: 8 workers pinned one per physical core on CPU.16V.64G.
     (Reconciled 2026-12-19. Before BENCH-CAL, this rule said "at most 5 workers here" for every machine.)
9. **Attribution.** Every gain is labelled taught, transferred or acquired (the lineage enforces provenance).

## Score for adopting a change (2026-12-22)

The owner proposed judging wins against losses and left the choice of rule to the main session, which set the form below. This was
done after PEER-METER's numbers were known.

New plans judge a change to REI by one score against today's default, not by separate limits on solves and wrong answers:

**score = extra right answers - 2 x extra wrong answers** (net counts over the whole set; a wrong answer fits the visible
cases and fails a hidden one).

- A score, not a ratio: a ratio would prefer 2 right and 0 wrong to 36 right and 3 wrong.
- A wrong answer costs two because it is worse than no answer: REI may store it and build on it.
- The plan fixes the minimum score before any result. Usual minimum: +5 on the 724 single-shot tasks (+3 for a repair). A
  change aimed at single shot enters the lifelong default too if its lifelong score is not negative; a change aimed at
  learning states its own lifelong minimum.
- No set (dev592, dev83, SM55) may have a score below -2.
- Always report beside it: right answers lost, wrong answers gained, and the number of distinct tasks behind them, because the
  lifelong streams repeat the same tasks in 8 orders.
- Rules already frozen stay as written. A result judged again under this score is an owner decision made after the result, and its
  record says so next to the original verdict.

### Net gain instead of a fixed minimum (owner decision, 2026-12-23)

The owner: "a cutoff threshold doesn't make that much sense tbh, a relational one or something does. If it was a net positive then yeah,
by all means." This was said after VISIBLE-1 won 32 steps, lost none and missed a fixed bar by 2. For plans written from now on it replaces
the usual minimums above. The score itself does not change.

- **Compare in pairs with today's default** (or the plan's baseline) on the same items: won, lost, extra wrong.
- **Goes forward** if the score is above 0 and the gain is unlikely to be chance: one-sided paired sign test over the items that
  change, p < 0.05, divided by the number of candidates the plan may adopt. Where items repeat (lifelong streams), test distinct tasks
  or whole streams.
- **Positive but not significant is "promising"**, not a stop: collect more items or improve the change once.
- **Zero or negative:** dropped.
- **For a default**, a set that gets worse is named next to the verdict and must be explained first.
- The plan still fixes the baseline, items, test and number of looks before any result. Integrity checks stay pass or fail.
- **Results already recorded keep their verdict.** The owner may move one forward when it is clearly positive. The record then adds a dated
  owner decision that says it was made after the numbers were known. VISIBLE-1 is the first case.

### One check per change, one validation of the whole (owner decision, 2026-12-23)

The owner: "validating the hell of the end product makes sense, but doing several passes for EVERY single change slows us
down and isnt free".

- **A change to REI gets one frozen comparison** with the baseline, on material chosen before the run, under the net-gain
  rule above. If it passes, it becomes the default with an off switch. No second stage, no repeat, no separate wall-clock gate.
- **Still required for every change:** the unit and equivalence tests it can affect, and a fix for any real fault they find
  (for example, work spent past the allowance).
- **The combined REI gets the hard validation:** all adopted changes together against the last validated version, on material
  not used to choose them, single shot and lifelong, with speed measured there (median of 3 runs per arm). If it is worse
  somewhere, changes are switched off one at a time to find the cause.
- **What this gives up:** until that validation, a gain from one check is development evidence on the material it used. Records
  say so. Claims in the paper rest on the validation, not on the single checks.
- Repeat checks already planned when this was decided (ONE-MEM stage 2; the wall-clock and lifelong parts of
  TEXTBOOK-DEFAULT) were dropped. ONE-MEM's first-stage result was known at that point.

### Build phase first (owner decision, 2026-12-23, later the same day)

The owner: "we should aim to get results FIRST, then optimize her or make her even better but starting from SOMETHING, and
THAT is what we write down in the paper".

Until the owner or the main session ends the build phase:

- **No plan, freeze, record page or separate experiment per change.** Changes are stacked on one build branch.
- **The standing written rule for adopting a change** (engine changes included). The tests it can affect pass, and one run of both
  scoreboards against the build without it shows one of these (score = right minus 2 x wrong):
  - **a clear gain:** at least 5 points on one scoreboard, and no more than 2 points lost on the other; or
  - **a new ability:** it solves problems of a kind REI could not take before, that scoreboard's score does not fall, and the other loses
    no more than 2 points.
  Otherwise it is switched off and noted in one line. Small changes may be put together and checked as one group. Five points is a guard against
  keeping luck, not a significance test.
- **Two scoreboards, both practice material:**
  - **lists:** the 724 development problems;
  - **general:** the public coding development split (83 MBPP+ and 32 HumanEval+ problems) and the 160 blind TYPES-1 problems (100 text, true/false, tuple and
    argument problems, 60 with decimals). A problem REI cannot take counts as unanswered. The rest of the public benchmarks stays held out.
- **One line per build** in `docs/build-log.md`: commit, what went in, right and wrong on each scoreboard, time.
- **The validation of the whole is moved to the end of the phase** and replaces the validation planned for the first batch of four
  changes. It is frozen, and runs once on material nobody building REI has seen. The paper's claims rest on it.
- **Unchanged:** sealed and held-out material stays closed; authors of taught knowledge do not see test problems; numbers from the build
  phase are development evidence, and since they choose the changes, they overstate the gain; frozen experiments and their records
  are not rewritten.

## Labels used in this repository

- **independent**: sealed/pre-registered, or scored once on material from an author who never saw development data.
  "LLM-authored" is added when that author was a language model.
- **development**: everything else that produced a number.
- **untested**: built or designed, no result.

## Imported material

Files under `docs/imported/`, `lineages/` and `imported/` are verbatim imports (`PROVENANCE.md`, `PROVENANCE.json`) and
are never edited. Since 2026-12-20 the engine (`engine/`) may change, but never silently: each change is stated in its
commit message, tested, listed in `docs/engine-changes.md`, and its current hash recorded in `ENGINE-INTEGRITY.json`,
while `PROVENANCE.json` keeps the hashes as imported. `tests/test_provenance.py` fails on any unrecorded change. The
engine that produced a result is the `engine/` tree at the commit the result records.

## Benchmarking standard (adopted 2026-12-19, BENCH-CAL)

REI's budgets are wall-clock, so machine speed changes results (CARRY-1). Until deterministic work budgets exist,
every timed experiment follows this standard (`experiments/BENCH-CAL/RESULT.md`):

1. **Machine:** one instance type **and one CPU model** per experiment. The standard is CPU.16V.64G **with an AMD EPYC
   9654 (Genoa)**: 8 physical cores × 2 threads. Never mix types: Turin is 1.43× faster and solves more.
   - The same type also varies. CPU.16V.64G delivered Genoa four times on 2026-12-19, and an EPYC 7B13 (Milan) once.
   - Every job checks the CPU model before any timed work. A job on a model other than the experiment's declared one
     stops and is relaunched; it is never pooled.
   - Paired measurements on one machine, such as speed ratios, may run on any model, and the model is recorded.
2. **Workers:** at most one per physical core, pinned (`rei.bench.plan_affinity(n, 'physical', topology())`). On the
   standard type that means 8. Never run more unpinned workers than physical cores: that produces a fast/slow split of
   up to 1.65×.
3. **Records** in every result file (`rei.bench`): topology, affinity, a probe at each session's start and end,
   per-task timestamps, CPU time and steal.
4. **Validity, decided by the flag alone before results are read:**
   - a session is flagged if its probe deviates by > 10 % from the calibration median, if CPU/wall < 0.9, or if steal
     > 5 %;
   - flagged sessions are rerun, and both runs are kept;
   - **in continual-learning experiments, a rerun restores the checkpoint before the flagged session.** Every later
     session of that trajectory is rerun from the corrected state. Knowledge acquired during an invalidated session
     is never kept, and its score is never spliced into a trajectory that learned from it;
   - an experiment is valid with ≤ 10 % flagged.
5. **Scheduling:** compared arms run under matched load (session lockstep, or interleaved jobs). No arm may be
   concentrated in one time window. Arms are randomized to cores, and counterbalanced across machines.
6. **Replicates:** every comparative experiment runs replicates, and its noise is measured, not assumed.
7. **The owner's laptop** is not used for timing-sensitive comparisons. Its clock varies by up to 2.5× (2026-12-19).
