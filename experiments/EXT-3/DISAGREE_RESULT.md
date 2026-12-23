# EXT-3-DISAGREE: why REI and Qwen3.5-2B solve different tasks (DIAGNOSTIC, development material only, 2026-12-20)

**Scope:**
- the 72 hidden-scored development tasks from the pilots;
- REI at 10 reference s (`results/pilot_rei_dev_10s.json`) vs Qwen3.5-2B with thinking on
  (`results/verda/llm_dev_on.json`).
- Script: `experiments/EXT-3/disagree.py`. Per-task derived features are in `results/disagree.json`.
- No fresh or confirmatory material was read.

**Limits:** Qwen's code and reasoning text were not kept by the pilot harness (only hashes). Qwen-side mechanisms are
therefore inferred from outcomes, tokens and errors. The next run keeps raw responses outside git
(`--save-responses`).

## Contingency (exact McNemar, two-sided p = 0.664)

| | Qwen solves | Qwen fails |
|---|---|---|
| **REI solves** | 8 | 12 |
| **REI fails** | 9 | 43 |

## Algorithmic structure

The input-output relation is computed automatically from all cases (`disagree.py: features`):

| relation | REI-only (12) | Qwen-only (9) | both (8) | neither (43) |
|---|---|---|---|---|
| slice (prefix/suffix) | 3 | 0 | 3 | 0 |
| filter or select (output a subsequence) | 4 | 2 | 2 | 7 |
| rearrange and select (values from the input, order changed) | 2 | 1 | 1 | 7 |
| reorder (a permutation) | 1 | 0 | 1 | 5 |
| construct (new values not in the input) | 1 | **4** | 0 | 13 |
| position or context map | 0 | 1 | 0 | 4 |
| aggregate (integer or bool output) | 1 | 1 | 1 | 7 |
| outputs with values absent from the input | 1 | **5** | 0 | 17 |

**Reading:**
- **REI's unique solves (12):** positional and structural selections it builds from its list primitives.
- **Qwen's unique solves (9):** tilted toward constructing new values (4 of 9 "construct"; 5 of 9 have values absent
  from the input).
- **The 43 unsolved tasks:** dominated by construct, aggregate and position-dependent maps.

## Side by side

| question | REI | Qwen (thinking on) |
|---|---|---|
| **Search reach / generation:** how the system failed where the other succeeded | On the 9 Qwen-only tasks, REI found nothing on 7. It spent a median 99 % of its allowance (2 hit the strict allowance stop), so these failures are bounded by search under the budget, not early exits. On 2 it fit the visible cases with programs of size 11 and 9 that failed hidden (overfitting). | On the 12 REI-only tasks, Qwen never fit the visible cases in 3 attempts: 0 of 12 visible passes. 2 tasks had truncated, no-answer calls; 2 ended with `KeyError: 'f'` (a function under another name); the rest were wrong code. It used more tokens (median 5,824 completion tokens per task vs 2,997 on its own solves): long reasoning that did not converge. |
| **Generalization** (visible fit vs hidden pass) | 20 hidden of 28 visible fits; 8 overfit (2 in Qwen-only, 6 in neither) | 17 of 18 visible fits passed hidden. A visible fit almost always generalized. |
| **Representation availability** | all 72 are native-format tasks | irrelevant (general Python) |
| **Intermediate computation** | REI-only programs are short (median size 5): `d_head`, `d_tail`, `d_take`, `d_drop`, `reverse`, `unique`, `d_cons`, `d_every2`, `delta`, `h_map`. Unsolved construct tasks would need arithmetic bodies inside maps over positions, beyond what it reaches in 10 s. | not observable without response text |
| **Dependence on learned abstractions** | none: the fork's library was empty, and every solve came from bidir (28) or deduce (4); REI-best's memory recall solved none. The pilot measures the existing core without acquired abstractions. | n/a |
| **Truncation / runtime** | n/a | 14 of 72 tasks had a truncated call: 1 in both, 2 in REI-only, 11 in neither. Truncation mostly hits tasks neither system solves. |
| **Thinking-off Qwen** | n/a | solved 6, of which 3 Qwen-only, 2 REI-only and 1 both |

## What this suggests (hypotheses for the fresh set, not conclusions)

1. **Complementarity:** REI is strong on exact structural selection from examples, where Qwen's reasoning does not
   converge. Qwen is stronger where outputs are constructed arithmetically. A union of the two would reach 29/72 here.
2. **REI's bottleneck on these tasks is search reach under budget**, not representation: every task is native. It
   matches the construct and position-map share of the unsolved set, so higher-order body induction (LANG-2b I1) and
   parameter induction are the relevant development mechanisms. Each needs its own named arm.
3. **Qwen's failures on REI-only tasks are reasoning, not infrastructure:** 0/12 visible fits, with long reasoning.
   Only 4 of those 12 involve truncation or naming errors.
4. **Generalization asymmetry:** Qwen's visible fits generalize (17/18); REI's overfit in 8/28. The cause is 8
   visible examples against a large program space. A simplicity prior or held-out visible check is a candidate REI
   change, to test on development material.

**Not addressed here:**
- generalization to larger inputs: list_functions has no reference implementation to generate new cases from;
- whether Qwen recognized familiar algorithms: needs response text and the contamination probe.
- Both are planned for the next run.
