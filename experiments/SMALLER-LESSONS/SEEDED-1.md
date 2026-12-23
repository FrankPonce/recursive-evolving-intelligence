# SEEDED-1: the step's pieces as level-0 seeds of BIDIR's forward enumerator (plan, before running)

**Status:** plan, mechanism, runner and tests, 2026-12-23, written before any run on the material. This is the one
iteration after VISIBLE-1 (NOT JUSTIFIED, inner 22 of 47 right at V60, 24 needed).

**Shaped by spent steps:** this change was chosen by looking at VISIBLE-1's misses on these same 59 steps. A pass can
therefore only buy a frozen kill test on fresh concepts. **If it misses the bar, this line stops here, with no third
variant.**

**Why:** VISIBLE-1 left 16 steps unbuilt that a bare enumerator found in under 5 s. They are 3-operator programs, most
with a procedure piece beside another use of the input. Only BIDIR's forward enumerator builds such a program, and its
forward phase gets 4 % of the solve (`FORWARD × BIDIR = 0.2 × 0.2`, rei/defaults.py:78). With the full vocabulary the
program sits at level 3.

## The mechanism (rei/seeds.py, OFF by default)

**Interface:**
- `seeds.seeded([(operator, argument program), ...])` sets the seeds for a block. It is general: any caller can seed
  pairs, for example TEXTBOOK-1's picked functions later. Native's branch is not touched.
- Inside the block, `Rei._bidir` puts each seed `[operator, argument]` into its forward enumerator's **level 0**, next to
  the input. It does so through the enumerator's own candidate path (`Enumerator._try` at level 0).

**What each seed gets:**
- **Charged** like any candidate under work budgets: generated, executed, and metered executions and visits. A test
  checks this.
- **Type-checked:** a seed that does not fit the world's input kind is dropped.
- **Deduplicated by behavior** against everything already seen (the input, earlier seeds). Later candidates with the
  same behavior, constants included, are dropped as usual.

**Python and native:**
- With seeds set, `Rei._bidir` uses exnihilo's Python `Enumerator` (`solver._bidir_enumerator`), because the native
  enumerator has no seeding API.
- The Python enumerator is the native one's exact reference: same candidates, order and charges under work budgets.
  So results under work budgets do not change; only wall time does.
- A native seeding API would be a separate task for the native session.

**Off:** with no seeds, the enumerator choice and `_bidir` are unchanged, so rows are identical. A test checks that
the native enumerator is still chosen when off. With seeding off, the check's F cells must reproduce VISIBLE-1's V cells
exactly.

**Which pieces are seeded in this check:**
- Only the step's procedure children offered through `taught.visible`, as in VISIBLE-1's V cells, and only those whose
  declared input type is the step's input type. Each becomes the seed `(name, ['input'])`.
- Procedures with an element input (loop-body pieces), or with several packed inputs, cannot be applied to the step's
  input. They are **not seeded** and stay visible as operators, as in VISIBLE-1 (counted as `not_seeded`).
- The step's list → list children are library entries, visible as operators but not seeded. A program combining one
  library piece and one seeded procedure therefore sits at level 2, not 1.
- The time shares stay as they are: the 4 % is not retuned.

## Design

**Steps and material:** the same 59 steps, selected from `results/diag1/steps.jsonl`. The same replay of run 1
(`diag.replay`), and the children installed as in DIAGNOSIS-1's W cells. Each cell runs in a fresh process.

| cell | the step's procedure children | seeds | work |
|---|---|---|---|
| F10, F60 | visible (`taught.visible`) | off | 10 s, 60 s, which must equal VISIBLE-1's V10 and V60 |
| S10, S60 | visible | on | 10 s, 60 s |

**Per step:** found, kept, right, gate rejection, calls an offered piece, seeds offered / seeded / not seeded / kept,
and whether both switches were restored. Ids and flags only.

## Rule (fixed now; VISIBLE-1's bar, unchanged)

**INVALID** if any of these holds:
- a cell error;
- a switch is not restored;
- the selection is not 47 + 12;
- **any F cell differs from VISIBLE-1's V cell** for the same step (found, kept or right, at 10 s and at 60 s).

**PASS** (which buys only a frozen kill test on fresh concepts) if S60 builds both:
- **at least 24 of 47 inner steps**, right on the hidden cases;
- **and at least 5 of 12 roots**, right on the hidden cases;
- **and** at most 10 % of S60's kept pieces are wrong.

**Otherwise: MISS, and the line stops here.**

**Reported:**
- every cell, inner and roots apart;
- **steps won and lost against F60**, step by step (ids);
- S60 right by offering reason;
- the steps with at least one seed, and the pieces not seeded.

**What a PASS would not show:** that seeding is harmless on the 724, or that it helps on fresh concepts. Both need their
own frozen runs before any default.

## Budget and run

- **Smoke:** `SMOKE=1` on the builder's toys, budgets 1 s and 5 s. It fails (exit 3) unless a seed was kept and the
  two-call toy root is built with seeding on.
  - Locally (3 toy cells, Python backend) seeds were kept where the types fit. The body piece was not seeded, as
    designed.
- **Full run:** a replay (about 900 reference s) plus 59 × 4 cells, about half of VISIBLE-1's cells. Expect 10 to 15
  minutes on 4 CPUs.
- **More workers:** `WORKERS=N` may exceed the physical cores without changing results. Work budgets charge work, not
  wall time, and each cell is its own process. Only wall time changes.
- **Command:** `MATERIAL=<the custodian directory> bash experiments/SMALLER-LESSONS/verda_seed1.sh`

## Disclosures

Development evidence on spent, same-vendor material (mbx). The pieces come from the teacher's program. Both switches,
`rei.seeds` and `rei.taught.visible`, are off by default and change nothing unless entered.

## Amendment before the run (2026-12-23): the rule is now paired

This follows the owner decision recorded in VISIBLE-1.md ("if it was a NET positive then yeah by all means"). It is
written before SEEDED-1 has run on the material. SEEDED-1 is **no longer a gate for the line**. It only decides
whether seeding joins the fresh-concept test (LESSONS-2) as a third arm.

**Measure:** S60 (seeded) against F60 (unseeded), paired by step over the 59 steps:

  net = (steps right in S60 and not in F60) − (steps right in F60 and not in S60) − 2 × (S60's wrong kept pieces − F60's)

- **Net > 0:** seeding joins LESSONS-2 as the VISIBLE+SEEDED arm.
- **Net ≤ 0:** seeding is dropped.

The INVALID conditions are unchanged: cell errors, a switch not restored, the selection not 47 + 12, or any F cell
differing from VISIBLE-1's V cell. The fixed counts (24 of 47, 5 of 12) are no longer used. They stay in the summary
as information only.

## Result (run with LESSONS-2 at 20f71c2, appended after the run)

**Run:** `20f71c2` (the seeding code of 4f42f8a, unchanged), launched by the main session. Verda, AMD EPYC 9655,
4 vCPUs, 11 minutes. Smoke first, no errors.

**Aggregates:** `results/seeded1/`.

**Verdict under the amended (paired) rule: NET POSITIVE, so seeding joins LESSONS-2.**
- S60 against F60 won 3 steps (K12:7, K15:12, K12:14) and lost 2 (K06:5, K19:6). Extra wrong pieces: 0. Net = +1.
- Integrity: 0 cell errors, both switches restored everywhere, and 0 F cells differing from VISIBLE-1's V cells (59 of
  59 reproduced).

| right on hidden cases | F10 | F60 | S10 | S60 |
|---|---|---|---|---|
| inner (47) | 12 | 22 | 13 | 22 |
| roots (12) | 8 | 10 | 8 | 11 |

- Kept-wrong: 1 inner piece at F60, S10 and S60.
- Seeds were placed in 42 inner and 6 root steps. 3 inner and 5 root pieces were not seeded (element or packed
  inputs).

**Reading:** a small net gain (+1) with wins and losses on both sides. On these steps, seeding moves little beyond
visibility. The old fixed bar (24 of 47) is still missed at S60 (22). That is reported as information only, since the
amended rule no longer uses it.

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
