# Preregistration: idea-judge benchmark (Devpost 262k), 2026-11-30

Frozen file: `examples/idea_judge.py`, sha256 `793a935a5135cfd5535a737b313f71118d2f7b58d12fd48017a4551223b6beb8`.
`--sealed` refuses to run if the file changes or if `results/idea_judge/sealed.json` already exists (one shot).

## Data and split
- `data/external/devpost_200k/projects.jsonl` → `compact_v1.jsonl` (idea content: title, tagline, built-with tags; effort: word counts).
- Events hashed with salt `exnihilo-judge-v1:`; 25% DEV, 75% SEALED. Eligible: ≥10 projects, ≥1 winner and ≥1 non-winner.
- DEV: 400 events (used for development, seen). SEALED: 1,500 events, fixed by hash, never scored before this file was frozen.

## Dev results (seen before freezing)
Within-event AUC vs Devpost prize flag; mean [95% bootstrap CI over events]; last column compares only projects
in the same event, same full-description-length quintile and same tag count (≤8):

| measure | AUC | effort+tagcount-stratified |
|---|---|---|
| effort_full_words | 0.634 | 0.540 [0.507, 0.573] |
| n_tags | 0.626 | 0.512 [0.498, 0.525] |
| tag_atypicality | 0.595 | 0.537 [0.508, 0.567] |
| prior_novelty | 0.525 | 0.506 [0.474, 0.539] |
| rival_distinct | 0.491 | 0.512 [0.482, 0.540] |

## Hypotheses (sealed)
- **H1 (primary):** `tag_atypicality` effort+tagcount-stratified AUC > 0.5: the lower 95% CI bound is above 0.5.
  Atypical technology combinations (rare pairs relative to independence, counts from earlier events only) help
  predict winning beyond effort and tag count.
- **H2 (secondary, expected null):** `prior_novelty` (text novelty vs everything seen before) has plain AUC CI above 0.5.
- **H3 (secondary, expected null):** `rival_distinct` (distinct from same-event rivals) has plain AUC CI above 0.5.
- Report all measures and all three columns regardless of outcome.

## Interpretation fixed in advance
- H1 confirmed → a weak, effort-independent "novel recombination" signal exists in what judges reward; it is a
  component for the judge, not a judge by itself (expected AUC ≈ 0.53).
- H1 not confirmed → idea-content novelty, as measured here, does not predict Devpost prizes beyond effort.
- Either way: Devpost prizes are mostly sponsor tracks; this tests what judges reward, not market value.

## Sealed result (one run, 2026-11-30; `results/idea_judge/sealed.json`, log `sealed.log`)
| measure | AUC | effort-stratified | effort+tagcount-stratified |
|---|---|---|---|
| effort_full_words | 0.639 [0.631, 0.646] | 0.539 | 0.527 [0.511, 0.542] |
| n_tags | 0.614 [0.606, 0.621] | 0.572 | 0.513 [0.506, 0.521] |
| tag_atypicality | 0.587 [0.580, 0.594] | 0.558 | **0.517 [0.502, 0.531]** |
| prior_novelty | 0.526 [0.518, 0.533] | 0.512 | 0.500 [0.483, 0.517] |
| rival_distinct | 0.487 [0.480, 0.494] | 0.487 | 0.491 [0.477, 0.504] |

- **H1 CONFIRMED, barely** (lower bound 0.502): atypical technology pairs carry a tiny signal beyond effort and tag count.
- **H2 confirmed against expectation** (plain AUC 0.526 > 0.5), but it disappears once effort/tag count are held fixed (0.500).
- **H3 not confirmed:** being distinct from same-event rivals slightly *lowers* the chance of winning (0.487).
- Reading: judges reward effort first; idea novelty as measured from text adds ~nothing; unusual tech recombination adds a sliver.
