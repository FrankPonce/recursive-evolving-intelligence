# HIDE-1: result

**Jobs:**
- **hd1** (4ba1c38) stopped at the smoke's unit test: numpy is missing on the base image, and `verda_hide1.sh` does not
  install it. No arm ran and no result exists. The builder's fault; future scripts install numpy as
  `verda_lib_restore.sh` does.
- **hd2**, the same commit with the main session's wrapper installing python3-numpy first (frozen files unchanged), is
  the reporting run: Verda, AMD EPYC 9655, 16 workers, exit 0, 48 minutes, 0 errors.

**Aggregates:** `results/run1/`. `rows.jsonl` (generated tasks' labels and numeric features, 4.5 MB) stays outside git,
with its SHA-256 in `rows_sha256.txt`.

**Evidence status: development, self-made material.** Generated g(f(x)) integer-list tasks; TEXTBOOK-1's first 50
functions as pieces. No learned model goes into REI from this run.

## Verdict under the frozen rule: HER SEARCH ADDS, HER INVENTORY ADDS, UNDERSTANDING

**Material:**
- 3,000 candidate tasks. Dropped: 171 because V was not right; 793 because F was right anyway; 841 because G was right
  anyway.
- Kept: 751 tasks from the training groups and 444 from the unseen groups.
- Items: 1,186 train, 316 seen-test, 888 unseen, plus 600 T items.

**Kind accuracy on the 738 discriminating unseen items** (kind(f) ≠ kind(g)):

| model | unseen | seen-test (252) |
|---|---|---|
| M0 commonest | 25.3 % | 30.6 % |
| M1 today's picker | 39.2 % | 47.6 % |
| M2 task only | 44.4 % | 44.0 % |
| M3 task + inventory | 50.8 % | 54.0 % |
| **M4 task + inventory + her failed search** | **60.3 %** | **62.3 %** |
| M5 task + search | 58.0 % | 60.7 % |

**The frozen tests**, exact McNemar on items, one-sided:
- M4 against M3: 127 to 57, p < 0.000001: **HER SEARCH ADDS.**
- M3 against M2: 81 to 34, p 0.000007: **HER INVENTORY ADDS.**
- **UNDERSTANDING:** A_un 0.603 ≥ A0 + 0.15 = 0.403, and ≥ A_seen − 0.10 = 0.523.

**What "UNDERSTANDING" means here, and only here.** It is the plan's label for one thing: naming the kind of a missing
piece from **functions never seen in training**, about as well as for trained ones. The kinds are the same five known
ones (aggregate, reorder, select, elementwise, reshape), and the tasks have the fixed g(f(x)) shape. **It does not
transfer to real failures so far** (next section). It is not a claim about understanding in any wider sense.

**Transfer check: FAILS.** AUROC 0.531 against 0.65 needed, on 395 of ORACLE-2's 409 dev592 failures still failing
(294 opened by their own concepts). By the plan it cannot rescue or sink the main result; it limits what the result
says.

## Checks added after the run (main session's request; `checks.py`, `position_check.py`, `describe_chance.py`)

These read the saved rows. Tasks are regenerated from their seeds to recover each item's hidden function; no solve is
run. The frozen `hide1.py` is unchanged.

**1. Dependence.**
- **Task pair as the unit:** of 369 pairs, M4 scores better on 102 and M3 on 36; 231 tie. Sign test p < 0.000001. The
  reading holds.
- **Hidden function as the cluster:** the 738 items hide only **19 distinct functions**, from 2 to 112 items each (the
  largest is 15 % of the items). 11 functions favor M4, 5 favor M3, 3 tie: sign test **p 0.105**.
- **So the function-level reading does not reach p < 0.05.** The effect is spread over many functions but not shown
  across functions as units.
- Without the 3 largest functions (464 items), M4 still leads, 54.3 % against 43.1 % (96 to 44 discordant).

**2. The ceiling.**
- On a pair with two different labels, a task-only model answers the same twice, so it gets at most one right.
  Confirmed: **M2 gets both right on 0 of 369 pairs.**
- **M4 gets both right on 128 pairs, M3 on 56.** Exactly one right: M2 328, M3 263, M4 189. Neither right: M2 41, M3 50,
  M4 52.

**3. Leak hunt** (M4 refit without each group of search features; the discriminating unseen items):

| group dropped | M4 without it | against M3 | M3 plus only this group |
|---|---|---|---|
| pool size | 60.3 % | 127 to 57 | 50.8 % (constant: every pool reached its cap) |
| **near misses** (best exact share, best likeness) | **51.1 %** | **69 to 67, p 0.47** | **56.8 %** |
| specgap counts | 55.2 % | 90 to 58, p 0.005 | 51.8 % |
| kinds used by the nearest misses | 59.5 % | 123 to 59 | 50.5 % |
| generic specs | 60.6 % | 124 to 52 | 49.9 % |
| solve outcome (visible fit, stage) | 60.3 % | 128 to 58 | 49.6 % |

- **The gain is carried almost entirely by the two near-miss features:** how close her best reachable value comes to
  the output, exactly and by likeness. Without them M4 is no better than M3.
- **Is that a construction leak?** One candidate is the missing piece's position, inner f against outer g. In this
  generator the inner piece is never an aggregate, so knowing the position narrows the kind. The true position given
  as an oracle feature lifts M3 only from 50.8 % to 51.8 %. Near misses predict the position at 61.0 %. So the
  near-miss gain is not merely position.
- **The other suspects show nothing:**
  - dropping "kinds used by the nearest misses" (where the hidden piece is absent by construction) costs 0.8 points;
  - the replacement distractor is the same in both conditions;
  - no feature depends on pool order (the pool size is constant).
- **Reading:** what tells the kind is how near her own failed search came to the target, and in what way. That is
  being told by her own search what she could not reach, which the plan counts as fair. It is one simple signal,
  though, not a rich self-model.

**4. Describing, with a chance baseline.**
- The run: on unseen items the hidden piece satisfies a counted specgap spec in 64 of 888 (7.2 %) and a generic spec in
  240 of 888 (27.0 %). By position: inner 43 of 444, outer 234 of 444 (either kind of spec).
- ASK-SPEC's 25 of 300 (8.3 %) is on different material (real failures, concepts).
- **Chance**, the same specs tested against other tasks' hidden pieces, on a sample of 40 unseen tasks (80 items):
  - the item's own hidden piece satisfies a specgap spec in 6 of 80 (7.5 %) and a generic spec in 25 of 80 (31.3 %);
  - another task's hidden piece satisfies them in 34 of 6,240 pairs (0.55 %) and 164 of 6,240 (2.6 %).
  - **Describing runs at about 12 to 14 times chance.** The specs are about the task's own missing piece, not a
    vague description that many pieces fit.
- Outer pieces are described far more often than inner ones because her pool holds f(x) when only g is missing. A spec
  for an inner piece would need the output inverted through g, which no part of REI does for opaque functions.

## Why the transfer may fail, and the one test that would show a use (on paper, no build)

**Why it may fail:**
- **A different question.** The transfer asks "is a piece missing, or not?" (ORACLE-2: opened by its own concepts or
  not). HIDE-1's main question never trained that. Its only piece-or-not contrast is the T condition, a shorter
  allowance, whose trace differs in a way real failures at 10 s do not share. Real "not opened" failures are not short
  searches.
- **Different depth.** Every HIDE-1 task is g(f(x)) with one piece missing and five known kinds. ORACLE-2's failures
  often lack several concepts (ASK-SPEC's own matches fell from 13 of 58 with one missing concept to 0 of 7 with
  more). They also sit at levels 2 and 3, where "how near did the search come" means something else.
- **Different pieces.** The missing concepts are not textbook functions, and their kinds need not be among the five.
- **The near-miss signal itself.** On real failures FAILURE-PROFILER found partial matches rare (0 visible cases at the
  median). So the feature that carries HIDE-1 has little range there.

**The one test that would show a use:** her predicted kind steering which textbook functions are offered, against
today's picker.
- On the failures that PICK6 leaves unanswered, offer the six functions that today's picker ranks highest *within the
  predicted kind* (or the two most likely kinds), against today's top six.
- Same budget, the net-gain rule with a sign test, and a no-harm check on tasks PICK6 already answers.
- Material where the kinds are known to matter and that the picker did not choose: generated deeper tasks first, then
  unused families.
- This is the use the result could have. Naming a kind is worth something only if it changes what she tries next, and
  CARRY-0 showed that choosing among offered functions is where search stops.
- Nothing is built until that test is frozen.
