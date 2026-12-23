# P3 VERIFIER: preregistration (frozen 2026-12-21, before any training or benchmark result)

## What is tested
`rei/verifier.py`: a learned verifier over MULTIHYP's candidate set (`rei/multihyp.py`). After REI's first visible fit
(the incumbent), MULTIHYP collects alternative fitting programs within the same allowance. The verifier scores every
hypothesis with P(generalizes | task, hypothesis), computed from visible cases, REI-generated probe inputs, the
program's structure and the route that produced it. It returns:
- the hypothesis with the highest score, if that score beats the incumbent's by at least MARGIN; otherwise the incumbent;
- no program (abstain) only if ABSTAIN is enabled and the chosen score is below TAU.

MARGIN and TAU are fixed on the generated TUNE split (below) and written into the exported model file before any
benchmark run. The benchmark never tunes them.

Arm under test: `NEW+ALL+M2r+W2+V` = `Rei(mode='single-shot', ss_extras=('VERIFIER',))`. VERIFIER implies MULTIHYP's
alternatives, with the verifier's selection in place of MULTIHYP's Occam score.
Baseline: `NEW+ALL+M2r+W2`, the single-shot default.
Diagnostic only, never the decision: `NEW+ALL+M2r+W2+M`, which is MULTIHYP with the Occam score.

## Training data (no evaluation material)
- Tasks come only from procedural generators (`experiments/VERIFIER/families.py`): seeded families of integer-list,
  integer and string functions, with "human-like" constants (small and round numbers more likely). Each task has 3 to 5
  visible cases and 10 held-out cases. The held-out cases include edge cases: empty lists, out-of-range values, and
  values next to the family's constants.
- Hard negatives: hypotheses REI produces itself (single-shot profile plus MULTIHYP alternatives, work budget) that fit
  the visible cases but fail a held-out case. Positives: hypotheses that pass every held-out case.
- dev592, dev83 and SM55 hidden tests are never used for training, tuning, feature design or threshold choice.
  The data generator refuses any path under `data/dev`, `data/ext3`, `experiments/SM-0` or `D:\automata-eval`.
- Generated tasks split by task-id hash: TRAIN 70 %, TUNE 15 %, TEST 15 %. The split is fixed by the hash rule before
  generation. MARGIN and TAU are chosen on TUNE. Offline numbers are reported on TEST.

## Frozen default-on rule
Run on Verda: v8 limits as the default (seq-8192), native3, work budget 10 s, fresh state, every task in its own exam().
Sets: dev592 (S0A..S3B), dev83 (data/ext3/dev_native_all.jsonl), SM55 (experiments/SM-0/dev).

VERIFIER goes into the single-shot default if and only if ALL of the following hold:
1. Hidden-valid of V >= hidden-valid of the baseline, on EACH of dev592, dev83 and SM55.
2. Total wrong fits (visible fit, hidden fail) of V over the three sets is STRICTLY LOWER than the baseline's.
3. Unit gate passes: `tests.test_verifier` plus the P0 unit tests in the Verda script.
4. Determinism: a replicate of V on dev83 gives identical rows (program, fit, hidden) to the first V run.

Otherwise it stays an off-by-default extra (`REI_SS_EXTRAS=VERIFIER`), and the result is reported as is. If adopted,
`REI_LEGACY_DEFAULTS=1` keeps the old path. Wall-budget rows (dev83, wall 10 s) are reported but are not part of the rule.

## Reported offline (generated TEST split; diagnostic)
- Selection accuracy on tasks with at least one correct hypothesis.
- Wrong first fits fixed, and correct incumbents broken, by verifier selection vs the Occam score vs the incumbent.
- With ABSTAIN: wrong fits removed vs correct fits lost.
- AUC of the pointwise score. Logistic-regression baseline vs MLP on the same features.
