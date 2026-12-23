# VISIBLE-1: with the step's own pieces visible to ordinary search, how many of the 59 steps are built? (plan, before running)

**Status:** plan, switch, runner and tests, 2026-12-22, written before any run on the material. This is a development
check after the SMALLER-LESSONS diagnoses. The concepts are spent, so it cannot pass anything by itself. It decides only
whether a new frozen kill test on fresh concepts is justified.

**Why:** DIAGNOSIS-2 found that 39 of 47 inner steps and 10 of 12 roots, which stay unbuilt even with correct children
installed, need a learned-procedure piece in a way the only stage that sees procedures cannot express. Procedures are
hidden from ordinary search while rei/relevant.py's stage is on (relevant.py:243, taught.py:157). A bare enumerator
with the pieces visible found 41 of 47 inner and 10 of 12 roots, but that was a best case: it had only the needed
operators.

## The switch (rei/taught.py, OFF by default)

- `taught.VISIBLE` is a set of procedure names, empty by default.
- `taught.visible(names)` sets it for a block and restores it on exit, also after an exception.
- While the store is hidden, `taught.install` adds **only those names** to the operator table that ordinary search
  reads. That means DEDUCE, BIDIR's enumerator (and so its loop-body pools, when a procedure's types fit an element
  function) and REI-best.
- **With the set empty, behavior is identical to today.**
  - A hidden store adds nothing.
  - A store that is not hidden adds everything, as before.
  - Tests: `tests/test_visible1.py`.
- **Never the whole store.** CURRICULUM-2 lost right answers when every procedure was visible, which is why the store
  is hidden.
- Existing stages keep their order, and the procedure stage still runs.
- No other solve sees the switch: it is set only inside this check's cells.

**Regression run locally:** `tests/test_curriculum2b`, `tests/test_arm_isolation` and `tests/test_teach` pass (28 tests,
switch off).

## Design

**Material:** the same 23 concepts and custodian files. The 59 steps are DIAGNOSIS-1's "not built from given pieces",
selected from the committed `results/diag1/steps.jsonl` by id and step. A unit test checks the selection gives 47 inner
and 12 roots.

**Phase 1:** a replay of run 1 (`diag.replay`, with the frozen kill-test functions) gives each step's held pieces,
children and cases, exactly as in DIAGNOSIS-1.

**Phase 2:** four cells per step, each in a fresh process. Each cell holds run 1's pieces plus the step's children,
installed as in DIAGNOSIS-1's W cells. Every cell uses the same gate and relearn (half the work) and the full operator
table.

| cell | the step's procedure children | work |
|---|---|---|
| H10, H60 | hidden (today) | 10 s, 60 s |
| V10, V60 | **visible**: `taught.visible(the step's procedure children)`, only those | 10 s, 60 s |

- The step's list → list children are library entries and visible in every cell, as today. Run 1's other procedures
  stay hidden in every cell.
- **Per step:** found, kept by the gate, right on the hidden cases, gate rejection, and whether the found program calls
  an offered piece. Also DIAGNOSIS-2's offering reason and class. Ids and counts only.

## Rule (fixed now)

**INVALID** if any of these holds:
- a cell error;
- the switch is not restored;
- the selection is not 47 + 12;
- the hidden cells do not reproduce DIAGNOSIS-1, step for step: H10 and H60 must be kept exactly where W10 and W60
  were. Those are 0 of 59 by construction, and work budgets are deterministic, so any mismatch is a fault.

**A new frozen kill test on fresh concepts is JUSTIFIED** if V60 builds both:
- **at least 24 of the 47 inner steps**, right on the hidden cases;
- **and at least 5 of the 12 roots**, right on the hidden cases;
- **and** at most 10 % of the pieces V60 keeps are wrong on the hidden cases.

Otherwise it is **NOT JUSTIFIED**.

**Why this bar, accepting the main session's proposal with one addition:**
- 24 of 47 is half of the inner steps. The bare best case found 40 of 47 right. If full REI, with its whole
  vocabulary, gets less than half of that with the pieces visible, a new kill test would most likely stop again.
- 5 of 12 roots matches the kill test's own GO threshold of 5. Fewer roots built means fewer concepts could complete
  a chain.
- **The addition:** a cap on kept-wrong pieces (10 %, the kill test's own limit). Visible pieces could buy builds
  with wrong fits, and those would poison a chain.

**Reported, outside the rule:**
- every cell for inner steps and roots;
- V60 right by offering reason (input beside the call, two calls, in a body);
- how many V60 builds call an offered piece;
- kept-wrong per cell.

**What a JUSTIFIED does not show:**
- that the switch is harmless on the 724, which is not measured here and would be required before any default;
- that it helps on fresh concepts, which only the new frozen kill test can show.

## Budget and run

- **Smoke:** `SMOKE=1` on the builder's toys, budgets 1 s and 5 s. It fails (exit 3) unless the switch builds all
  three toy shapes in V60, one per offering reason.
  - Locally (3 toy cells, Python backend) the two-call toy root was built only with the switch on (1.0 s). The other
    two shapes were also built with it off.
  - So the toys check that the switch works and is restored. They do not show the loop-body path using a piece.
- **Full run:**
  - phase 1 replays 23 concepts (about 900 reference s of work);
  - phase 2 runs 59 × 4 cells, at most about 10,000 reference s.
  - At sd1's rate, that is about 8 to 15 minutes on a 4 to 8 CPU machine.
- **Command:** `MATERIAL=<the custodian directory> bash experiments/SMALLER-LESSONS/verda_vis1.sh`

## Disclosures

Development evidence on spent, same-vendor material (mbx). The children installed come from the witness, a teacher with
the reference program. The switch is a development change to `rei/taught.py`, off by default. It changes nothing
unless `taught.visible` is entered.

## Result (run vs1, appended after the run; the plan and rule above are unchanged)

**Run:** `a33f26f`, job rei-build/vs1, launched by the main session on Verda (AMD EPYC 7B13, 4 CPUs), 25 minutes, exit 0.
The smoke built all three toy shapes in V60.

**Aggregates:** `results/visible1/` (`vis1-summary.json`, `vis1.jsonl`; ids, flags and counts only).

### Verdict under the frozen rule

**NOT JUSTIFIED.** V60 built 22 of 47 inner steps right on the hidden cases, and 24 were needed.
- The other conditions held: roots 10 of 12 (5 needed), kept-wrong 1 of 33 (3 %, 10 % allowed).
- Integrity: 0 cell errors, the switch was restored everywhere, and 0 hidden mismatches. H10 and H60 reproduce
  DIAGNOSIS-1 step for step.
- **No new kill test follows from this run. The bar of 24 is not moved.**

| right on hidden cases | H10 | H60 | V10 | V60 |
|---|---|---|---|---|
| inner (47) | 0 | 0 | 12 | **22** |
| roots (12) | 0 | 0 | 8 | **10** |

- Kept-wrong was 0 in every cell except 1 at V60, an inner step.
- All 32 V60 builds call an offered piece.

**V60 right, by offering reason:**

| reason | inner | roots |
|---|---|---|
| input used outside the call | 11 of 24 | 1 of 1 |
| more than one procedure call | 7 of 11 | 2 of 2 |
| one call, the rest on its values | 3 of 6 | 0 of 1 |
| procedure inside a loop body | 1 of 4 | 7 of 7 |
| no procedure | 0 of 2 | 0 of 1 |

### Descriptive reading

- **Visibility was a real cause of the failures.** Making only the step's own pieces visible took the same 59 steps from
  0 to 32 right. It does not explain the other 27.
- **This is a best case for choosing pieces.** The children came from the teacher's program, and only the step's own
  pieces were shown.

**The 27 that V60 did not build right**, read from the committed rows (V60 flags, DIAGNOSIS-2's bare enumerator):

| group | count | by reason |
|---|---|---|
| found, but rejected by the gate (3) or kept and wrong (1) | 4 | one call 2, input outside the call 1, two calls 1 (all inner) |
| **not found, although the bare enumerator finished in under 5 s** | **16** | input outside the call 12, two calls 2 (inner); one call 1, no procedure 1 (roots) |
| the bare enumerator needed the full 60 s or found nothing | 7 | in a body 3, no procedure 2, one call 1, two calls 1 (all inner) |

**The 16 of the second group:**
- All have a 3-operator assembled program. 12 of them are inner steps, each with one library piece and one procedure
  piece, beside another use of the input.
- **Which stage should have built them, from the code:** only BIDIR's forward enumerator (`exnihilo/search.py:_gen`,
  called from `Rei._bidir`, rei/solver.py:495-499) enumerates an arbitrary operator over two terms built from the
  input.
  - DEDUCE builds by inverse rules.
  - The procedure stage cannot express such a program.
  - REI-best's peers are not built to compose given named operators.
- In the full vocabulary such a program sits at level 3, behind every combination of one-operator terms.
- **The forward phase's share:** FORWARD × BIDIR = 0.2 × 0.2 = 4 % of the solve under the default schedule
  (rei/defaults.py:78, `NEW_SCHEDULE`). That is about 2.4 s of the 60 s. The V60 cells of these steps spent 52 to 60 s
  and found nothing.
- So the pieces were visible, but the program using them stayed at level 3 behind a full vocabulary, inside a small
  share of the budget.

## Owner decision after the result (2026-12-23)

**Decided after seeing the numbers.** The frozen verdict above stays exactly as recorded: NOT JUSTIFIED, with inner
V60 at 22 of 47 and 24 needed. That record is not changed.

**The owner's words** (relayed by the main session): "we can change the rules if the results are overwhelmingly
positive. a cutoff threshold doesn't make that much sense tbh, a relational one or smt does? like if it was a NET
positive then yeah by all means".

**Paired against the hidden cells:**
- **V60 won 32 of 59 steps:** 22 inner, 10 roots, right on the hidden cases where H60 built none.
- **It lost 0.**
- **It kept 1 wrong piece of 33.**

**Owner's decision:** the line moves forward to a test on fresh concepts (LESSONS-2). From here on, decisions use the
paired comparison against the baseline, not a fixed count.

**What this does not change:** this is still development evidence on spent concepts, and it was read after the result.
Only the fresh-concept test can show the effect on material REI has not seen.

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
