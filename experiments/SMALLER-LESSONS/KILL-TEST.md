# SMALLER-LESSONS, step 1: the kill test (design, before any measurement)

**Status:** **frozen** by the commit that adds this line, together with `killtest.py`, `toys_kill.py`, `verda_kill.sh` and
`tests/test_smaller_lessons_kill.py` (2026-12-22). The base is main 07eff90, which contains RELATIVE-1. Builder: neuro-a.
Material and counts: mbx. Launch: the main session, once, with `MATERIAL` set. Nothing has been measured on the 23
concepts.
Brief: `D:/Repos/rei-build/briefs/smaller-lessons.md` (owner approved 2026-12-22).

**Question.** For how many hard concepts does a chain of steps exist in which every step is within REI's measured
reach, given the pieces she kept from the earlier steps, and the last step is the concept itself?

**What a pass means.** A teacher who knows the answer can raise her to the concept. It does not show that she finds
the steps herself. Every result says so.

## Corrections to the brief, from STEPPING-STONES

1. **"0 of 33" counts tasks, not concepts.** BARE-STEP's hard half had 11 concepts with 3 bare tasks each, and 0 of 33
   tasks were solved at 10 s.
2. **"Cut finer until it passes" has no floor, so the test needs a fixed cutting rule.** A step that adds one operator
   to kept pieces is always small. Hand cutting until a step passes would therefore end in a pass unless something
   structural stops it. Two structural limits remain:
   - **Offering.** STEPPING-STONES kept 20 parts and **none calls another piece**. If kept pieces are not used by
     later searches, even tiny steps fail.
   - **Function bodies.** Steps inside a map or filter body take an element, not the task input. They can only be kept
     as procedures, never as library entries (library entries are list → list).

   So the cut is **mechanical and fixed here** (below), and mbx's choice is limited to the witness program.
3. **Parts must be cut from the witness, not written as separate natural tasks.** STEPPING-STONES' authored parts had
   a median of 6.5 nodes where not acquired, and the reach wall sat at about 5 nodes (≤ 4 nodes: 9 of 9 acquired
   alone at 60 s; 5 to 7 nodes: 4 of 21). Cut steps are exactly the subprograms the concept needs, so B ≠ C stops
   being a question of luck.
4. **The test must log whether steps use earlier pieces.** The runner computes this itself (does the kept program call
   a kept piece, yes or no) and prints only counts. Last time this needed a custodian request after the result.
5. **Runner fault carried over.** `keep_step` left a procedure registered when its check raised. The new runner removes
   it in that case, and a unit test covers it.

## Material (mbx)

**H, the hard set: 23 concepts** (mbx's counts, 2026-12-22), neutral ids K01 to K23 in shuffled order.
- **H1:** BARE-STEP's 11 hard dev592 concepts.
- **H2:** the 12 STEPPING-STONES concepts that no arm acquired.

H1 and H2 are reported apart.

**For each concept:**
- generator and reference, in the STEPPING-STONES layout;
- **exactly one witness program** in REI's kernel language.

**Why one witness:** all 23 witnesses were written before this test was designed, for ASK1-PRETEST (H1) and
STEPPING-STONES (H2). A second witness written now, knowing the rule, could favor a pass.

**mbx's counts:**
- 23 of 23 witnesses are exact on 64 generated cases, and on every defined wide input tried (14,760).
- 2 concepts have the empty list outside their domain. Their reference raises Undefined there.
- **SHA-256:**
  - concepts.json `3d305f97a1233a579fbeb18062d73e8a67c7b7e2517f5350f24ea26dfbb30603`
  - concepts.py `4b5e6c68da525de3a3a2dfdc90c0fcc5b09db0e802979668172cc7e775867f2e`
  - witnesses.json `c7eca5e80405ffcfab3ca74591879ac92b78f3e4bfa3591db6360b75e7a3d2fa`

**Shape, before skip rules** (mbx's count):

| | outer steps | element steps | bare steps |
|---|---|---|---|
| H1 | 36 | 36 | 14 |
| H2 | 133 | 24 | 48 |

- 7 concepts (4 in H1, 3 in H2) have no outer step except the concept itself. For those, everything depends on kept
  element pieces being callable inside a loop body. The runner does not change how REI offers pieces, so the test
  measures whether she can, and STOP's report names it.

An earlier adaptive cutter from mbx (`steps.json`) is withdrawn by mbx and not used.

## The cut (mechanical, in the runner)

A witness is a tree. Two kinds of step are taken from it:

| kind | which subtrees | inputs of the step task | how a kept step is stored |
|---|---|---|---|
| **outer** | every subtree of 2 nodes or more outside a higher-order function slot | the concept's own inputs | list → list: library entry; any other type: learned procedure |
| **element** | every subtree of 2 nodes or more inside a function slot (the slot's whole body included) | the values the operator passes to the body when the witness runs on the concept's inputs (recorded by wrapping the operator's apply function) | learned procedure |

**Order and outputs:**
- Steps are taught in post-order: children before parents, left to right. The last step is the whole witness, which is
  the concept itself.
- A step's outputs come from running that subtree. There are no extra references to write.
- A step is skipped (each reason counted) if:
  - it is a constant (`['lit', n]`, a digit constant, or built only from constants). A constant counts as one node and
    is cut before `['lit', n]` is expanded, so the kernel's constant trees are never steps;
  - the same subtree was already taught. **A repeat is asked once**, kept or not;
  - it is **bare**: one operator applied straight to the step's input (children only the input or constants). She
    already has it, and keeping it would only add offers;
  - it has fewer than 4 distinct visible inputs;
  - its outputs on the visible cases equal its inputs;
  - or they equal the outputs of an already kept piece.

  The last step, the concept itself, is never skipped.
- **Cases:** the custodian's draws give the concept 8 visible and 32 hidden cases, and two gate rounds of 20 (seeds as
  in STEPPING-STONES). A step's cases are its scope's values on those same concept inputs: the inputs themselves for
  outer steps, and for element steps the values the body receives (shuffled with a fixed seed, at most 8, 32 and 20).
  No input appears in two sets, except **the empty list**: where it is in the concept's domain (it appears among the
  hidden inputs), it is also asked in both gate rounds, as in STEPPING-STONES. A piece wrong only on the empty list is
  then not kept.
- **Types:** every step is asked as it is, including lists of pairs and element inputs that are nested rows (for example
  `[i, [a, b]]`). If REI cannot store the found program for its type, the step counts as **not kept** (`store_failed`).
  Nothing is reshaped.

**Each step (re-measured with everything kept so far):**
- **Solve:** today's single-shot REI (`Rei(mode='single-shot')`, native3, work budgets v8), **10 reference seconds**.
  This is BARE-STEP's budget, at which H1 is 0 of 33.
- **Gate:** STEPPING-STONES' gate. 20 broad inputs; on a mismatch, one relearn at 5 s with the mismatches added, then
  20 new inputs.
- **Keep:** only if all gate inputs are right. Kept pieces are offered in every later step.
- **On failure:** a failed step is not kept, and the chain goes on. A parent may still be reached with what was kept.

**Chain completes:** the last step (the concept) is kept and is exact on its 32 hidden cases.

**Control, in its own process.** A fresh REI holding no pieces learns the concept directly, with work equal to the
total the chain spent (cap 300 s).
- Control jobs run after the chain jobs, each in a new spawned worker. A job carries ids and a budget only, so nothing
  the chain kept (library entries, learned procedures, module registries) can reach it.
- The control REI is built before `language()` is entered, and the job refuses to run if that REI holds any piece.
- It gets **the same information as the chain's last step**: the concept's 8 visible cases, the same gate of 20 inputs,
  and the same one relearn at 5 s with the mismatches added, then the same second gate.
- **direct** is defined as the chain's acquisition is: kept by the gate and exact on the 32 hidden cases.
- So chain and control differ in the steps and pieces only, not in cases or tries.
- Expect **direct** to be true for a few H1 concepts: ASK1-PRETEST acquired 3 of the 12 hard dev592 concepts at 60 s and
  4 at 600 s.
- This lowers the highest possible K. The stopping number is set knowing it.

**Errors:**
- An exception inside one step makes **that step fail**. Its type is counted, the step is not kept, and the chain goes on.
- An exception outside the steps (material, cut or control) is a row error and makes the run INVALID.
- A row error or a row without a control result is a harness fault: the runner writes the summary, prints the INVALID
  reasons, and exits nonzero. This applies in the smoke and the full run alike.

## Measures (per concept, from the runner, counts only)

**Per concept:**
- **chain:** does the chain complete?
- **direct:** is the control exact on hidden cases?
- **uses:** does the kept concept program call a kept piece?
- **steps:** steps taught, kept and kept-wrong, by kind (outer and element);
- **piece use:** how many kept steps call an earlier piece;
- **work:** work spent, chain and control;
- **skips:** steps skipped, by reason (constant, repeat, bare, few cases, same as input, same as kept piece);
- **the concept itself:** `final_found`, `final_gate`, `final_wrong` (bench_mode's wrong);
- **cap:** whether the offering cap binds;
- **errors:** error types only, step errors apart.

No program is written to any file.

**K** = number of concepts in H where all three hold:
- **chain** is true;
- **uses** is true: the kept concept program calls a kept piece by name. A piece may itself call earlier pieces, so a
  use through another piece counts;
- **direct** is false.

A completed chain whose final program calls no piece is not evidence for the chain: she may simply have had more cases
or more tries. Such chains are printed as `K_any_chain`, outside the rule.

**Wrong answers** are counted as bench_mode counts them: a program fits the visible cases, hidden cases exist, and one
of them fails. The other kinds are printed apart.

## Stopping number (fixed now)

| outcome | condition | what follows |
|---|---|---|
| **INVALID** | H has fewer than 15 concepts; any witness not exact (mbx count); a missing row or a row error; or any kept-wrong piece above 10 % of kept pieces | no conclusion, fix the material or runner |
| **STOP** | K ≤ 4 | SMALLER-LESSONS ends. Report which limit stopped the chains: failed element steps, failed outer steps, kept pieces not called |
| **GO** | K ≥ 5 | write `PLAN.md` (arms: direct, measured steps, placebo steps with equal teacher answers; transfer; no harm on the 724) |

**Why 5:**
- The later experiment will need the measured-steps arm to beat the direct arm by at least 3 concepts.
- K is an upper bound on that arm, since the same chain is what it teaches.
- Below 5, the margin cannot clear the noise of one run.

K is counted over H1 and H2 together. Reported apart, not in the rule:
- K for H1 and for H2;
- K for outer-only chains (chains with no element step);
- `K_any_chain`: chains that complete with the control failing, whether or not a piece is called.

## Runner and material format

**Files** (branch `claude/smaller-lessons`):
- `killtest.py`, with the commands `count`, `witness`, `run` and `summary`;
- `toys_kill.py`, five builder toys for the smoke.
  - K4 and K5 are the **positive controls**: 6- and 5-operator compositions in which every step is one operator on a
    kept piece. They are meant to be out of reach directly at 10 s.
  - K4 is list → list throughout, so it goes through the library path.
  - K5 ends in a list → number step that calls kept pieces, so it goes through the procedure path.
- `verda_kill.sh`;
- `tests/test_smaller_lessons_kill.py`, covering the cut, element-input recording, nested scopes, step cases, the
  `keep_step` fix and the rule.

**Custodian directory** (outside the repository):
- **Layout:** the STEPPING-STONES layout: `concepts.json` (ids, `group` H1 or H2), `concepts.py` (`draw(id, rng)` and
  `draw_hidden(id, rng, n, exclude)`) and `witnesses.json` (one program per id). This is what mbx wrote.
- A `kill.json` listing modules and witnesses is also read, if present.
- The run's `witness` step checks every witness on all 80 of its concept's cases. Any miss is INVALID.

## Before the freeze (smoke conditions)

1. **Positive control.** A smoke at the frozen budgets (`SMOKE=1 FULL_BUDGETS=1`) must show at least one toy that
   counts in K: the chain completes, its final program calls a piece, and the control fails.
   - If none does, that is a finding about how pieces are offered. It is reported before any real run, and the test is
     redesigned or dropped.
   - Without a positive control, a STOP could not be told apart from a broken harness.
2. **Store fault found by smoke sls3 (fixed).** A list → number step whose program called a kept list → list piece
   passed the gate but could not be stored. Procedure bodies run in `rei/taught.py`'s own vocabulary, where named
   library entries do not exist.
   - The runner now stores the called library entries, transitively, as the procedure's helpers (`library_helpers`).
   - A unit test covers it, and rows print the label of every remaining store failure.
3. **Smoke sls4** (c77ca30, frozen budgets, 5 toys): **the positive-control condition is met.**
   - K = 2 of 5 (K3 and K5): the chain completes, the final program calls a piece, and the control fails.
   - Exit 0, no row errors, 0 store failures. 11 of 19 kept pieces call an earlier piece.
   - **Known before the run:** 1 of 19 kept pieces (5.3 %) passed the gate and is wrong on hidden cases. It is K4's final
     program, so K4 does not count. The INVALID limit stays at 10 % as written. With about 165 steps, a few such pieces
     could reach it.
4. **Base (done).** Merged main 07eff90. RELATIVE-1 is on by default in both modes. The merge changed `rei/deduce.py` and
   `rei/defaults.py`, and none of the kill test's files. The Verda script unsets `REI_RELATIVE` and `REI_PEER_SHARE`, so
   both the chain and the control run the default.
   - RELATIVE-1 may change which of the 23 REI solves directly. The design already handles this, with no change: such a
     concept shows `direct` true in its own control and does not count in K.
   - The thresholds are unchanged: STOP at K ≤ 4, GO at K ≥ 5 of 23.
5. **Base.** The freeze is on a main that contains RELATIVE-1's default switch, so that "today's REI" holds for both the
   chain and the control.

## Budget and run

- **Jobs:** 23, one per concept, with the steps sequential inside each.
- **Steps:** 229 before skips, about 165 after the bare skip.
- **Per step:** at most 10 s plus 5 s relearn. **Control:** up to the chain's total, cap 300 s.
- **Longest job:** about 20 asked steps, roughly 10 minutes.
- **Measured in sls4:** 19 taught steps used 67.6 s of chain work, about 3.6 s per step, and the controls used 57.0 s.
  The chain step took 21 s of wall time, and the whole script under 2 minutes.
- **Estimate for the real run:** the real steps are harder, so at most 15 s each, plus the controls, on 8 workers. The
  longest job (about 20 steps plus a 300 s control) bounds the run at about 10 minutes of work. Expect **10 to 20
  minutes of wall time**, including the native build.
- **Laptop:** unit tests only (the cutter, element-input recording, skip rules, the `keep_step` fix), one worker.

## Disclosures

- Development evidence.
- Witnesses and concept code are written by a same-vendor model (mbx).
- The builder never opens the material or any custodian folder, and sees counts only.
- **All 23 concepts are spent development material.**
  - H1 is scoreboard material, used in ASK1-PRETEST and BARE-STEP.
  - H2 was used in sts1 and counted since in FORM-CHECK, PAST-FOUR and PAST-FOUR-2.
  - mbx wrote all witnesses and the H2 references, and knows both sets' earlier results.
- The taught store already holds 5 of the inner steps (4 from H1, 1 from H2) and none of the whole concepts.
- If the test says GO, PLAN.md needs new transfer tasks, because the old ones are spent.
