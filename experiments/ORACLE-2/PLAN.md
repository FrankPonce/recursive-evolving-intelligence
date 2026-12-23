# ORACLE-2: on today's default REI, do the missing concepts alone turn failures into solves?

**Status:** plan, with the rule frozen before any run (2026-12-22). This is a custodian diagnostic on development and
spent material only. The owner approved it ("sure"); it was proposed by the main session.

**Code:** `oracle2.py` (injection), a hook in `experiments/EXT-3/bench_mode.py` (only when `REI_ORACLE2_FAMILIES` is set),
`oracle2_check.py` (controls on synthetic families), `verdict_oracle2.py` and `verda_oracle2.sh`.

**Base:** main ddfa933.

## Question and why

On the current default solver, how many of the development tasks REI fails become solvable when she is given only the
concepts they use? The answer decides whether to build "REI asks for a lesson": after a failure she requests easier
examples of the missing skill, builds the procedure herself, and retries.

Earlier evidence predates most of today's solver:
- ORACLE-1 (2026-12-18): 39 → 142 of 198 L3 tasks with the task's concepts;
- the analyst run: 36 of 52 unsolved development tasks recoverable.

## Material (nothing sealed; staged on Verda, never in git)

- **dev592:** the S0–S3 families. The io is `data/dev/S*-io.json`; the reference concepts are
  `data/oracle2/families/S0..S3.json`, in custodian format, as `analyst.py` used them.
- **Optional:** ORACLE-1's ten families (G0, J0–J2, K0–K2, M0–M2), when their sources are at hand, as
  `data/oracle2/families/<F>.json` plus `data/oracle2/oracle1-io/<F>-io.json`.
- The runner records SHA-256 hashes of every staged file. Nobody opens them for development. Concept code is executed
  only inside the runner, custodian-side.

## Arms

All arms use today's default single-shot profile (arm NEW+ALL+M2r+W2: COVER-4, MH2V, TEACH) at work 10 s. Every task is
solved in every arm, so losses are visible too.

| arm | injected for that one solve |
|---|---|
| **A** current | nothing |
| **D** own concepts | the task's own reference concepts (its `uses`, else the labels its code calls) |
| **B** family | all of the task's family's concepts |
| **P** placebo | as many concepts as D, drawn from **other** families, each behaviourally distinct from every one of the task's own concepts on 12 deterministic probes (equivalents are rejected and counted), so a gain cannot come from extra operators alone |

Each concept is an opaque list → list operator, plus a named library entry calling it, as ORACLE-1 injected them. The
composition order or shape is never given.
- **Native3:** the native enumerator runs every operator it does not know through that operator's own Python function
  (`rei.native_enum.python_only`). Injected operators are therefore exact, and their executions are charged like any
  operator's.
- **Scope:** the injection covers the charged solve and the uncharged hidden check (which follows the solve, outside
  work mode). It is removed afterwards. REI's own library entries (TEACH's taught store) are left as they were.
- **No portfolio:** under work budgets the default portfolio stays serial (`rei.portfolio.auto_blocked`), so no
  injected operator has to cross a process boundary.

## Controls (`oracle2_check.py`, synthetic families only; unit gate on Verda under BOTH backends)

| check | what must hold |
|---|---|
| resolve | bench ids map to the right family, session and task; `uses` wins over code |
| placebo | concepts come from other families, are never behaviourally equal to an own concept (the equivalent one is rejected), and are deterministic |
| injection | the operators and entries exist during the block; afterwards exactly those are gone, and an entry someone else added inside the block is kept |
| positive | on a task that is exactly one hard concept, D solves it hidden-valid at work 3 s and A does not |
| charged | executing the injected operator in work mode raises the meter's units, and D's solve reports units > 0 within the allowance |

- The python and native3 runs must agree on the positive control, or the run stops.
- Locally (python): all five pass. A fails the control task at 3 s (exhausted); D solves it at 1.44 of 3 ref s.
- `tests/test_oracle2.py`, 4 tests: resolution, placebo, alone tasks, and the verdict on synthetic rows (BUILD, DROP,
  MIXED, losses, no code in the output).

## Outputs

Rows carry keys, flags and counts only. With ORACLE-2 on, `bench_mode` drops every program, including MULTIHYP group
programs, disables compilation, and keeps only the type of any error. The verdict prints counts only.

Reported per set and pooled:
- N (tasks with a family record);
- U (tasks A leaves hidden-unsolved);
- D, B and P on U;
- wrong fits per arm;
- losses against A (tasks A solves that the arm does not).

**What a lesson could teach from:** for every concept used by a U task, whether a task using that concept alone exists
in its family, and whether A solves that task. The output counts concepts with an alone task, with one A solves, with
one A fails, and with none.

## Frozen decision rule (written before any run)

U = the tasks A leaves hidden-unsolved, pooled over the staged sets. Each set is also reported.

| verdict | condition |
|---|---|
| **BUILD** | D solves ≥ 30 % of U, **and** (D − P) on U ≥ 20 % of U, **and** D's wrong fits exceed A's by at most 2 % of all tasks |
| **DROP** | D solves < 15 % of U |
| **MIXED** | otherwise; report and stop there |

Integrity rules:
- any worker or row error makes the run INCOMPLETE (no verdict);
- tasks without a family record are counted and excluded;
- a failed unit gate or control makes the result INVALID.

**Sharpenings over the proposal:**
1. P is matched to D's count per task, and placebo concepts behaviourally equal to an own concept are excluded. A
   coincidentally identical operator would otherwise count as placebo.
2. "Wrong fits" uses the same task set as N, and U excludes tasks with no family record.
3. Losses against A are reported for every arm but are not part of the rule, as proposed.

**D is an upper bound on perfect teaching.** It gives the exact concepts as opaque operators. It is not evidence that REI
can name what she lacks, or learn those concepts from lessons.

## Disclosures

- The families are development or spent material written by same-vendor model subagents.
- B's concept count differs from D's; only D has a matched placebo.
- The A arm should reproduce today's scoreboard on dev592 (single-shot work 10 s), which serves as a sanity check.
