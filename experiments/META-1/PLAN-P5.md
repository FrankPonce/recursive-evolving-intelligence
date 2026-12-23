# META-1 P5: reflexes (learned applicability models for familiar procedures)

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Source:** owner directive via Astra.
**Branch:** `claude/meta1-reflex`, from main 6e268f6 (LIB-BOUND v1 in the lifelong default).
**Code:** `rei/reflex.py`. It reuses the shared property registry `rei/guidance/properties.py` (`guide1-props-v1`),
brought from `claude/neurob-fast`.

## Idea

A familiar skill should run as a cheap, checked reflex before search, with fallback.

## Where the time is (from the LIB-BOUND confirmation rows, 6,400 lifelong solves)

- **Recall** already handles exact reuse cheaply: 394 solves via recall, median 0.05 reference seconds.
- **The cost is search:** 442 bidir, 337 deduce and 216 REI-best solves take seconds, and unsolved tasks spend the full
  10 s.

The reflex therefore sits **after a recall miss and before search**.

## Mechanism (`rei/reflex.py`)

### Familiar procedures
These are the context store's procedural memories with at least 2 positive events:
- stored from a task;
- returned by recall as an exact fit;
- called as an activated operator by a fitted solution;
- the base of a reflex that fit.

Events are recorded in `Rei.learn`, so only learning solves update the models. Exams never train them, and no hidden
cases are used.

### Applicability model
One naive-Bayes model per familiar memory, learned online and deterministic, over the task's io property signature (24
properties × 4 values):
- **Score** = Σ log P(value | the memory's positive tasks) − log P(value | all observed tasks), with Laplace smoothing 1.
- **Skip rule:** a memory whose failed reflex checks exceed 3 × its positives is not tried.

### Reflex
- The 3 best-scoring familiar memories with score ≥ 0 are tried.
- For each, the checked forms `op(m(x))` and `m(op(x))` run over every built-in unary list operator, in fixed order, on
  the visible inputs only.
- The first form that reproduces every visible case is returned (via `reflex`).
- If nothing fits, the normal solve runs with the remaining allowance (fallback).

### Cost
- Memory and operator executions are charged executions.
- Signatures and model lookups are charged through `structural` at 3.3e-8 s per count (the `guide_infer` convention).

### Switch and scope
- `REI_REFLEX=1`; never under the legacy switch.
- Lifelong (CTX) only: the single-shot path never reaches it. The single-shot check below verifies that.

## Run (`verda_reflex.sh`; SMOKE=1 first)

**Lifelong** (`cascade.py`): 8 dev592 streams (S0-S3 × 8 orders), 8 sessions, work 10 s, native3.

| arm | configuration |
|---|---|
| BASE | the 6e268f6 default (with LIB-BOUND) |
| REFLEX | `REI_REFLEX=1` |

**Single shot:** arm NEW+ALL+M2r+W2, work 10 s, BASE vs REFLEX on dev592, dev83 and SM55.

**Measures** (`verdict_reflex.py`):
- hidden-valid in total and per family group (S0–S3);
- wrong fits;
- work units over the solves hidden-valid in both arms (all phases, and the exam phases alone: held-out related tasks);
- reflex activations and incorrect activations (reflex returns that are hidden-invalid);
- units on the activated tasks against BASE.

## Frozen rule (REFLEX vs BASE; written before results)

**ADOPT** (reflexes into the lifelong default) only if all of these hold:
1. lifelong hidden-valid is not lower in total, nor on any family group;
2. lifelong wrong fits are not higher;
3. **computational savings:** work units on the commonly hidden-valid solves are at least 5 % lower;
4. incorrect activations are at most 5 % of reflex activations;
5. single shot is not lower on any set, and its wrong fits are not higher;
6. the unit gate passes.

Otherwise **KEEP OFF**.

There is no wall-clock gate. Under the owner's 2026-12-21 rule, any wall gate would be judged on the median of three
runs.

## Caveats

- The dev592 streams are rotations of the same families.
- Learning-history divergence (see LIB-BOUND's ZYXW analysis) can move individual tasks either way. Condition 3 compares
  only the solves both arms got right.
