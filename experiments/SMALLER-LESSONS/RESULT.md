# SMALLER-LESSONS kill test: result (2026-12-22)

**Run:** freeze `261226c` (main 07eff90, RELATIVE-1 on by default). Job rei-build/sl1, launched once by the main session
on Verda: AMD EPYC 9655, 4 vCPUs, 2 workers, work budgets v8, native3. 3 minutes, exit 0.

**Material:** 23 hard concepts with one witness program each, written by a same-vendor model (mbx) before this test was
designed.
- **H1:** 11 hard dev592 concepts.
- **H2:** 12 STEPPING-STONES concepts no arm acquired.

The three SHA-256 hashes match the freeze. All 23 concepts are spent development material.

**Aggregates:** `results/run1/` (`summary.json`, `rows.jsonl` with ids, flags and counts only, `witness.json`,
`summary.log`, `env.txt`, `data_sha256.txt`, `unit.log`, `run.log`). No program was written by the runner.

## Verdict under the frozen rule

**STOP.** K = 1 of 23 (H1 1 of 11, H2 0 of 12). The rule stops at K ≤ 4. SMALLER-LESSONS ends here; no PLAN.md follows.

Integrity:
- 23 of 23 witnesses are exact on their concepts' 80 cases.
- 23 rows; no row error, no step error, no missing control, no store failure.
- Kept-wrong is 1 of 50 kept pieces (2.0 %, limit 10 %).
- The offering cap never bound (0 of 23 rows).

| | count |
|---|---|
| chains that complete (concept kept, exact on hidden) | 2 (K09, K13) |
| of those, the final program calls a kept piece | 2 |
| of those, the control also acquires the concept | 1 (K09) |
| **K** | **1 (K13, H1)** |
| controls that acquire the concept | 1 (K09) |
| steps taught / kept (outer, element) | 105 / 35, 28 / 15 |
| kept pieces calling an earlier piece | 7 of 50 |
| steps skipped: bare / repeat / other reasons | 82 / 14 / 0 |
| work: chains / controls (reference s) | 916.6 / 802.6 |

What a pass would have meant: a teacher who knows the program can raise her to the concept, one measured step at a
time. With the cut fixed and every step re-measured with the pieces she holds, that worked for 1 of the 23 hard concepts.

## Where the 21 failing chains break (descriptive, from `rows.jsonl` only)

This is a reading of the frozen run's counters. There was no new run, no threshold changed, and the material was not
opened.

The rows hold per-concept counts, not per-step order or per-step outcomes. That limits what they separate.

**(a) An inner step not solved or not kept: 17 of 21.**
- Of these, 4 kept no inner piece at all (K04, K05, K10, K20) and 13 kept some.
- Across the 21 failing chains, 40 of 102 inner steps were kept (39 %):
  - outer steps 28 of 77 (36 %);
  - element steps 12 of 25 (48 %).
- H1 kept 10 of 25, H2 30 of 77.
- **Implies:** most failures happen before the last step. Many of the witness's own subtrees are out of reach at 10 s
  even with the smaller pieces held. The bottleneck is reaching small steps, not composing at the end.
- **Not separable from the rows:** whether the step that failed was early or late, or whether it failed because a child
  piece was missing.

**(b) Steps solved but the piece not kept: not separable for bare steps; 0 otherwise.**
- Pieces lost after solving are visible in only two ways: a store failure (0) or a gate rejection. A gate rejection
  falls under (a), because the step is not kept.
- The 82 bare skips are skipped by design and never solved. A bare step is one operator applied straight to the input,
  which the search already has as one node.
- That skip is correct when the operator's arguments are the input or a digit. It may lose a piece when an argument is a
  constant of 10 or more, which the kernel builds from several nodes (`['lit', n]` expands to a small tree).
- The rows do not record which bare steps had such constants.
- mbx's count before the run was 62 bare steps "on the input". The runner's 82 also counts operators with constant
  arguments and element-scope bare steps.

**(c) Every inner piece kept, the last composition not found: 4 of 21** (K03, K16, K18, K21).
- K16 and K18 have a single inner step. K03 has two, and K21 has three element steps.
- K21 found a final program that failed the gate; the other three found none.
- **Implies:** for these four, holding all the witness's pieces was not enough to compose the concept at 10 s.
- This is the case a better use of held pieces (offering or composing them) would address.

**(d) A piece kept but not offered: no evidence of withholding; use is rare.**
- The cap never bound, so no kept piece was withheld by the offering cap.
- Kept pieces were seldom called: 7 of 50 kept pieces call an earlier piece overall, and in the 21 failing chains 2 of 40
  do.
- 7 concepts have no outer step except the concept itself (K01, K04, K05, K06, K10, K20, K21). Everything there
  depends on element pieces inside a loop body. Of their 15 element steps, 6 were kept, and 1 of the 7 found a final
  program (K21, gate failed).
- **Not separable from the rows:**
  - whether a later step failed because its child piece was absent (an (a) case) or present but unused (a (d) case);
  - whether element procedures are visible to the search inside map and filter bodies.

**Smallest extra counter that would separate them** (for a later version; this run stays as it is):
- **Per taught step:** the number of its direct non-skipped child steps, how many of them were kept, and whether the
  found program calls one.
  - "All children kept, step failed" isolates (c)/(d) at every level, not only the last.
  - "A child failed" isolates (a) chains.
- **For (b):** per bare skip, whether an argument is a constant of 10 or more.

## What this shows and what it does not

**Shows (development material, one run, teacher with the reference program):**
- Cutting a known program into its own subtrees and teaching them one at a time, each re-measured with the pieces
  held, raised REI to 1 of 23 hard concepts that the matched control missed.
- In 17 of 21 failures, some witness subtree stayed out of reach at 10 s. In 4, all pieces were held and the last
  composition was still not found.
- Kept pieces were rarely called by later steps: 7 of 50.

**Does not show:**
- Whether a different cut, a larger per-step budget or another witness would raise more. The stopping number was set
  for this cut and budget.
- Whether element pieces are usable inside loop bodies. The rows cannot separate unused from unavailable.

**Limits:**
- One run on 4 vCPUs. Work budgets make the outcome independent of the vCPU count.
- Same-vendor material, spent: H1 is scoreboard material, and H2 was used in sts1 and later counts.
- The witnesses are mbx's and are not necessarily the shortest programs.
- The taught store already held 5 of the inner steps.
- The positive control (sls4) showed the harness can produce K > 0, so the STOP is not a harness artifact.

## How pieces were offered: a limit read from the code (annotation, 2026-12-22)

This is read from the code, not a measured cause. The verdict and every number above stay as they are.

- **Procedures were hidden from ordinary search.** Every kept piece that is not list → list was stored as a learned
  procedure. Whenever REI held a procedure, `stones.solve` (experiments/STEPPING-STONES/stones.py:237, which the kill test calls through `killtest.learn`) solved inside
  `relevant.installed()`. That context sets `taught.HIDDEN[0] = True` (rei/relevant.py:243), and `taught.install` then
  adds no procedure to the operator table (rei/taught.py:157). So DEDUCE, BIDIR's enumerator and REI-best never saw a
  procedure piece.
- **The only route to a procedure was `relevant._search`** (rei/relevant.py:121, called from `stage` at line 197). Its
  grammar is:
  - one call of one procedure on the task's input;
  - then nothing, one unary list operator from `taught.UNARY`, or DEDUCE on the call's values alone.
- **What that grammar cannot express:** a program with two procedure calls, a procedure call next to another use of
  the input, or a procedure call inside a map or filter body.
- **List → list pieces were not affected:** they were library entries, named operators that every stage saw.
- Whether this limit caused any particular failure is not measured here.
- DIAGNOSIS-2 (`DIAGNOSIS-2.md`) checks this limit step by step against the assembled programs.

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
