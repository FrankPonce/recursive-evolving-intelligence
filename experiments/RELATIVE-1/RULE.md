# RELATIVE-1: frozen rule (2026-12-22). Rule and runner are committed together, before the search part is built

Plan: `experiments/PAST-FOUR/PLAN-RELATIVE-FILTER.md` (branch `claude/past-four-blocks`, `7297b7d`), approved by the
main session with four additions. Step 0: `STEP0.md` here (`c5a7f57`): the form is expressible with existing
operators; no new operator. Development evidence. Rule author and reviewer: the auditor. Builder: lang-str. Material of
the 60: the custodian (mbx), from `SPEC-60.md` on the plan's branch. Runs: the main session, once.

## What is built (the contract the runner relies on)

1. **Only `rei/deduce.py` and the switch.** In the core search, after the element-alone candidates of a chain state
   have failed, deduce tries relative candidates: a filter `v ⊙ A` or a map of `v` and `A`, where A is an aggregate of
   **the list the core reads** (the chain's output).
   - Aggregates, in this order: sum, length, largest, smallest, first, last.
   - Comparisons, in this order: greater, less, equal, not equal, greater or equal, less or equal.
   - Map bodies, in this order: `v - A`, `A - v`, `v + A`, `v // A`, `v mod A`. **Five, not four:** the plan said
     "subtract" and the 60's specification lists both orders, so both are built. Step 0 checked four; the fifth gets the
     same check in the build's unit test.
   - Chain depth 0, 1 or 2 only (step 0: every such chain fits the kernel with the shortened constants).
   - Programs are assembled as in `STEP0.md`, with its two rewrites for relative candidates only (a digit constant reads
     the input; a reversed answer reverses the list inside the rows). Approved, on condition of a unit test that the
     rewritten program equals the unrewritten one wherever both run.
2. **Guard:** a relative candidate is accepted only if its aggregate takes at least two different values across the
   visible cases.
3. **Switch:** `rei.deduce.RELATIVE`, default False. The environment variable `REI_RELATIVE=1`, read when
   `rei.deduce` is imported, sets it True (spawned workers inherit it). It acts wherever deduce runs, in both profiles.
   With it off, deduce's results and charges are unchanged.
4. **Counter for the crowding report:** `rei.deduce.RELATIVE_STATS`, a dict with cumulative `tries` (relative candidates
   tested), `units` (work units charged while relative candidates were being tested and assembled; 0 outside work
   mode) and `answers` (times deduce returned a relative candidate).
5. **Unit tests, `tests/test_relative1.py`, part of the unit gate:**
   - with the switch off, deduce returns the same program and charges the same units as main on a fixed sample;
   - `cosmos.OPS` and `cosmos.HIGHER` have the same keys before, during and after a relative solve, and the enumerators'
     pools are the same objects' contents with the switch on and off (ordinary search does not grow);
   - a relative filter and a relative map are found on made-up tasks, on the input and behind one step, within the
     kernel's limits, and the same in the Python kernel and native3;
   - the guard rejects a relative candidate whose aggregate is constant across the visible cases;
   - the two rewrites give the same values as the unrewritten program;
   - a found relative program can be learned, kept and executed again (`Rei.learn`, `memorable`), which step 0 did not test.

**Known limit, accepted:** on an empty list the program is an error where first, last, largest or smallest has no
value. Decision: **the 60 contain no empty input**, visible or hidden. The development sets are left as they are; an
answer that fails on an empty hidden input counts as wrong there, as any other.

## Runs (`verda_relative.sh`, one machine type, native3, work 10 s, accounting of record)

| | off | on |
|---|---|---|
| single shot, dev592 / dev83 / SM55 (the 724) | this tree, switch off; and main (identity) | `REI_RELATIVE=1` |
| lifelong, cascade, 8 dev592 streams x 8 sessions | this tree, switch off; one stream on main (identity) | `REI_RELATIVE=1` |
| the 60 (`R60-io.json`, staged by the main session; never seen by builder or auditor) | switch off | `REI_RELATIVE=1` |
| crowding (`crowding.py`, the 724, switch on) | | work units spent on relative candidates |

Each arm is its own invocation with one arm, so no state is shared between off and on.

## The rule. ADOPT only if every line holds

Score of a set = (right on − right off) − 2 x (wrong on − wrong off). Right = hidden-valid; wrong = fits the visible
cases and fails a hidden case.

| | condition | fixed number |
|---|---|---|
| 1 | the 724: total score | at least **+5** |
| 2 | the 724: every set's score | at least **−2** |
| 3 | lifelong, 8 streams: score (the usual measure: hidden-valid and wrong fits over learning and exam solves) | at least **0** |
| 4 | switch off: rows identical to main on the 724 and on one lifelong stream | all identical |
| 5 | the 60, half that needs the form: opened | at least **12 of 30**, with at most **2** new wrong answers |
| 6 | the 60, trap half | at most **1** lost and at most **1** new wrong answer |
| 7 | the 60, overall: opened − lost − 2 x new wrong | at least **+8** |
| 8 | unit gate (including `tests/test_relative1.py`), both backends | passes |

Opened = right with the switch on and not right off. Lost = right off and not right on. New wrong = wrong on and not
wrong off. Lines 5 to 7 are computed by the custodian with the key (`r60_summary.py`); lines 1 to 4 and 8 by
`verdict.py` on the machine. **Any gate missing or failing (4, 8, an incomplete run, a custody breach) means NO
VERDICT, not a pass.** One run; no second iteration under this rule.

Verdict words: **ADOPT** (all eight), **KEEP OFF** (a numbered condition fails), **NO VERDICT** (a gate).

## Reported with the verdict, deciding nothing

- **Crowding:** per set, the work units relative candidates took on tasks where deduce returned no relative answer, as a
  share of all charged work, with the median and the largest per task; and, for every task lost on the 724, the stage
  that solved it with the switch off. That is where crowding would show.
- Per set: opened and lost counts, and `RELATIVE_STATS` totals.
- The 60: totals per kind (filter, map), per aggregate, with and without a step, and trap types V and K.
- Lifelong: per stream, and how many kept relative programs were reused later (if the rows show it).

## Limits that the result must carry

- **A pass shows the form works where it is needed, not how often it is needed.** dev83 and SM55 had no such task
  among 58 failures; all 8 known cases are on dev592 and were the reason for the change, so lines 1 and 2 are expected to
  pass and prove little. Lines 5 to 7 are the test.
- The 60 were written to the form by a same-vendor author who knew it.
- Development evidence. Sealed families are the owner's decision.
