# COVER: EUSolver-style partial-program combination for REI (PRIORITY 2; design and development result)

2026-12-20. Owner/Astra directive, PRIORITY 2. Label: development. Code: `rei/cover.py` (synthesizer, combined mode,
PARALLEL-B member); `rei/sm_plugins.py` (cross1 plugins `cover`, `all_sm`); `tests/test_cover.py`. `rei/induce.py` is
unchanged.

## 1. Basis (Alur, Radhakrishna and Udupa, TACAS 2017; read from the paper's PDF)

- **DCSolve (Algorithm 2):** enumerate terms and predicates separately. Each term gets a cover, the set of points it is
  correct on. A term whose cover equals that of an earlier term is not kept as a label, though the paper keeps such
  terms for repair. Once the covers jointly cover all points, a few more terms are enumerated (Remark 1, needed for
  semi-completeness). Then a decision tree unifies them.
- **Algorithm 3:** a multi-label ID3. A leaf is a term that covers every point of the node; otherwise the node splits on
  the predicate with the best information gain. Point labels are weighted by cover size (the paper's conditional
  probabilities).
- **Anytime and repair extensions:** smaller trees can come from more predicates; equivalent terms can repair a tree.

## 2. What REI already had

| piece | where | what it does |
|---|---|---|
| decompose-v2 `cond` goal | `engine/exnihilo/decompose2.py` (BESTD2 plans only, not the default BESTD) | `d_ifn(P, F1, F2)` map bodies, minimum support 2, top-down over its body stream |
| completeness fix for that conditional search | `rei/decompose2_patch.py` | re-checks predicates when new bodies appear |
| COND-1 | `rei/induce_cond.py` (this branch) | top-down guard splits over LANG-2b's synthesizer, constant sides first |
| CONST-1 thresholds and residues | const-compose branch, `rei/const1.py` | data-derived constants and filter constraints |
| PARALLEL-B | proposed in main's `docs/status/2026-12-20-day.md` §4.4 | an interface `member(task_visible, snapshot, meter, cancel) -> Candidate`, not built |

None of these does EUSolver's bottom-up step, a cover per term over all examples unified by a decision tree. That is
what COVER adds.

## 3. COVER (`rei/cover.py`)

`synthesize(rows, targets, grammar, budget)` has the signature of LANG-2b's synthesize, so it is a drop-in. Through a
scoped `installed()` it serves I1's hypotheses, the SM hypotheses, HOLE-1, and lang-str's typed synthesize via
SOLVERS. Steps:
1. **Term solver.**
   - Bottom-up over the grammar (variables, constants, LANG-2b's number operators, observationally deduplicated); each
     term gets a per-row correctness bitset.
   - The cheapest term per distinct cover becomes a label (at most 64); constants are legitimate labels, such as a
     reset or a wall.
   - A term correct on all rows is returned at once: a plain body is always preferred, so no branch is ever added
     unnecessarily.
   - Otherwise enumeration continues until the covers jointly cover every row, plus 256 more candidates (Remark 1).
2. **Predicates.**
   - Forms: v == c; v > c (thresholds between consecutive data values, CONST-1-style); v mod k == r for k ≤ 5
     (residues); v == w; v > w.
   - Ordered by size; data-derived literals only, so arbitrary literals are penalized by never being generated.
3. **Unifier.**
   - Algorithm 3 with the paper's information gain.
   - Depth at most 3.
   - Every leaf must hold at least 2 distinct rows, so no single exception is memorized.
   - A leaf takes the smallest covering term.
4. **Output.** Nested `d_ifn(predicate, left, right)`, correct on every row by construction; deduce verifies the whole
   program on the kernel.

**Sound pruning.** Rows with identical variable values and different targets are unsolvable for any function of those
variables, conditional or not, so COVER returns None at once.

**Charging.** Per term: `generated`, `executed` and `visits_logical`, as LANG-2b. Per predicate: `generated` and
`visits_logical`. Per tree node: `visits_logical`. All are deadline-bound.

**Combined mode** (`installed('combined')`): COND-1 first with half the remaining time, then COVER. Both wrappers share
one capture of LANG-2b's original synthesize, stored on the module object. An import-order bug, in which a wrapper
captured another wrapper as its base, was found by the first combined run and fixed before any reported number.

## 4. Development results (v7, 10 reference seconds, Python reference backend, local, 1 worker)

**SM dev v2, 55 tasks**, on top of SM-1's Stage B arm B1+M2r:

| arm | hidden-valid | T | P | O | C1 | wrong fits | long hidden valid | median work (reference s) |
|---|---|---|---|---|---|---|---|---|
| B1+M2r | 13 | 3 | 2 | 3 | 5 | 0 | 11 | 8.52 |
| + COND-1 | 23 | 8 | 3 | 4 | 8 | 1 | 11 | 8.18 |
| **+ COVER** | **22** | 7 | 3 | 4 | 8 | **0** | 9 | 8.26 |
| + COND-1 then COVER (combined) | 21 | 8 | 3 | 3 | 7 | 1 | 10 | 8.35 |

Readings:
- COVER alone solves almost as many SM tasks as COND-1 (22 vs 23), with no wrong fit: COND-1's track6-T wrong fit does
  not occur.
- The combined mode is not better here, because splitting the time costs about what complementarity gains on SM.
- On track6-T, COVER finds a correct, readable tree (stay → s; left → s > 1 ? s − 1 : 0; right → s + 1), but the
  35-node body exceeds the kernel's fuel over 9 steps, because `d_ifn` evaluates both branches. CONST-1's compact
  literals are the lever there, as SM-0 found.

**Element-wise conditional maps** (COND_ELEM-style, through I1's map hypothesis, real time, 4 s):

| target | I1 | + COND-1 | + COVER |
|---|---|---|---|
| x < 5 ? 2x : x − 3 | no | no | **yes** (hidden-valid) |
| x even ? x / 2 : 3x + 1 | no | no | **yes** |
| x > 7 ? 7 : x | no | yes | yes |
| abs(x − 4) | yes | yes | yes |

COVER is the mechanism for conditionals whose two branches are both non-constant. COND-1's constant-side-first splits do
not find those.

**PARALLEL-B member:** `cover.member(task_visible, snapshot, meter, cancel)`. It solves the first map above at 10
reference seconds in 0.88 s of work, via deduce, as `h_map(x > 4 ? x − 3 : x + x)`; `cancel()` stops it at the next
work charge.

## 5. Measurement at scale (reading rule fixed before any run)

**Verda:** `experiments/SM-1/verda_cover.sh` (LF; `smoke`, then `full`; about 10 min on 32 vCPUs). Arms on SM dev and
the 592-task integer-list screen:
- B1+M2r+W2 (the current best single-shot configuration);
- + COND-1;
- + COVER;
- + combined.

**Reading rule** (`read_cover.py`): an arm is carried forward if, against B1+M2r+W2:
1. it loses no more than 2 on the 592;
2. wrong fits rise by at most 1 on each set;
3. median work stays within 5 %;
4. it gains at least 3 on the 592 **or** at least 3 on SM dev.

The ext3 benchmark's COND_ELEM category is measured by ext3-bench through the cross1 plugin `rei.sm_plugins:cover`.

## 5a. COND-1's split selection (found through lang-str's typed path, 2026-12-21)

COND-1 returns the FIRST guard split whose two sides both fit. On `x < 5 ? 2x : x − 3` with 11 distinct rows it took
`x > 2` and fit the true side with a contrived `2 + (x + 2) mod 7`, which fails beyond the rows. `induce_cond.SELECT =
'smallest'` (opt-in) collects up to 4 fitting splits and keeps the smallest body. That yields `x > 4 ? x − 3 : x + x`,
which generalizes.

On SM dev under v7 it is identical to `'first'`: the same 23 tasks, wrong fits and work (`results/conds_sm`). So it costs
nothing there. Arm `B1+M2r+Cs+W2` is in `verda_cover.sh`; adopting `'smallest'` as COND-1's default waits for that
measurement.

## 6. Open

- **Case-level covers** (EUSolver over whole visible cases): covers of candidate whole programs from bidir's trials,
  with predicates over the input list and `d_ifl`. Designed, not built.
- **The anytime extension:** keep enumerating predicates after the first tree, to find smaller trees.
- **Fuel-aware unification:** prefer smaller trees when the body runs per element of a sequence. Literals come first.
