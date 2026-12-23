# Experiment scripts (index by track; results in docs/RESULTS.md, status in docs/STATUS.md)

Every script is standard-library Python and prints how to run it in its docstring. Scripts are kept unchanged after
their results are recorded (reproducibility); improvements go into the core package (`exnihilo/`).

**Genesis: learning and knowledge (pillar I)**
`dreamcoder_lite.py` (wake/abstraction/grammar, `--bidir`, `--laws base`) · `loop_control.py` (shared-checkpoint causal
control) · `ca2_diag.py` + `ca2_pool.py` (knowledge quality × task structure) · `ca2_confirm.py` (sealed confirmation,
PREREG_CA2) · `ca1.py` (access control on list_functions) · `seed_eval.py`, `discovered_seed.py`, `validate_h28_family.py`
(H28) · `lifelong_pilot.py`, `libenum_pilot.py` (memory, library learning) · `list_functions_reach.py` (substrate
coverage) · `enumerate_baseline.py`, `baseline_compare.py` (strong baseline) · `prune_pilot.py` (pruning audit)

**Genesis–Cosmos interaction** `imagination_queries.py` (experiment C: discriminating experiments)

**Cosmos: discovery (pillar II)**
`hidden_deps.py` (HD1, retrospective objectives, CA1 access policies) · `heaps.py` (E2) · `confirm.py`, `confirm_panel.py`,
`check_panel.py`, `confirm_dc.py`, `sealed_panel_dc.py` (E1 and delayed credit) · `confirm_substrate.py`,
`substrate_experiment.py`, `lower_substrate.py`, `lower_substrate_v2.py` (E5–E7) · `instrument_pilot.py`,
`physics_pilot.py`, `market_pilot.py`, `pilots.py` · `ablation.py`, `long_ablation.py`, `compare.py` · `cosmos_demo.py`

**Applications and ideas (pillar V / product)**
`idea_judge.py`, `idea_generator.py`, `idea_certify.py`, `imagine.py`, `imagine_backtest.py`, `situations_backtest.py`,
`treehacks_test.py`, `treehacks_replicate.py`, `fresh_test.py`, `tunnel_vision.py`, `devpost_baselines.py` ·
`domain_demo.py` · `agent_bridge.py`, `mock_agent.py`

**Validation** `external_eval.py` (+ REPLICATION.md) · `validate_family.py`

**Aliases** `libenum.py` → `exnihilo/search.py`, `substrates.py` → `exnihilo/substrates.py` (moved 2026-12-01).
