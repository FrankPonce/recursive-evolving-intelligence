# CS-1: the first algorithm lesson (rolling sums): local development result (laptop, 2026-12-21)

**Status.** Laptop run: Python reference, one worker, work budget 10 reference s, single-shot default
(`Rei(mode='single-shot')`, main `8cd2949`). The Verda run (`verda_cs1.sh`) is the record once the main session
launches it. Frozen rule: `PREREG.md` (commit `76e3f79`). The evaluation tasks were frozen in `62280ec`, before any
lesson code. Files: `results/local/`.

## What the developer supplied and what REI constructed

**Supplied** (`lesson_rolling.json`, `fixed_procedure.json`, `rei/scanz.py`):
- types: `Pack[Seq[Int],Int] -> Seq[Int]`;
- 6 worked cases (including k = 1, k = len(xs) and negative elements);
- the reference Python;
- one worked trace (case 3: initial state −8, three update rows);
- the update law `next = current − outgoing + incoming`;
- the loop form `e_zscan` and its slot map (current → `d_head`, incoming → `d_nth(·, 1)`, outgoing → `d_last`);
- separately, for the FIXED arm only, a hand-written complete procedure.

**The language extension.** The update law needs a running state that reads two elements per step from a computed
seed, and REI's language cannot express that loop:
- `e_scan2` starts from [0, 0] and reads one element per step;
- a body cannot open a zipped pair, because `d_head` / `d_last` are declared to return numbers.

`e_zscan(f, init, pairs)`, with the body input `[state, a_i, b_i]`, is one general operator. The streams arrive zipped
because the pinned kernel caps a node at 3 arguments (`cosmos.size`: program arity). Every arm has the extension, plus
the generic selectors `d_a0l` / `d_a1n`. No `engine/` file changed.

**Constructed by REI** (`rei/lesson.py`; `results/local/lesson.json`):

| step | what REI did |
|---|---|
| check | the stated law holds on all 3 trace rows |
| rediscover | independently, LANG-2b's body synthesizer found `subtract(add(current, incoming), outgoing)` from the trace rows alone; it agrees with the stated law on every row |
| body | the loop body from the law: `add(subtract(d_head x, d_last x), d_nth(x, 1))` |
| search | REI's own enumeration on the worked cases found the initial state `sum(d_take(d_a0l x, d_a1n x))` (equal to every case's first output), the incoming stream `d_drop(d_a0l x, d_a1n x)` and the outgoing stream `d_a0l x` (matching the trace columns), at level 4 |
| assemble | `e_zscan(body, init, zip(incoming, outgoing))`, verified on all 6 worked cases |
| store | `rei.library` entry `d_l430314a4` (a named list → list operator over the packed `[xs, k]`) |

**Lesson cost** (one time, its own meter): 13.22 reference s of work (wall 5.4 s). It is not charged to any solve.

The taught procedure differs from the hand-written FIXED one in its body's association,
`(cur − out) + in` vs `cur + (in − out)`, but has the same behavior.

## Three arms, 15 frozen tasks (hidden correctness, kernel)

| arm | compositions (C, 10) | distractors (D, 5) | wrong fits | solves calling the procedure |
|---|---|---|---|---|
| BASE (current REI) | 1 (`C-k3` via deduce) | 1 (`D-prefix`) | 1 (`D-maxsub`) | 0 |
| FIXED (hand-installed) | 4 | 1 | 1 (`D-maxsub`) | 3 |
| TAUGHT (after the lesson) | **4** | 1 | 1 (`D-maxsub`) | 3 |

**TAUGHT solves that BASE misses**, each calling the acquired procedure:

| task | program | route | without the procedure |
|---|---|---|---|
| `C-maxsum` | `d_max(d_l430314a4(x))` | bidir | no solution |
| `C-minsum` | `d_min(d_l430314a4(x))` | bidir | no solution |
| `C-count0` | `length(h_filter(d_gt(x, 0), d_l430314a4(x)))` | decompose-v1 | no solution |

**Frozen decision: TEACHING GAIN ESTABLISHED** (rule 1). TAUGHT solves fresh compositions BASE misses, the programs
call the acquired procedure, and the ablation replay with the procedure removed fails on each of them.
- FIXED reaches the same 3 tasks with its hand-installed procedure.
- The lesson reproduced the hand-written capability.

**No new wrong fits on distractors.** The procedure was not used on any distractor. The single wrong fit
(`D-maxsub`, via conceptgraph) is the same in all arms.

**Unsolved compositions in every arm:** count over 10, argmax, vowels, digits, avg, sq.
- Reading from the programs these need: the count over 10 needs `length(h_filter(d_gt(x, 10), ·))`, and the threshold
  10 is outside the 3-operator element-body pool, so this is composition reach.
- vowels and digits need an element indicator map, then the procedure over a re-packed pair (deep composition).
- avg needs division by k inside a body (closure over k); sq needs the procedure applied to a mapped list (re-pack);
  argmax needs an index-of-maximum operator REI lacks.
- These are representation and composition limits, not retrieval.

## Execution work as length and k grow (node visits on the scaling cases; every case correct)

| program | n = 16, k = 3 | n = 32, k = 16 | n = 64, k = 32 | n = 128, k = 64 |
|---|---|---|---|---|
| `d_max(proc(x))` | 148 | 179 | 345 | 677 |
| `length(h_filter(d_gt(x, 0), proc(x)))` | 205 | 248 | 478 | 938 |

Visits grow linearly in n, about 5.3 per element, and do not depend on k. That is the update law's O(n), against a
direct window sum's O(n·k).

## Export

`C-count0`'s composed program is compiled to standalone Python with the acquired procedure as a library dependency
(`rei/to_python.py`, the seq-8192 limits, the seqtypes boundary wrapper; `results/local/export.py`, 11.6 KB, stdlib
only). In the EXT-3 sandbox (fresh process, isolated mode) it passes 25 of 25 hidden cases and 4 of 4 scaling cases.

**A bug found and fixed on the way.** The first export compiled with the legacy 256-node fuel and failed long inputs
with `expanded fuel`. The kernel runs seq-8192 (fuel 65,535). `export.py` now compiles with
`to_python.active_limits()` under REI's defaults.

## Before / after trace

`results/local/TRACE.md` covers `C-count0` from the Observatory at SUMMARY level:
- **BASE:** every strategy (COMPOSE, CONST, deduce, bidir, macfac, conceptgraph, decompose) finishes without a fit.
- **TAUGHT:** decompose-v1 finds `length(h_filter(d_gt(x, 0), d_l430314a4(x)))` at about 92 % of the allowance, MH2
  looks for alternatives, and the solution is verified.

## Annotation (2026-12-22): the two string tasks were never posed correctly

Found while diagnosing ARGCOMP-1 (`experiments/ARGCOMP-1/RESULT.md`, "A harness defect"). The text above is unchanged.

- `C-vowels` and `C-digits` reached the solver as raw, unencoded strings in every arm, because the runner passes declared
  types with raw values and `rei.lang_str.solve` encodes raw strings only when no types are declared.
- So the reading above that they need a "deep composition", and that they are "representation and composition limits",
  was not tested by this run. The compositions solved are out of 8 correctly posed tasks, not 10.
- With the input encoded, `C-digits` is reached by argument-preserving composition. `C-vowels` still is not: it needs a
  literal character set.
- The verdict does not change: all three taught gains are on integer tasks.
