# Preregistration F: LLM + certifier on two events after the model's training cutoff (2026-11-30)

Scorer: `examples/fresh_test.py`, sha256 `49a2baacac080dfc23a27b2953b1cc1da90d63d92fc425badd12056a73ef1782` (frozen before any idea for these events existed).
Certifier: `examples/idea_certify.py --event {cal-hacks-13 | hackgt-13}`; contexts use only data from before each event's start
(Cal Hacks 13.0: 2026-10-23; HackGT 13: 2026-09-25), including TreeHacks 2026; Hacktech 2026 is never used (no winner labels).

## Data (exported by the user from Devpost; the analyst has seen only counts)
- data `cal-hacks-13-0.json` sha256 `d19c653781311d941ae32fc64251827b35c86e59467a1d8dfe4208f461785476`
- data `gt-13-0.json` sha256 `99db71944859199b30b5b9f89ae677a35e0b0f59e8612632529916def0e94432`
- Cal Hacks 13.0: 651 projects, 92 winners. HackGT 13: 268 projects, 31 winners. All projects have tags.
- Both events took place after the model's training cutoff (June 2026), so the model cannot have memorised them.

## Arms per event
- `llm_only_g1..g3`: fresh agents, public pre-event brief only, no tools besides writing the file.
- `llm_engine_g1..g3`: same brief plus the certifier for that event (menu + check); the LLM chooses its final 30.
- `resample`: 30 winners of the series' previous edition (Cal Hacks 12.0, HackGT 12), fixed hash.
- Briefs: identical across arms apart from the certifier section and output paths (recorded in EXPERIMENTS.md).

## Hypotheses (closeness AUC; hierarchical bootstrap over projects within event and generations)
- **F1 (primary):** pooled mean over the two events of AUC(llm_engine) − AUC(llm_only) > 0 (lower bound above 0).
- **F2:** per-event differences reported with CIs (no claim per event; each is small).
- **F3:** pooled AUC(llm_engine) − AUC(resample) > 0.
- **F4:** pooled AUC(llm_only) < 0.5 (upper bound below 0.5).

## Interpretation fixed in advance
- F1 confirmed: the certifier's effect generalises to events no model could have memorised; with TreeHacks (5/5 generations)
  this would be the first result that the engine improves an LLM's hackathon ideas on genuinely unseen events.
- F1 not confirmed: the TreeHacks effect may be event-specific or partly contamination-driven.
- Closeness to winners is not the same as winning; prizes are mostly sponsor tracks.

## Idea files (frozen after generation, before scoring)
- `results/fresh/cal-hacks-13/llm_only_g1.json` sha256 `77a5e24afb7e45fcb6c2e9164c29336829f78015530ce2f0192b4ca931dea828`
- `results/fresh/cal-hacks-13/llm_only_g2.json` sha256 `08abe8a1bdaf454f3b2627206d9ae4eae83de9bfb3f715fcdf5cbf9f2708da41`
- `results/fresh/cal-hacks-13/llm_only_g3.json` sha256 `653193bdabdeb819c299be4a5db6b03cfb8de01a8263af691b46b1009e434699`
- `results/fresh/cal-hacks-13/llm_engine_g1.json` sha256 `84effbf43ccf0449f89e4732e76e3ecf43dca52f2d82b035c838fb90c319b235`
- `results/fresh/cal-hacks-13/llm_engine_g2.json` sha256 `cb8b0fa76b974a8cc851684e184e0457b8e409f1ce25a549eaf1b292ad769944`
- `results/fresh/cal-hacks-13/llm_engine_g3.json` sha256 `c9236f780f78983a83474873bf167c6634aa3f88f0d2b791ceb43654073b936e`
- `results/fresh/hackgt-13/llm_only_g1.json` sha256 `e824f677d48401f4694b833125a075379d9edba38e012f0e38112e279b4e1869`
- `results/fresh/hackgt-13/llm_only_g2.json` sha256 `a46227679a7014f2fe489270f3a354d952ea96007f691f549b90b6ab5d7912d5`
- `results/fresh/hackgt-13/llm_only_g3.json` sha256 `8c81fbf3ec15fe40fecea955eacc8b08e745cc8e6cf2a106579c367d58074135`
- `results/fresh/hackgt-13/llm_engine_g1.json` sha256 `ec8de9669159f1403e113f4ac7af568433527b859a1fb0d665bf1efe0cd60779`
- `results/fresh/hackgt-13/llm_engine_g2.json` sha256 `03bf92d95e0ad8894762838002e246277e7c3a2a7194c3aa47e6c6a3f0a35e01`
- `results/fresh/hackgt-13/llm_engine_g3.json` sha256 `9e054a7c15944940683ca148f9b27193df63a1981cccbc0817d19b19f6f0ba37`
- `results/fresh/cal-hacks-13/resample.json` sha256 `e0c6079e46f630217163454f615808d46b164d5fbad7ef825b7dcbc99573619a`
- `results/fresh/hackgt-13/resample.json` sha256 `c449e11f374bb093bdf9e6412c13719c2aa6ea1ae27fe7c555bee2e8d04b76da`

## Result (one run, 2026-11-30; `results/fresh/fresh_result.json`)
| event | LLM only (g1, g2, g3) | LLM + certifier (g1, g2, g3) | past winners | difference [95% CI] |
|---|---|---|---|---|
| Cal Hacks 13.0 (651 / 92) | 0.536, 0.486, 0.498 | 0.553, 0.505, 0.526 | 0.565 | +0.021 [−0.041, 0.086] |
| HackGT 13 (268 / 31) | 0.423, 0.386, 0.346 | 0.493, 0.482, 0.428 | 0.443 | +0.083 [−0.026, 0.187] |

- **F1 NOT CONFIRMED:** pooled difference **+0.052 [−0.012, 0.112]**. The direction held in 6/6 paired generations
  (+0.016 to +0.096), but the effect is smaller than on TreeHacks (+0.082) and the CI includes 0.
- **F3 not confirmed:** certifier ideas ≈ last year's winners (−0.006 [−0.078, 0.068]); on Cal Hacks, copying Cal Hacks 12
  winners scored highest (0.565).
- **F4 not confirmed (borderline):** LLM-only 0.446 [0.395, 0.502].
- Reading: on events no model could have memorised, the certifier still nudges the same LLM toward winners in every generation,
  but the effect is too small to separate from project-sampling noise with ~920 projects. The TreeHacks estimate was probably
  inflated (dev-to-fresh shrinkage again: 0.082 → 0.052).
