# HIDE-1: can REI tell, from her own failed search, what kind of piece she is missing? (plan, frozen before the run)

**Status:** frozen by the commit that adds this file with `hide1.py`, `verda_hide1.sh` and `tests/test_hide1.py`,
2026-12-23. Builder: neuro-a. The main session launches it once, after `SMOKE=1`.

**Evidence status:** development, self-made material. Training and the main result use generated tasks only. dev592
enters only in the transfer check, which cannot rescue a failed main result. **No learned model goes into REI from this
run**; it answers the question first.

**What was run before:** nothing trained a cause-of-failure model on self-made failures
(`docs/research/choose-and-diagnose.md` section 6, on `claude/choose-diagnose`).

## Material: self-made practice

- **Pieces:** TEXTBOOK-1's first 50 functions (`experiments/TEXTBOOK-1/offer.py` and `textbook.py`, taken over
  unedited from c4f5f29). A piece is one function with its k built in, installed as an operator the way TEXTBOOK-1
  installs a chosen function, plus a library entry for list → list pieces.
- **Groups:** the 50 functions, split into 5 groups of 10 by a fixed seed (`groups()`).
  - Training and seen-test use groups 0 to 2.
  - **Unseen-test uses groups 3 and 4**, functions never hidden, held or labeled in training.
- **Tasks:** g(f(x)) on integer lists, f a list → list piece and g any piece. Each task has 8 visible and 8 hidden
  cases, generated from the seed (`make_task`). Both f and g must change the output.
- **Inventory:** 6 held pieces: f, g and 4 distractors from the same groups.
- **Kind of a piece, the label:** aggregate, reorder, select, elementwise or reshape, read mechanically from its
  behavior on 12 fixed probe lists (`kind_of`). No human label is involved.

## The same task under two causes (the main result)

| condition | held | budget | kept if |
|---|---|---|---|
| V | f, g, 4 distractors | 10 reference s | right on the hidden cases (else the task is dropped) |
| **F** | g, 4 distractors, a 5th distractor in f's place | 10 s | not right; label kind(f), position inner |
| **G** | f, 4 distractors, the same 5th distractor in g's place | 10 s | not right; label kind(g), position outer |

- **Same task, same visible cases, same budget, same inventory size.** In F and G the only difference is which needed
  piece is hidden.
- A task-only model sees identical input for F and G, so it cannot tell them apart by construction.
- **Main result:** the paired tasks where kind(f) ≠ kind(g) (the "discriminating" items), on the unseen groups.

## Features: numbers only

Nothing that reveals the allowance or the amount of work is a feature: no work, units, candidates, levels or time.
- **task:** macfac's relational features of the visible pairs.
- **inventory:** how many held pieces of each kind. Kinds, not identities, so the features exist for unseen pieces.
- **search:** her failed search, observed afterwards and uncharged, with the held pieces installed:
  - her level-2 pool (`rei/specgap.py`, observation only, as in ASK-SPEC);
  - the best near miss (cases matched exactly, mean likeness);
  - specgap's derived-spec counts, and generic specs (pool values v with v_i → y_i a function) with the shape of the
    best one;
  - the kinds of held pieces used by the five nearest misses;
  - whether the failed solve found a visible fit, and from which stage.

## Models and baselines

All are fit on the training items only. The fitted models are multinomial logistic regressions in numpy.

| name | sees |
|---|---|
| M0 | nothing: the commonest kind in training |
| M1 | today's picker (TEXTBOOK-1's `pick`, unedited) over the 30 training-group functions: the kind of its top function |
| M2 | the task only |
| M3 | the task and her inventory (which kinds she holds), not her search |
| M4 | the task, her inventory and her failed search |
| M5 | the task and her search (descriptive, and the transfer check) |

**Readings, with different names:**
- **"Her inventory adds":** M3 above M2. Knowing what she holds tells what is missing.
- **"Her own search adds":** M4 above M3. Watching her own failed search tells more than the task and her inventory.
  **This is the metacognition claim.**

## Rule, fixed now

All tests are on the discriminating unseen items. A paired test is the one-sided exact McNemar test on the items,
with p < 0.05.

1. **NO VERDICT** if fewer than 200 discriminating unseen items exist.
2. **Main:** **HER SEARCH ADDS** if M4 beats M3. Otherwise **KILLED: HER SEARCH ADDS NOTHING MEASURABLE.**
3. **Inventory**, reported beside it: M3 against M2.
4. **Understanding or recognition**, from M4's kind accuracy:
   - A_un on the discriminating unseen items, A_seen on the discriminating seen-test items (training groups, held-out
     tasks), A0 = M0 on the unseen items.
   - **UNDERSTANDING** if A_un ≥ A0 + 0.15 and A_un ≥ A_seen − 0.10. It names kinds of pieces it never saw nearly as
     well as kinds of pieces it trained on.
   - **RECOGNITION** if A_seen ≥ A0 + 0.15 and A_un < A0 + 0.05. It works only on pieces it trained on: a picker, not
     understanding.
   - Otherwise **NEITHER CLEARLY**.
5. **Describing the missing piece is scored apart from naming its kind:**
   - the share of F and G items where the hidden piece satisfies one of the derived specs (specgap's, as ASK-SPEC
     counted, and the generic ones), by position (inner, outer);
   - **the number to compare with is ASK-SPEC's 25 of 300 (8.3 %)**, on different material (real dev592 failures,
     concepts not pieces);
   - reported, without a threshold.
6. **Reported apart, not part of the verdict:**
   - **T, "time":** the same tasks, all held, at 0.5 s. The allowance gives the label away even though it is no
     feature: a shorter search leaves a different trace.
   - The piece-against-time accuracy is shown for information only.
   - No "too few cases" condition is run: padded degenerate cases would give it away in the task itself.
7. **Transfer check** (when-to-ask design 4's gate, unchanged; it cannot rescue a failed main result):
   - a binary piece-against-time model on task and search features, fit on generated items;
   - scored on ORACLE-2's 409 dev592 failures (opened by their own concepts, or not), after a default solve at 10 s
     with nothing extra held;
   - AUROC of at least 0.65 is reported as passing.

## Sizes, cost, power

- **Candidates:** 2,000 from the training groups (seed % 5 == 4 goes to seen-test) and 1,000 from the unseen groups.
  Tasks are dropped when V is not right, or F or G is right; yields are reported.
- **Cost:** per kept task about 21 reference s of solves (V short, F and G 10 s each, T 0.5 s) plus three uncharged
  pool observations. Expected 2 to 3 hours on one 8-vCPU machine [guess, checked in the smoke]. The transfer adds 409
  solves at 10 s, about 10 minutes.
- **Power** [guess]: with 500 or more discriminating unseen items and 20 % discordant between M4 and M3, a 5-point
  difference gives p well below 0.05. Below 200 items the rule says NO VERDICT.

## Run

`SMOKE=1 bash experiments/HIDE-1/verda_hide1.sh` (a few tasks at 1 s), then without SMOKE.
- **Staging** for the transfer, as TEXTBOOK-3 and CARRY-0 stage it: `data/dev` S0A..S3B-io.json,
  `data/ext3/dev_native_all.jsonl`, and ORACLE-2's id file (ids only) at `data/oracle2_ids.json`.
- **Collected:** `results/hide1/` with build.json, summary.json, transfer.json, rows.jsonl (generated tasks' labels,
  numeric features and flags; no programs), env.txt, unit.log, run.log.
