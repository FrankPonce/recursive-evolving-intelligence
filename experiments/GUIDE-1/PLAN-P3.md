# NEURO-B P3: a competent runtime for GUIDE-1 intermediate-value scoring, then a fair test

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Base:** main f391fe0. GUIDE-1's files come from `claude/lib-bound` ae1f1ca.

## 1. Where the time went (local profile, `profile_guide.py`)

Profile setup: 6 synthetic tasks, 20,000 candidates each, Python 3.12 on the laptop, one core. Every row searches the same
number of candidates.

| implementation | guided wall | relative |
|---|---|---|
| unguided search | 0.76 s | 1× |
| GUIDE-1 v1 (per-value registry scorer) | 12.15 s | 16× |
| P3 batched runtime (`rei/guidance/fast.py`) | 1.92 s | 2.5× |

In v1, about 75 % of the guided time went to property signatures: 2.7 M wrapped property calls, `seq` / `_ints` /
`repr`. Inference took about 8 %, the search itself about 7 %.

**GUIDE-1's "50-minute timeout" was mostly not inference.** `eval.py`'s synthetic-task generator searched with a
3,000-candidate budget, which never reaches weight 5. Its loop therefore never ended. It is now fixed: the budget reaches
weight 5+, and attempts are capped.

## 2. Runtime (`rei/guidance/fast.py`)

The runtime uses the same model, features and probabilities as v1. `tests/test_guide_fast.py` checks equality with the
reference scorer: signatures on 400 random pairs, probabilities for lr / tree / mean, and the batched search against
per-value scoring.

### Task-level cache
Computed once per task:
- the io signature and its logit;
- per case, the facts of the target and of the input: length, tuple, element set, sorted tuple, sum, max, sortedness,
  repeats, palindrome, nonnegativity.

### Per value
- One fact pass over the value.
- 24 closed-form relations against the cached facts, as codes 0 / 1 / 2.
- The signature is the bitwise OR over cases, computed with numpy over the whole batch.
- Values other than integers and integer lists fall back to the registry, so the semantics stay exact.

### Batched inference
The model is linear in one-hot features, so the logit is a sum of table gathers. The depth-3 tree is evaluated with
vectorized masks.

### Scheduling
The search scores a level's new values in one batch at the end of that level. This is exact: a value kept at level w gets
weight w' ≥ w, and level w reads only weights ≤ w − 1.
- Only newly retained (observationally new) values are scored.
- No Python callback runs inside the candidate loop.
- Term sizes are cached. This speeds up both arms equally.

### Bug fixed
v1 scored with `value_size = 0`, although the model was trained on the term size.

## 3. Rust core (`native/guide_core`)

The core is a pure Rust crate with no dependencies and no Python. It contains the facts, the relations, the signature, the
LR / tree / mean model, the bins and the `guide_infer` count.
- `tests/vectors.rs` checks the core against 600 vectors produced by the Python reference (`make_vectors.py`): signatures
  are equal, and probabilities agree within 1e-12.
- `examples/bench.rs` measures 1.3 µs per value on the laptop. The Python runtime takes about 84 µs per value (marginal
  over unguided) and v1 about 800 µs.
- Model tables use the format `neurob-tables-v1`, written by `rei.guidance.fast.export` as
  `rei/guidance/models/neurob-p3.tables.json`.
- **Bindings:** the native session owns `rei_native`. The interface is `Model::task(xs, ys, io)`,
  `Model::score_batch(task, [(values, size)]) -> (probabilities | None, guide_infer count)` and `delta(p)`. `None` means
  "fall back to the registry".
- This run uses the Python runtime. The stage's search loop is Python, so per-candidate search cost, not scoring,
  becomes the floor.

## 4. Charging

The `guide_infer` count per batch is:
- feature element visits: 8 passes × the per-case lengths of the value, the target and the input; plus
- model multiply-adds: 2 × 24 lookups + 1 per value.

This is NEURO-A's convention. The count is recorded in `meter.c['guide_infer']` and charged under the allowance through
`structural` at the provisional rate 3.3e-8 s per count, until the accounting v9 counter lands. The search itself pays
enumerator charges per candidate: generated, executed, and node visits = term size × cases.

## 5. Model (`train_p3.py`, frozen)

- **Data:** 36,000 records from 300 unguided searches on random integer-list inputs. No development or evaluation
  material is used.
- **Labels:** one sub-expression positive and one non-sub-expression negative per target. Every second search draws hard
  negatives from the positive's own weight level.
- **No equivalent negatives:** observational deduplication keeps one term per value, so a negative never has a positive's
  value.
- **Model:** logistic regression, held-out AUC 0.956, model_id `guide1-13cc64765bea`. The depth-3 tree reaches 0.891 and
  is reported only.
- **Superseded by section 8:** the model is now trained on size- and kind-matched negatives, `guide1-84346772b1f6`.

## 6. Test (`verda_neurob.sh`; SMOKE=1 first)

The stage (`rei/guidance/stage.py`, `REI_GUIDE`) works as follows:
- the BUSTLE search runs first in each `Rei._solve`, with 15 % of the solve's seconds (virtual seconds under work
  budgets);
- a fit on the visible cases is returned;
- otherwise REI's plan runs with the original seconds. The per-solve allowance caps the total, as in POLY's convention.

Three arms, all on the current main default (`NEW+ALL+M2r+W2`):

| arm | stage |
|---|---|
| BASE | none |
| GUIDED | model on |
| UNGUIDED | the same stage without the model |

GUIDED vs UNGUIDED compares the model at equal total work (work 10 s) and at equal wall time (wall 10 s).

**Sets:** dev592, dev83 and SM55 at work 10 s, plus dev83 at wall 10 s.

## 7. Frozen rule (GUIDED vs BASE; written before results)

**ADOPT** only if all of these hold:
1. hidden-valid is not lower on any of the four sets;
2. hidden-valid is higher in total;
3. wrong fits are not higher in total;
4. the unit gate passes.

Otherwise **KEEP OFF**.

GUIDED − UNGUIDED is reported as the model's own effect. It does not decide adoption.

## 8. COMPASS-1 A addendum (2026-12-21, base main bac4afe)

**Defects fixed:**
1. **Train/inference parity.** Inference now passes the term size, as in training. `TestDefects.test_train_inference_feature_parity`
   checks the trainer's record features against `score.Model` and `fast.FastModel` (lr / tree / mean), and that the
   search's cached sizes equal the record size. `train(use_size=False)` drops size consistently: the column is zeroed in
   training and its weight stays 0.
2. **Seeded constants.** A constant that solves the task is returned before any enumeration
   (`test_constant_solution_is_returned`).

**BUSTLE Synthesizer.java design** (pinned d08baa7; `third_party/README.md`):
- every new value is checked for an exact solution before inference;
- retained values are scored in batches of at most 1,024, flushed at weight boundaries;
- reweighting follows Synthesizer's rule (`score.RULE = 'synthesizer'`);
- task facts and signatures are cached. The Rust core has `added(p)`.

**Size check** (`size_check.py`). Synthetic data only. Train and test sets come from different seeds. Samplers: R
(random / same-level negatives) and M (negatives matched in term size and kind).

**Model choice, frozen BEFORE the size check's results were seen.** Ship the R+size model (the P3 recipe) unless one of
these holds:
- (a) size alone reaches AUC ≥ 0.70 on R_test; or
- (b) the R+size model's AUC on M_test is more than 0.10 below its AUC on R_test.

If either holds, ship a model trained on M negatives. Keep size only if M+size scores at least as well as M−size on
M_test.

The chosen model is retrained by `train_p3.py` with the same seeds and sizes as P3. Its recipe is recorded in the
model JSON.

**Size check result** (`size_check.json`; seeds 11 train / 12 test; 150 searches each):

| | R_test | M_test |
|---|---|---|
| size alone (smaller = positive) | **0.792** (mean size + 2.87 / − 6.03) | 0.500 |
| R+size (w_size −2.03) | 0.957 | 0.857 |
| R−size | 0.951 | 0.862 |
| M+size (w_size −0.24) | 0.895 | 0.879 |
| M−size | 0.892 | 0.879 |

What the numbers show:
- The classifier leans on size partly: size alone scores 0.79.
- Most of the signal is not size. Without size, R still reaches 0.95. With size and kind matched, the models still reach
  0.86–0.88.

Applying the frozen rule:
- (a) holds, so the shipped model is trained on M negatives;
- size is kept, because M+size 0.8790 ≥ M−size 0.8788.

The retrained `train_p3.py` model is `guide1-84346772b1f6`: 26,086 records, held-out AUC 0.884 on matched negatives.

**Profile after the addendum** (6 synthetic tasks × 20,000 candidates, laptop):

| configuration | time |
|---|---|
| unguided | 0.59 s |
| guided, profiler off: total | 0.67 s |
| guided, profiler off: features | 0.30 s |
| guided, profiler off: prediction | 0.01 s |
| guided, profiler off: enumeration and the rest | 0.37 s |
| v1 guided (profiler on) | 10.2 s |
| P3 guided (profiler on) | 1.8 s |
