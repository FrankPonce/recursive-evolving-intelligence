# NEURO-A screen: preregistration (frozen 2026-12-21, before any benchmark result)

## What is tested
Task-level neural operator prediction (DeepCoder, Balog et al. ICLR 2017, adapted to REI's level-wise search), from
the advisor's NEURO-PARALLEL-1 directive.

Pipeline:
- Features: `rei/guidance/op_features.py`, visible cases only, about 0.2 ms per task. Block A is MBX's GUIDE-1 property
  signature (shared registry `guide1-props-v1`); block B is 96 numeric task aggregates (`neuroa-feat-v1`).
- Model: `rei/guidance/models/op_model.json`, a 192 -> 128 -> 64 -> one logit per operator MLP. Training: numpy
  AdamW, batch 256, early stopping, offline. Inference is plain Python, under about 1 ms per task.
- Ranking: `rei/guidance/op_rank.py`, once per task.
- Search integration: `rei/guidance/op_plugin.py`. Per-operator level costs for every task-level enumerator, merged
  with each stage's own costs. Structural primitives, constants and unknown operators are never delayed.

Model and data are frozen with this file:
- Model version: `neuroa-ea170756baf9`.
- Data: `experiments/NEURO-A/data/ds1.jsonl.gz`, sha256 81ae1b24...; 29,202 examples from 3,234 distinct programs.
- Data sources: REI's G3 corpus and lessons; REI's own held-out-valid solutions on P3's generated tasks; DREAM-1
  generated records; and type-compatible specializations of those programs.
- The training data contains no benchmark material: the builder refuses data/dev, data/ext3, SM-0, automata-eval and
  custodian paths.
- Diagnostics on the program-group test split (diagnostic only; `data/train_report_ds1.json`): mAP 0.854 vs
  frequency 0.422. All true spine operators in the top 25 %: 93.0 % vs frequency 88.8 %.

## Arms (bench_mode; single-shot default profile = B)
| arm | single-shot extra | mode |
|---|---|---|
| B | (none) | `NEW+ALL+M2r+W2`, the current default |
| **NA (primary)** | `NEUROA` | tiers: top 25 % of ranked operators cost 1 level, next 25 % cost 2, the rest 3; native-compatible |
| NAs (secondary) | `NEUROA_SOFT` | 1 / 1 / 2, the ordering-only mode |
| NAe (secondary) | `NEUROA_EXPAND` | sort-and-add per enumerator, 15 / 25 / 60 % of its first slice; Python path |

In all NEURO-A arms, bidir's forward enumerator runs on the Python reference so that costs apply there (charges are
identical).

## Frozen default-on rule (primary arm only)
Run on Verda: native3, work budget 10 s, fresh state, every task in its own exam(). Sets: dev592 (S0A..S3B), dev83
(data/ext3/dev_native_all.jsonl), SM55.

NEUROA goes into the single-shot default if and only if ALL of the following hold:
1. hidden-valid(NA) >= hidden-valid(B) on EACH of dev592, dev83 and SM55;
2. total hidden-valid(NA) > total hidden-valid(B) (strictly more solves);
3. total wrong fits(NA) <= total wrong fits(B);
4. the unit gate passes (tests.test_neuroa, test_profiles, P0 unit tests);
5. a replicate of NA on dev83 gives identical rows (program, fit, hidden).

Otherwise NEUROA stays an off-by-default extra.
- The secondary arms are reported, never adopted from this run; adopting one would need its own frozen rule.
- Wall 10 s on dev83 (B vs NA) is reported only.
- The feature + inference cost (about 1 ms per task) is not a work counter in accounting v8. It is reported, and a
  `guide_infer` counter is proposed for a versioned migration before any adoption is final.
