# Preregistration R1: generation-variance replication on TreeHacks 2026 (2026-11-30)

Scorer: `examples/treehacks_replicate.py`, sha256 `faa2c90d30048f8dc2adc429573c7019a478a3679d8ea28007611d232d28d50f` (frozen before generations 1–4 existed).

## Why
The original test (`PREREG_TREEHACKS.md`, T1 +0.081 [0.004, 0.159]) used one generation per arm; its CI covered project sampling
only. R1 asks whether the effect survives the randomness of the LLM's own idea generation.

## Protocol
- Same event (treehacks-2026), same closeness measure, same certifier (cache `certifier_v2.pkl`), byte-identical briefs
  except output file names. Generations 1–4: 8 fresh agents (4 per arm), launched together, no access to event rows,
  results or each other. Generation 0 is the original run.
- Hierarchical bootstrap over projects and generations, 2,000 draws.
- The analyst has seen only the original aggregate AUCs, not event rows; nothing in the procedure was changed after seeing them.

## Hypotheses
- **R1 (primary):** mean over 5 generations of AUC(llm_engine) − AUC(llm_only) > 0 (lower bound above 0).
- **R2:** mean AUC(llm_only) < 0.5 (upper bound below 0.5): unassisted LLM ideas resemble the non-winning crowd.
- **R3:** mean AUC(llm_engine) > 0.5 (lower bound above 0.5).

## Limit fixed in advance
Same event as the original, so this tests robustness to generation randomness, not generalization to new events
(that needs post-cutoff events, which requires new data).

## Generation files (frozen after generation, before scoring)
- `results/treehacks/llm_only.json` sha256 `5bbfb486a74ac20680cefe2f69f061a1dec72299c0b1051985a3f4afab21f6fc`
- `results/treehacks/llm_engine.json` sha256 `282c1fd9fb1edc903a9a67000fa72b08c4a6dba9cf7075aab5818672343ad780`
- `results/treehacks/rep/llm_only_g1.json` sha256 `a957ceca135d7dd0d8f40173e2faa2d3d0a33d835870e96e1dfca9281fe187b0`
- `results/treehacks/rep/llm_engine_g1.json` sha256 `21ef5f8b30599a9c9e8d083fd6f1cb4666a3ca6e92b9fa78fbf69dd30a444380`
- `results/treehacks/rep/llm_only_g2.json` sha256 `a6d930e7b3495acf6c8394f831b9e9aa3524f3cbc29f0e7dd1950d8c3d082e69`
- `results/treehacks/rep/llm_engine_g2.json` sha256 `8717715e4892367cfd752b54c0f556d584f1f5bfeec15d60bdc5826197bc4f45`
- `results/treehacks/rep/llm_only_g3.json` sha256 `fef7357a188867da2918ff3202bdb0fd49a6ccc127405e75557e44f0af9b83b7`
- `results/treehacks/rep/llm_engine_g3.json` sha256 `c9a1b8e3e7deeddf44a80305b63264664e44b604616668f9c3f1f4df1006a439`
- `results/treehacks/rep/llm_only_g4.json` sha256 `d6ac08aa5881d2a3c650e1046e10e95ed98c1004834d5263dd20bf88b2049a57`
- `results/treehacks/rep/llm_engine_g4.json` sha256 `133c9ce30cbf6adf67114cacfdc2020b9ad34bd230debfefa9b6c71fa156529c`

## Result (one run, 2026-11-30; `results/treehacks/replication_result.json`)
| generation | llm_only | llm_engine | difference |
|---|---|---|---|
| g0 (original) | 0.468 | 0.549 | +0.081 |
| g1 | 0.421 | 0.502 | +0.081 |
| g2 | 0.439 | 0.539 | +0.101 |
| g3 | 0.455 | 0.506 | +0.052 |
| g4 | 0.475 | 0.570 | +0.095 |
| **mean** | 0.452 [0.375, 0.530] | 0.533 [0.456, 0.611] | **+0.082 [0.017, 0.146]** |

- **R1 CONFIRMED:** the certifier effect survives generation randomness; it is positive in 5/5 generations (range +0.05 to +0.10).
- R2 not confirmed (LLM-only upper bound 0.530; the point estimate is below 0.5 in all 5 generations).
- R3 not confirmed (LLM+engine lower bound 0.456).
- Still one event. Generalization to new events needs post-cutoff data (Cal Hacks 13.0, HackGT 13 identified; Devpost
  galleries refuse automated access, HTTP 403).
