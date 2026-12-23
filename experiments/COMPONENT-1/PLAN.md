# COMPONENT-1: piece-first search for lesson steps (plan, frozen before the run)

**Status:** frozen by the commit that adds this file with `comp1_static.py`, `comp1.py`, `verda_comp1.sh` and the tests
`tests/test_piece_first.py` and `tests/test_component1.py`, 2026-12-23. Builder: neuro-a. Launch: the main session, once,
as one Verda job with two stages.

**Evidence status:** development evidence on LESSONS-3's spent 80 concepts, shaped by LESSONS-3's diagnoses. A gain can
only justify a test on fresh concepts. Why the mechanism and how the numbers were counted: `../LESSONS-3/COMPONENT.md`.

## The mechanism (`rei/lessons.py`, off unless a runner asks)

**`piece_first`:**
- A typed bottom-up search over programs that call **every** one of the step's own kept pieces.
- Leaves: the input. Nodes: the live first-order operators plus the pieces. A piece may also be the whole body of a
  higher-order operator (`[op, [piece, input], args]`). No other bodies are built.
- Terms are kept apart by their values on the visible cases and the set of pieces they use.
- It returns the first program that uses every piece and gives every visible output: smallest first, then operator name.
  **No new choice rule.**
- Each candidate is charged like an enumerator candidate: generated, executed, one visit per case.

**Teacher help, counted as such:** the pieces are the ones REI kept in the chain, not witness subtrees. That every one of
them must be used comes from the lesson's structure: the teacher cut the witness so that these are the step's children.
It is part of the help the teacher gives.

**Budget, fixed now:**
- The piece-first stage is charged inside the step's 10 s.
- It enumerates sizes up to 3 in full, whatever the cap (`PIECES_ALWAYS = 3`). Size 4 runs only while the stage's work is
  under `PIECES_CAP = 5.0` s (`PIECES_MAX = 4`).
- The solver gets the rest of the 10 s. The relearn and the gate are unchanged.

**`learn_staged`:**
- Without a stage, this is `killtest.learn` step for step (tested), and every arm uses it.
- It records **`via`**, the stage that produced each step's final program, for every step built.
- The level-3 stage (arm c) is an open search over the full table to level 3, with a cap of `LEVEL3_CAP = 2.0` s
  (measured: 1.71 s for a list input, 0.42 s for a number input). It runs only on steps without pieces.

## Stage 1: static (kill condition 1); the job stops if it kills

The 17 steps of `COMPONENT.md` are those among the 33 with kept pieces, no constant of 10 or more, and at most 4
operators, with pieces and constants as one node. They are selected from the committed diagnosis 6 rows.

**Per step:**
- The subtree is assembled from SEEDED+H's kept children (diagnosis 6), with the witness's own subtrees standing in as
  pieces.
- **INSIDE** if every node outside the pieces is a first-order operator of the live table, or a higher-order operator
  whose body is exactly a piece; every constant is a digit 0 to 9; and the assembled size is at most the size
  `piece_first` reaches within its cap on the step's visible cases.
- Also reported: whether it found a program, and whether that program is exact on the step's hidden cases.

**KILLED** if fewer than **12** of the 17 are inside. Then stage 2 does not run.

The positional loops matter here: 7 of the 17 hold a positional higher-order node whose body is exactly a kept piece
(diagnosis 6). They count as inside only because pieces may be whole bodies. That rule is fixed here, before stage 1
has run.

## Stage 2: the whole chain on the spent 80, three arms

Same tree and settings, `rei.lessons.keep_step` and `learn_staged` in every arm. Each concept and arm runs in its own
process.

| arm | what it is |
|---|---|
| a. SEEDED+H | the baseline (must reproduce LESSONS-3's 33) |
| b. SEEDED+H+PIECES | on steps with own kept pieces, `piece_first` first, then the solver on the rest of the 10 s |
| c. SEEDED+H+PIECES+LEVEL3 | b, plus the open level-3 search first on steps without pieces |

**Kill condition 2, on b.** Any one of these kills it:
- fewer than 6 of the 17 target steps kept and exact in b;
- wrong first fits: more than half of the steps where `piece_first` found a program then rejected by the gate;
- net per concept of b against a ≤ 0, with net = wins − losses − 2 × extra concepts kept wrong.

**c against b:** judged by the same net rule. Not tuned: 4 of the 8 steps without pieces hold a large constant.

**Reported per arm:**
- acquired, concepts kept wrong, kept-wrong pieces, gate rejections;
- the stage's attempts, finds, and finds rejected by the gate;
- the `via` counts of kept steps;
- the one-sided sign test.

**My estimate, written before the run:**
- `COMPONENT.md` said +3 to +6 concepts, counting from the witness's own pieces.
- REI's kept pieces are its own programs, which may differ in form from the witness's subtrees. That cost diagnosis 5's
  optimism (6 steps became 3 concept wins).
- **Revised: +2 to +4 concepts for b against a, most likely +3.** I expect c to add 0 or 1 over b.

## Left out on purpose

The 11 steps with a constant of 10 or more are a separate problem.

## Run

- **Command:** `MATERIAL=<the 80's staged directory> bash experiments/COMPONENT-1/verda_comp1.sh`
- **Smoke:** `SMOKE=1` runs stage 1 on one toy step (`--toy`, added after co1) and stage 2 on the builder's toys at 2 s steps (the toys have no diagnosis rows). It fails
  unless arm b ran the piece-first stage and arm c ran the level-3 stage.
- **Guards, as diagnosis 5's:**
  - errors counted;
  - one real stage-1 target first;
  - NO MEASUREMENT exits non-zero;
  - stage 1's KILLED exits before stage 2.
- **Estimate:** stage 1 is 17 steps at up to 5 s of search each, about 3 minutes. Stage 2 is 80 × 3 arms of the chain,
  about 20 to 30 minutes on 8 vCPUs, since the Python piece-first search is slower in wall time than in work.

## First launch (co1 at ec0bd37): a harness fault, no result

Added after co1, before the refreeze. The rule, the caps, the budgets and the arms are unchanged.

- **What ran:** the smoke passed (stage 2 on the toys, both stages attempted). The real job then ran the one-target check
  of stage 1.
- **The one row seen:** the first target was inside the space, found and exact: size 4, 4.7 s of work, 55,873
  candidates. Nothing else was measured; stage 1's 17 steps and stage 2 did not run, so kill condition 1 was not judged.
- **The fault:** `comp1_static.py` (line 140 at ec0bd37) stopped writing the summary: `json.dumps` refused a tuple key.
  `summarize()` counted `by_group` with `(group, inside)` tuples as keys.
- **Fixes:**
  - `by_group` keys are now strings, `group:inside` or `group:outside`.
  - The writing of both stages moved into `write_outputs()`, called by `cmd_run` as before.
  - Tests (`tests/test_component1.py`, class `Writing`):
    - `write_outputs()` and `summarize()` on made-up rows for stage 1 (three rows, plus an error row) and stage 2
      (two concepts by three arms, with targets);
    - `comp1_static.py run --toy` from the command line.
  - The smoke now runs stage 1 too, with `--toy`. That is toy T4's loop step with its body kept, through the same
    writing and exit codes as the real run, and its `targets.json` goes to the smoke's stage 2. The SMOKE branch had
    skipped stage 1, which is why the fault reached the real run.
- **Not reused:** co1's row is recorded here only. The refrozen run measures all 17 steps again from the start.
