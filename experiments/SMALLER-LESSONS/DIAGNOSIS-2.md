# SMALLER-LESSONS diagnosis 2: why are steps not built even with correct pieces? (plan, before running)

**Status:** plan and runner, 2026-12-22, written before the run. Descriptive. The frozen kill test, its STOP and
DIAGNOSIS-1 are unchanged.

**Question:** DIAGNOSIS-1 found 47 of 62 inner steps (and 12 of 21 roots) not built at 60 s even with every child
installed as a correct piece. With the children in hand such a step should be a very small program. Why is it not
built?

## What the code says before measuring (read, not run)

Three facts from reading the solver, which the run will check against the material:

1. **Learned procedures are hidden from ordinary search.**
   - Every kept piece that is not list → list is stored as a learned procedure (`killtest.keep_step` →
     `rei/taught.py store`).
   - While rei/relevant.py's stage is on, which `stones.solve` turns on whenever REI holds a procedure,
     `taught.HIDDEN[0]` is True. `taught.install` (rei/taught.py:154-159) then adds nothing to the operator table, so
     DEDUCE, BIDIR's enumerator and REI-best never see a procedure.
   - Procedures are reachable only through `relevant._search` (rei/relevant.py:121-170). Its grammar is narrow:
     - one call of one procedure on the task's input;
     - then either nothing, one unary list operator from `taught.UNARY`, or DEDUCE on the call's values alone.
   - So that grammar cannot express two procedure calls, a procedure call next to another use of the input, or a call
     inside a loop body.
2. **Loop bodies come from small pools.**
   - BIDIR's enumerator (`exnihilo/search.py:_gen`, higher-order branch) fills a map, filter or fold body only from
     element-function pools (`make_pools_count`, search.py:216-228).
   - Pools hold at most 3 operators. They are built over the number domain 0..99, only for number-input bodies (others
     get an empty pool), and only from the live operator table, where procedures are hidden.
3. **Library entries (list → list) are visible everywhere:** `Rei._named` installs them as named operators.
   - The native enumerator calls them through Python fallbacks.
   - Single-shot REI offers all of them (no relevance limit), and DIAGNOSIS-1 found the cap never binding.

## Material and runner

The 47 + 12 steps are taken from DIAGNOSIS-1's committed `results/diag1/steps.jsonl` by id and step index. The cut is
deterministic, so the index names the same step. The custodian files are read only by the runner on Verda.
Runner: `diag2.py`. Script: `verda_diag2.sh`. Tests: `tests/test_smaller_lessons_diag2.py`.

**Per step, in a fresh process:**
1. **Install the children:** the step's children are installed exactly as in DIAGNOSIS-1's W cells (`keep_step` on
   the witness subtree), and the store kind of each (library or procedure) is noted.
2. **Assembled program:** the step's subtree with each child replaced by a call of its piece. Recorded:
   - operator nodes (the enumerator's level), with constants expanded as the kernel builds them;
   - nodes with a constant counted as 1;
   - depth.
3. **Offering:**
   - library pieces and procedure pieces;
   - whether the procedure stage's grammar can express the program (one call, on the input, outside any body, with the
     rest a function of the call's values), with the reason when it cannot;
   - procedure calls inside a loop body;
   - whether library pieces and procedures are in the live operator table of a solve (`language()`, `ab_ctx()`, the
     relevance stage on, `_named()`).
4. **Vocabulary:** every other operator against that live table. Counted by family only: kernel base, positional,
   A3 / extras, higher-order, digit constant, other.
5. **Caps:**
   - the kernel's size limit (48) and depth limit (9);
   - every loop body against the pool limits (more than 3 operators, a non-number input, or a piece inside it).
6. **Direct test:**
   - **Kernel:** does the assembled program, with all pieces installed and unhidden, fit the step's 8 visible and
     32 hidden cases?
   - **Bare enumerator:** the Python enumerator, given ONLY the assembled program's operators and the installed
     pieces, at 60 s of work. Recorded: found (visible fit), right (hidden cases), the work when found, and the level
     reached when not.

## Classes (fixed now, applied in this order)

| class | condition |
|---|---|
| assembled program does not fit | the kernel check fails (would be a fault of the cut or installation) |
| **piece never offered** | a procedure piece is needed and the procedure stage's grammar cannot express the program (reason recorded) |
| **operator absent from the vocabulary** | an operator is not in the live table of a solve |
| **over a cap** | over the kernel's size or depth limit, or a loop body over the pool limits |
| **offered and in range, not reached in order** | none of the above, and the bare enumerator finds it within 60 s |
| **assembled program not actually small** | none of the above, and even the bare enumerator does not find it |

**Reported:** counts by class (inner and roots apart), the distribution of assembled sizes per class, operator families,
the grammar reasons, and the work at which the bare enumerator found each program.

For the largest class, `RESULT` will name the exact code location and the smallest change that would remove the block,
with a guess at its cost on the 724. Nothing is implemented here. If most cases stay unexplained, `RESULT` gives one
precise question for an outside expert, in under 300 words.

## Budget

- **Steps:** 59, one fresh process each.
- **Per step:** at most 60 s of bare enumeration plus installation.
- **Estimate:** about 6 to 10 minutes on 2 workers at sd1's rate.
- **Smoke:** `SMOKE=1` on the builder's toys, every toy step with children, a 2 s bare enumerator.

## Disclosures

Development evidence, same-vendor material (mbx), spent concepts.

**The installed pieces come from the witness** (a teacher with the reference program), and so does the assembled program
(the witness's own shape). A different decomposition might be reachable where this one is not.

## Changed after the toy smoke (sd2b, c283c2c), before any real data

The smoke on the builder's toys stopped on its own fault check. No material had been read. It found two faults in this
diagnosis's harness, not in REI. The classes and their order are unchanged.

**1. KeyError in 3 of 19 toy steps.**
- **Cause:** the loop-body check read `cosmos.HIGHER[name]` after `ab_ctx()` had exited. That context installs
  `h_map` and `h_filter`, so the key was gone.
- **Fix:** the element input kinds are captured while the operators are installed (`body_over_pool(asm, hkind, pieces)`).
- **Error field:** it now records the exception type, the key of a KeyError and the innermost file:line
  (`error_label`). It never records program text.

**2. "Assembled program not small" for 2-operator programs: a harness fault.**
- There is no depth or size comparison in the rule. Depth 3 against a limit of 2 is not in the code: the only depth
  limit used is the kernel's `MAX_DEPTH = 9` (engine/exnihilo/cosmos.py:10).
- **Cause:** the bare enumerator ran with an operator table cut down to the assembled program's operators. A library
  piece's body runs through `cosmos.execute` on the live table, and its own operators were missing from the cut-down
  table. So every library piece evaluated to "undefined", and no program containing a piece could fit.
- Found by running one toy step locally: every candidate with the piece had undefined outputs.
- **Fix:** in the bare table, each library piece's body runs on the full operator and higher-order tables
  (`restricted_ops`). Only the enumeration is limited to the assembled operators.
- Locally, the toy steps that read "not small" now read "offered and in range, not reached in order", with the bare
  enumerator finding the 2-operator program at under 0.1 s of work.
- So the wrong class did hide "in range, not reached". It would have done the same on the real steps.

**Tests:** `tests/test_smaller_lessons_diag2.py` covers both faults and the error label.

**Not changed:** the bare enumerator's budget (60 s; 2 s in the smoke), the classes and their order, and the step
selection.

## Result (run sd3, appended after the run; the plan and the pre-data changes above are unchanged)

**Run:** `6d81b9a`, job rei-build/sd3, launched by the main session. Verda, 2 workers, 2 minutes. Exit 0, 0 step errors.
The toy smoke was clean.

**Aggregates:** `results/diag2/` (`diag2-summary.json`, `diag2.jsonl`: ids, flags, counts and operator families only).

| class | inner (47) | roots (12) |
|---|---|---|
| **piece never offered** | **39** | **10** |
| offered and in range, not reached in order | 6 | 2 |
| over a cap (a loop body over the pool limits) | 1 | 0 |
| assembled program not actually small | 1 | 0 |
| operator absent / does not fit | 0 / 0 | 0 / 0 |

**Why never offered** (the procedure stage's grammar):

| reason | inner | roots |
|---|---|---|
| input used outside the call | 24 | 1 |
| more than one procedure call | 11 | 2 |
| procedure inside a loop body | 4 | 7 |

**Facts read from every step:**
- **Size:** assembled programs are small, 2 or 3 operators in 43 of 47 inner steps and in 11 of 12 roots.
- **Vocabulary and caps:** no operator was absent from the live table, no kernel cap was exceeded, and every assembled
  program fits its cases.
- **Visibility:** all library pieces were visible in the live table. 0 procedures were: the hiding works as read from
  the code.
- **Pieces:** 45 of the 47 inner steps need at least one procedure piece. 11 of the 12 roots do.

**Bare enumerator** (only the assembled program's operators and the installed pieces, procedures unhidden, 60 s):
- **Inner steps:** 41 of 47 found, 40 right on the hidden cases.
- **Roots:** 10 of 12 found, all right.
- **What `bare_work` measures:** the work of the whole bare run, not the time to the find. The run goes until its
  levels are exhausted or 60 s are used.
  - 35 inner steps and all 10 roots exhausted their levels in under 5 s (35 inner steps in under 0.7 s). Their finds
    happened within that work.
  - **6 inner steps were found only in runs that used the full 60 s** (60.02 to 60.67 s, the excess being the last
    batch past the check). They are inside the budget, with the time to the find unknown and up to 60 s. They are
    reported apart: 5 of them are "piece never offered", 1 is "not reached in order".
- **8 steps not found:**
  - 6 of them stopped after level 1 or 2 with almost no work. Their candidates ran out: 5 are procedure-in-body or
    single-call steps, whose bodies the restricted pools did not supply.
  - The others are 1 over a cap and the 9-operator step.
  - This is a limit of the bare check, not evidence about REI.

### Reading

**The block is the offering, not size or vocabulary.**
- 39 of 47 inner steps and 10 of 12 roots need a procedure piece in a way the only stage that sees procedures cannot
  express.
- The most common case is a call next to another use of the input (24 inner steps).
- The same assembled programs, a few operators each, are found by a bare enumerator in 41 of 47 inner and 10 of 12 root
  cases when the pieces are visible as operators.

**Caveats:**
- **The bare enumerator is a best case.** It was given exactly the operators needed and the correct pieces, so its
  times are not what full REI would take with its whole vocabulary.
- **"Never offered" describes the grammar and this witness's decomposition.** It is not proof that offering the pieces
  would solve the step: full search might still miss it, or find a wrong fit first.
- **The SMALLER-LESSONS STOP stands for the setup it tested,** which is today's offering of kept pieces.

**Code location of the largest class** (read, not changed):
- `taught.HIDDEN[0] = True` while `relevant.installed()` is on (rei/relevant.py:243).
- `taught.install` then returns no procedure (rei/taught.py:157).
- The only route left is `relevant._search` (rei/relevant.py:121-170).

**Smallest change that would remove the block, not implemented:** during a solve, offer to ordinary search the few
pieces that are relevant to that solve, as named operators. It is checked next as a development switch, VISIBLE-1. The
cost on the 724 is unknown: CURRICULUM-2 lost right answers when all procedures were visible, which is why the store
was hidden.

## Annotation (2026-12-23): the hidden-helper fault

This is annotation only. The verdict and every number above are unchanged.

- **The fault:** this experiment solved with learned procedures hidden from ordinary search (rei/relevant.py
  `installed()`, `taught.HIDDEN`). Under that setting, a kept library entry (a list piece) that calls a learned procedure
  stops running, because its helper is hidden. sm0 found this; LESSONS-3 measured it.
- **What it means here:** where the run kept such pieces, results that depend on them may be understated, and a
  negative result may be more negative than the mechanism deserves. How much is not known: whether any kept piece here
  called a procedure is not recorded.
- **Since 2026-12-23**, rei/taught.py keeps such helpers visible by default (`taught.HELPERS`; see
  experiments/LESSONS-3/RESULT.md). The behavior is identical whenever no library entry calls a procedure.
  `REI_TAUGHT_HELPERS=0` restores the behavior this run had, for exact replays.
