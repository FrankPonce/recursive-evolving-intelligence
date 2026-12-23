# Preregistration: adjacent-possible generator retrodiction (Devpost 262k), 2026-11-30

Frozen file: `examples/idea_generator.py`, sha256 `96c3515d806059d914c07f3fc494c8242025366a33ae84182a163b4ad1f92dea`; it imports the split, data loading and
bootstrap from `examples/idea_judge.py` (sha256 `793a935a5135cfd5535a737b313f71118d2f7b58d12fd48017a4551223b6beb8`, frozen in PREREG_JUDGE.md). One shot.

## Setup
- Same event split as the judge (salt `exnihilo-judge-v1:`): 400 DEV events seen; 1,500 SEALED events, never used by any
  generator before this file was frozen (the sealed judge run scored measures, not generators).
- Before each event, each generator sees only the event's Devpost themes and projects from events that ENDED before it
  STARTED, and names K=50 technology pairs (built-with tags). A project hits if it uses a named pair.
- Score: Mantel-Haenszel risk ratio (RR) of hitting, winners vs non-winners, stratified by event × tag count (≤8).
  95% CI by bootstrap over events (1,000 resamples; paired resamples for differences).
- Generators: `resample` and `popular` (controls: conventional pairs, popular with earlier winners) and `adjacent`
  (EX NIHILO: both technologies rising in the event's themes over the last 12 months vs the 12 before, and
  under-combined so far relative to independence).

## Dev results (seen; K chosen among {10, 50} on dev)
| generator | RR [95% CI] | winner hit | non-winner hit |
|---|---|---|---|
| resample | 0.861 [0.818, 0.909] | 0.322 | 0.294 |
| popular | 0.940 [0.908, 0.970] | 0.584 | 0.518 |
| adjacent | 1.298 [1.056, 1.603] | 0.044 | 0.025 |
adjacent − popular: 0.358 [0.116, 0.664]. (K=10: adjacent 1.079 [0.713, 1.659], hit rate 1%.)

## Hypotheses (sealed)
- **G1 (primary):** `adjacent` RR lower 95% bound > 1 (winners use adjacent-possible pairs more than comparable non-winners).
- **G2:** adjacent − popular RR difference lower bound > 0.
- **G3 (secondary):** `popular` RR upper bound < 1 (conventional winning combinations are already used up).

## Interpretation fixed in advance
- G1 confirmed: before an event, the engine can name technology combinations that winners disproportionately use;
  but the hit rate is low (≈4% of winners), so it is a pointer, not "a winning idea". A pair is an ingredient, not an idea.
- G1 not confirmed: the dev effect was noise or K-selection.
- Devpost prizes are mostly sponsor tracks; sponsors' own technologies may drive "rising" pairs. Not market value.

## Sealed result (one run, 2026-11-30; `results/idea_judge/generator_sealed_k50.json`, log `generator_sealed.log`)
| generator | RR [95% CI] | winner hit | non-winner hit |
|---|---|---|---|
| resample | 0.859 [0.836, 0.881] | 0.329 | 0.295 |
| popular | 0.940 [0.925, 0.954] | 0.583 | 0.511 |
| adjacent | 1.097 [0.994, 1.209] | 0.040 | 0.029 |
adjacent − popular: **0.157 [0.049, 0.273]**.

- **G1 NOT CONFIRMED** (lower bound 0.994): the dev effect (1.30) shrank to 1.10 on fresh events — dev inflation again.
- **G2 CONFIRMED:** adjacent-possible pairs beat popular-with-past-winners pairs.
- **G3 CONFIRMED:** conventional combinations (resampled or popular with earlier winners) are used *less* by winners than by
  comparable non-winners — the clearest finding: copying what won before is a losing strategy.
