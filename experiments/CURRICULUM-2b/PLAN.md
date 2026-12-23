# CURRICULUM-2b: learned procedures offered only when relevant, under a cap (plan and decision rule)

**Question.** CURRICULUM-2 failed: carrying 12 learned procedures cost 28 of 131 dev592 solves. Does the repair of
`../CURRICULUM-2/REPAIR-PROPOSAL.md` remove that harm, and does it still help on problems that need the procedures?

Development evidence throughout. No sealed material and none of CURRICULUM-2's 80 test problems is used.

## 1. The mechanism (`rei/relevant.py`)

- **Order.** One stage after deduce and bidir (and the single-shot stages before them) and before REI-best's plan, once per solve.
  The plan after it keeps the schedule it would have had; only the solve's allowance is shorter.
- **Ordinary search is not widened.** No learned procedure enters the operator tables that search reads.
- **Scan.** Each type-fitting procedure is called on the visible cases (at most 40 % of the 0.5 s; digits 0 to 9 for one missing whole
  number). It answers if the result, or one simple operator on it, is the target.
- **Relevance.** For a list target: mean similarity of result and target at least 0.5 and at least 0.15 above that of input and target. For
  any other target: it is an item of the result in every case and not an item of the input in every case. At most 2 are kept.
- **Search of its own.** For each kept one, REI's own deduce on the task "result to target", without procedures, for up to 60 % of the
  remaining cap in total. Then the typed composition of calls (`rei/taught.py`) on what is left.
- **Cap.** 0.5 reference s in total when nothing is relevant, 1.0 s when something is, enforced by the work meter. The overshoot is one
  charge at most.
- **Profile.** Single-shot, named explicitly, in every arm and every row.

Readings of the proposal to know about:
- "At most 2" limits the search of its own. The composition of calls may still try every type-fitting procedure, inside the cap, because
  in a composition the outer procedure is not visible in either procedure's own result.
- An answer of the stage is final: the profile's comparison of candidates cannot run a program that calls a learned procedure.
- The stage does not run inside the wall-budget portfolio. Everything here uses work budgets.

**Fixed before the problems.** The rule and its constants were on disk at 11:36:41 on 2026-12-22, the problem file at 11:37:42. The
constants were chosen by judgment, not fitted. Neither has been run on the 48 problems by the builder, and the builder has not read them.

## 2. Material

| what | origin | identity |
|---|---|---|
| 48 invented problems: 11 direct, 11 direct with a twist (changed inside), 14 compositions of two, 12 unrelated; 6 visible and 25 hidden cases | a same-vendor model subagent of the builder's side, who saw only `SYLLABUS.json` (with each lesson's reference), `PROBLEM_FORMAT.md` and the checkers. **Development material** | `problems.jsonl`, sha256 `2e3388303f9754cf688d26f69a8a445504d0b58f706ccc16462c749497752dad` |
| eleven invented lessons, learned in the run | the builder, for CURRICULUM-2 | `lessons/` |
| the procedures of CURRICULUM-2's 16 lessons (12 acquired) and 16 placebo lessons (11 acquired) | its full run, not relearned | sha256 `9325923e...` and `502a9b93...` (in the script) |
| dev592, dev83 (77 tasks), SM55: the 724-task scoreboard | earlier work | hashes in the script or printed by the run |

The author reports that the unchanged procedure fails on every twist, and that 5 of the 12 unrelated problems' references were checked only by
reading them.

## 3. Arms (work 10 reference s, native3, seq-8192)

| check | arm | what |
|---|---|---|
| both | BASE | the single-shot profile |
| harm | BASE+STAGE | the stage installed, nothing learned |
| harm | LESSONS, PLACEBO | the stage with the 12, or the 11, procedures |
| benefit | TODAY | the invented procedures used as in CURRICULUM-2 (composition stage first, procedures in ordinary search) |
| benefit | REPAIR | the invented procedures with the stage |

TODAY had never run under the single-shot profile. It needed one fix there: the comparison of candidates now runs programs found by the
`taught` and `argcompose` stages itself (`rei/multihyp.py::_runner`). Those routes occur only with learned procedures installed.

## 4. Score

The owner's (`docs/methodology.md`): extra right answers minus twice the extra wrong ones. Right: fits the visible cases and reproduces every
hidden case. Wrong: fits and fails a hidden case. "Lost": right in BASE, not right in the arm; gains do not offset it.

## 5. Decision (fixed here; computed by `summary.py`)

**Harm check**, on each of dev592, dev83 and SM55:
1. BASE equals the scoreboard of record: 182 right and 2 wrong, 25 and 6, 36 and 1.
2. BASE+STAGE equals BASE on every task (program, route, outcome, charged work).
3. LESSONS loses at most 3 and scores at least -2 against BASE.
4. PLACEBO: the same.

**Benefit check**, on the 48 problems:
1. REPAIR scores at least +5 against BASE.
2. On the 14 compositions, REPAIR scores at least -2 against TODAY.

Integrity: all rows present, no solve errors, every row single-shot. An integrity failure is a FAIL of both, reported as such.

Both must pass before a new test set is commissioned. If either fails, the repair stays off and the result is recorded. A pass turns nothing on
by default: `rei.solver.PROCEDURES` stays None.

A limit of the benefit check: the score does not separate learned content from any other effect of the stage (there is no placebo arm on the
48). A pass says the repair keeps a benefit on this material, not that taught content transfers to independent problems.

## 6. Reported, not decided on

- Right and wrong by kind, gained and lost, distinct tasks, wall time.
- The stage: how often it ran, what it spent (median, 90th percentile, largest), which procedures were found relevant, how it answered, and
  whether frequency-table, which alone lost 8 of 8 tried tasks, is still ever found relevant on the development sets.
- **Why direct problems are missed.** CURRICULUM-2 missed at least 11 of 18 direct problems on exactly learned lessons. After the run, each
  missed twist and direct problem is sorted into one cause: (a) the change is inside the procedure, so no call with other arguments and no step
  before or after it gives the target; (b) a call with steps around it gives the target, but the stage did not find it; (c) the procedure
  itself was not learned or is inexact. For (b) and (a) the claim is backed by a program checked on all 31 cases. The hypothesis is that
  (a) dominates. The reason is reported and not patched in this iteration. The material is not the 80 problems, so it supports the
  explanation there and does not prove it.

## 7. Run

`verda_curriculum2b.sh`, by the main session: `SMOKE=1` first (three older invented problems and 8 tasks per set, work 2 s, own folder), then the
check. Expected on 8 cores: about 15 to 30 min including build and unit gate. Basis: the scoreboard's dev592 run took 1,031 worker
seconds, there are four arms on 724 tasks, and learning took 70 s locally at a third of the lesson time.
