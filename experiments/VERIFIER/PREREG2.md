# P3 VERIFIER run 2 (the last iteration): preregistration, frozen 2026-12-21 before any run-2 result

Context: run 1 was KEEP OFF (RESULT1.md). Every work-10 s hidden-valid loss came from abstention. Reranking changed no
outcome. Generated-data abstentions were mostly uncontested, and their calibration did not transfer to dev.

## The one change
Model v2 (`rei/verifier_model.json`, version verifier-42afed287f85, sha256 15a7e67f...) is model v1
(`rei/verifier_model_v1.json`, a0ca5a5a...) with the SAME weights, MARGIN 0.15 and TAU 0.1, plus one field:
`abstain_scope = 'contested'`.

The verifier now abstains only if BOTH hold:
- the chosen hypothesis's p < TAU;
- another fitting hypothesis behaves differently on REI's own probe inputs, so REI holds competing explanations.

It never abstains on an unchallenged single explanation. Reranking is unchanged.

TAU was re-checked on the generated TUNE split only: contested-only abstention at TAU 0.1 lost 0 correct fits and
removed 5 wrong ones. Generated TEST: 0 lost, 7 removed. Higher TAU values lost correct fits on TUNE, so TAU stays 0.1.
No dev material was used to choose anything. The run-1 dev numbers informed the direction of the change only through
the counts in RESULT1.md.

## Frozen rule: the same four conditions as PREREG.md
Arms, sets and budget are the same as run 1: B = NEW+ALL+M2r+W2, V = NEW+ALL+M2r+W2+V (now with model v2), M diagnostic.
Work 10 s, native3, fresh state. dev592, dev83, SM55.

ADOPT into the single-shot default if and only if:
1. hidden-valid(V) >= hidden-valid(B) on EACH of dev592, dev83 and SM55;
2. total wrong fits(V) < total(B) over the three sets;
3. the unit gate passes (tests.test_verifier, test_multihyp, test_profiles, P0 unit tests);
4. a V replicate on dev83 gives identical rows.

Otherwise KEEP OFF and PARK P3 (a second miss ends the dev iterations, per the main session). If adopted,
REI_LEGACY_DEFAULTS=1 keeps the old path.

Command: `SKIP_TRAIN=1 OUT=results/verifier2 bash experiments/VERIFIER/verda_verifier.sh` (SMOKE=1 first). This
benchmarks the committed model; data generation and training are skipped.

## Expected risk, stated before the run
If dev has no contested wrong fit at work 10 s, V equals B in hidden-valid and in wrong fits, and rule 2 fails.
Run 1's dev83 abstentions removed 8 wrong fits. Whether those were contested is not recorded in the bench rows.
