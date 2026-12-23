# Preregistration: LLM proposes, EX NIHILO certifies — sealed TreeHacks 2026 (2026-11-30)

Scorer: `examples/treehacks_test.py`, sha256 `f35485742f8e524358901b46077cdc39c312159e465692d905eef5b4de122766` (frozen before any idea was generated).
Certifier: `examples/idea_certify.py` (context = data before 2026-02-13; treehacks-2026 and later events excluded by name).
No row of treehacks-2026 has been viewed by anyone working on this project. The scorer reads it once, in `--run`.

## Arms (30 ideas each)
- `llm_only`: fresh Claude subagent, a fixed public brief (TreeHacks 2026, Stanford, Feb 13–15 2026; general tracks), no tools, no web.
- `llm_engine`: same brief, same model, plus the certifier: it may read the menu and check its drafts (novelty vs ~245k earlier
  projects, conventional pairs, adjacent pairs, under-priced/sponsor technologies), then chooses its own final 30. The engine never ranks.
- `resample`: 30 TreeHacks 2024/2025 winners chosen by a fixed hash (copy-past-winners control).
- `engine_only`: the certifier's top 30 adjacent technology pairs as bare ideas.

## Measures
- `closeness_auc`: each treehacks-2026 project's max TF-IDF cosine to the arm's ideas; AUC winners vs non-winners.
- `pair_rr`: MH risk ratio (by tag count) that a project uses one of the arm's technology pairs, winners vs non-winners.
- 95% CIs from 2,000 paired bootstrap resamples of projects.

## Hypotheses
- **T1 (primary):** closeness AUC(llm_engine) − AUC(llm_only) > 0 (lower bound above 0).
- **T2:** closeness AUC(llm_engine) > 0.5 (lower bound).
- **T3:** closeness AUC(llm_engine) − AUC(resample) > 0.
- Reported regardless: every arm's AUC, RR and winner hit rate.

## Caveats fixed in advance
- ~364 projects / ~62 winners: CIs will be wide; a null is likely even if a small effect exists.
- Contamination: the model's training data may include TreeHacks 2026 projects. Both LLM arms share it, so T1 is
  partly protected, but T2 can be inflated.
- Winners are often sponsor-track prizes; closeness to winners is not market value.

## Idea files (frozen after generation, before scoring)
- `llm_only.json` sha256 `5bbfb486a74ac20680cefe2f69f061a1dec72299c0b1051985a3f4afab21f6fc`
- `llm_engine.json` sha256 `282c1fd9fb1edc903a9a67000fa72b08c4a6dba9cf7075aab5818672343ad780`
- `resample.json` sha256 `2ad314fe9c9f55d09537b789d931bb62cf958742bdbf82df1f924ed4add29efc`
- `engine_only.json` sha256 `d92ec3e22a0a80be2def7b2fa6f92702507f8c15e015fe439658a71ff448367e`

## Sealed result (one run, 2026-11-30; `results/treehacks/sealed_result.json`)
364 projects, 62 winners.

| arm | closeness AUC [95% CI] | pair RR [95% CI] | winners using an arm pair |
|---|---|---|---|
| llm_only | 0.468 [0.389, 0.551] | 0.886 [0.735, 1.054] | 65% |
| **llm_engine** | **0.549 [0.468, 0.629]** | 1.131 [0.855, 1.436] | 55% |
| resample (past winners) | 0.459 [0.388, 0.536] | 0.938 [0.810, 1.070] | 76% |
| engine_only | 0.474 [0.395, 0.554] | 0.702 [0.000, 2.282] | 3% |

- **T1 CONFIRMED (narrowly):** llm_engine − llm_only = **+0.081 [0.004, 0.159]**.
- **T2 not confirmed:** llm_engine AUC 0.549, CI includes 0.5.
- **T3 not confirmed (just):** llm_engine − resample = +0.090 [−0.001, 0.185].
- Reading: the LLM alone and copying past winners both produce ideas that resemble the *non-winning* crowd (AUC < 0.5).
  The certifier moved the same LLM's ideas toward what won. Effect is one generation per arm on one event; the bootstrap covers
  project sampling, not the randomness of the LLM's own idea generation. Contamination would affect both LLM arms alike.
