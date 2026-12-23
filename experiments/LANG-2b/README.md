# LANG-2b I1: reference implementation and development smoke (2026-12-20)

**Preregistration:** `docs/research/lang-2b-prereg.md`, frozen at 08db703, before this code existed.
**Implementation:** `rei/induce.py`, behind the switch `rei.deduce.INDUCE` (default `None`).
**Tests:** `tests/test_induce.py`; the full suite gives 124 OK.

## What I1 does

- **Where it runs.** Inside `deduce`, at each structural chain state of depth ≤ 1, after deduce's own cores. A call
  uses at most 30 % (depth 0) or 15 % (depth 1) of deduce's remaining time.
- **Hypotheses** come from observable shape only:
  - same length → `h_map(body(x))`, `e_mapw(body(left, x, right))`;
  - length − 1 → `d_init(e_mapw(body(x, right)))` and `d_tail(e_mapw(body(left, x)))`, both alignments kept;
  - length − 2 → `d_tail(d_init(e_mapw(body(left, x, right))))`.
  - The order is a pluggable function, `induce.ORDER`, so it can later be learned as strategic knowledge (Astra's note
    on MBX).
- **Local constraints** come from the visible cases only. A hypothesis is used only when supervision is reliable: at
  least 4 rows, and no row mapping to two targets.
- **Body synthesis.** `induce.synthesize(rows, targets, grammar, budget)` is the shared "body from local constraints"
  interface; COMPOSE-1 may call it.
  - It enumerates bottom-up over the body's variables, using REI's own number operators (add, subtract, `d_mul`,
    `d_mod`, `d_fdiv`, `abs`) and constants (0-10 plus data-derived constants, built as REI's digit constants).
  - Window bodies may also use list operators over their row (`sum`, `d_max`, `d_min`), since a window body's input is
    the list `[left, x, right]`.
  - Equivalence is observational, on at most 16 distinct rows; a match is verified on all rows. Smallest body first;
    deterministic.
  - `Grammar.extra_ops` is where I4 will add acquired number → number abstractions.
- **Output.** The result is an ordinary REI program: deduce verifies it on every visible case, and ordinary
  acquisition stores it. CAPABILITY-0 verified that programs built from these operators survive store, recall,
  activation, consolidation and checkpoint restore.
- **No new primitive, no family template, nothing reference-derived.**
- **Charging (work mode).** Synthesis is charged as an enumerator: `generated` and `executed` per candidate, and
  `visits_logical` of candidate nodes × rows used (the M1 rule). Deadlines come from deduce's virtual clock. A
  synthesis that exhausts the grammar on identical constraints is never retried within one inducer.

## Checks

- **Switch-off identity.** A development FIXED cascade smoke at the pre-hook commit (temporary worktree) and at this
  tree with the switch off: 33 rows, identical in every deterministic field.
- **Determinism.** Two work-mode runs give identical programs and identical logical and recorded counters. Synthesis
  is charged (`test_charged_and_deterministic`).
- **Correctness.** Induced programs generalize to hidden cases on the synthetic test concepts.

## Development smoke (`smoke_i1.py`; `results/smoke_i1_dev.json`)

**Setup:**
- REI's full ordinary solve, native2, deterministic work budget, private branches from a captured development state;
- 12 synthetic single-concept tasks written for the smoke, not reference material;
- B0 vs I1 at 1× and 4× the ordinary allowance.

| arm | 1× hidden-valid | 4× hidden-valid | contaminated |
|---|---|---|---|
| B0 (incumbent) | 3 / 12 | 4 / 12 | 0 |
| **I1** | **8 / 12** | 9 / 12 | 0 |

- I1 at 1× beats B0 at 4× here, with no concept lost at 1×. Solved by I1 and not by B0:
  - window: neighbour sum, middle sum of three;
  - adjacent pairs: sum, product mod 10;
  - map `x² − x`.
- I1 also solves `x − left` faster: 0.1 vs 2.8 reference seconds.
- **Not reached:**
  - max of the neighbours, which needs a conditional body;
  - the 7-node map `(3x + 1) mod 7`, beyond budget;
  - `2x − right` at 4×. It was found before the row aggregates were added: a larger variable set enlarges the
    search, a trade-off the preregistered loss measures will track.

**Development change, recorded.** The row aggregates were added after the first smoke run, on synthetic tasks only.
No target or reference concept informed any design choice.

## A budget finding

Under the calibrated rates, one evaluated candidate costs about 0.3 ms of virtual time. Deduce's share is about 2 s
of a 10 s solve, so plain bottom-up enumeration reaches bodies of about 5 nodes, and 7-node bodies need several times
the share.
- That is a property of enumeration under honest charging, not a defect.
- Constraint-based parameter induction (CONST-1 mechanism C, owned by the const-compose session) is the natural
  accelerator. It can plug into `synthesize` as a strategy without changing I1's interface.

## Next

- **Stage A** (preregistered): CPS-FULL concept tasks, arms B0 / B1 / I1 at 1× and 4×, on F and development
  (`verda_lang2b_stageA.sh`; gate computed by `stage_a_gate.py`).
- **It needs the custodian's target set T:** CLASSIFY-V-verified, previously unreached concepts. T_F has at least 9;
  T_DEV needs a development CLASSIFY + CLASSIFY-V run first. With |T| < 10 the verdict is inconclusive.

## Under accounting v7 (main merged, 2026-12-20)

- **Exact stop.** Synthesis charges outside `Enumerator.run`, where v7 checks the allowance at every charge, so it stops
  at the exact charge that crosses the allowance. Called from inside an enumeration (`defer > 0`), it stops at its
  candidate boundary, as v7's `Enumerator._try` does. Tests: `TestV7Stop` (exact charge stop; candidate stop with
  `defer`).
- **Switch-off identity against main under v7.** The same FIXED development smoke with main's REI code and with this
  branch's code (switch off): 33 rows, identical in every deterministic field.
- **Suite:** 130 tests OK, including `test_v7`, `test_work`, `test_induce`.
- **Stage B smoke under v7** (native2, rotation S0-S3:YZWX, arms FIXED / I1 / B1 / B2X2): ok. The configuration
  records accounting `v7` and backend native2.
- **Backend:** native2, as the prereg fixes ("All arms run the same REI (LOCAL+MEM+ACT, native2 backend, ...)", §2).
  The Stage B script passes `--backend native2` explicitly.
