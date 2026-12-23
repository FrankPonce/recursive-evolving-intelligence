# PREREG EXT-2: canonical REI (checkpoint 14) against qwen3:4b on fresh, independently written tasks

Frozen 2026-12-07, before any system has run on the material below. Design and history: docs/INVENTION_ENGINE.md 69
to 69.14; research/ext2_material.md.

## Material
- **What it is.** `data/ext2/evaluation`: the 120 evaluation tasks of EXT-2 round 2.
  - Written by Kimi (`kimi-k3-1-pro`) in four isolated calls from `research/ext2_task_prompt.md`.
  - Drop rules applied mechanically (none dropped); 8 visible and 24 hidden cases per task.
  - Hashes are in `results/ext2-material/round2/hashes.json`, verified before reading on each machine.
- **Untouched.** Nobody has run any system on these 120 tasks. Only their hashes were checked, and their families and
  reference sizes extracted statically from the source modules (`examples/ext2_meta.py`; nothing executed).
- **Gate history (disclosed).**
  - Rounds 1 and 2 failed the declared headroom gate: plain search solved 1/24 and 2/24 on calibration.
  - The gate was amended after the second failure (69.7). Validity decides use; headroom is not a condition. Round 3
    was not generated.
  - Round 1 became development material: REI-best was developed on it.
- **Metadata** (`results/ext2-material/round2/meta.json`, committed with this file).
  - Family: 8 families of 13 to 18 tasks each.
  - Complexity tier: tertiles of the reference implementation's AST size, helpers included; cuts at 28 and 50 nodes;
    40 tasks per tier.

## Systems
**REI (primary): the canonical lineage at checkpoint 14** (`lineage/rei/checkpoints/0014-9d40cc196b912900.json`).
- She is taught `rei-best-d-v1` (69.14) and forked per run, with no change to the lineage.
- Runner: `examples/rei_best_dev.py` arm `BESTD-v2`.
  - Plan: macfac-v1 0.25, conceptgraph-v1 0.15, decompose-v1 0.60; first fit wins.
  - Language v2 with `d_nsort`.
  - Taught memories preloaded as in COMP-1: the G3 corpus, cs_v0 and math_v1.
- **In-stream memory on (Frank: "allow").** Programs she finds for earlier evaluation tasks (sorted ID order) are
  remembered on the fork and may be recalled later in the run.
- 20 s wall per task, one process per arm, on a dedicated Verda CPU-TURIN.16V.64G on-demand machine; profile
  `accelerated`.

**REI variants, same run and machine** (reported, not primary):
- `BESTDNM-v2`: the same, with no in-stream memory;
- `DEC-v2`: decompose-v1 alone;
- `ST-v2`: scheduled-best;
- `P`: plain forward search.

**qwen3:4b.**
- Model digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`; run stops on mismatch.
- The EXT-1 protocol (`research/ext1_baselines.md`) unchanged, via `examples/ext2_llm_baseline.py`:
  - same prompt;
  - temperature 0, seed 5804;
  - up to 3 attempts with feedback on visible failures;
  - AST-whitelisted code in a separate process.
- Verda RTX A6000 on-demand, Ollama, 8 parallel requests (`tools/ollama_job.sh ... examples/ext2_llm_baseline.py`).

**Scoring, all systems.** A task is solved when the returned program reproduces all 24 hidden cases (and the visible
ones). A visible-only fit counts as unsolved and is reported.

## Readings (exact two-sided McNemar on the same 120 tasks)
- **R1 (primary): REI against qwen3:4b.** Solve counts, both, REI-only, Qwen-only, union, and the p-value. No
  direction is predicted. EXT-1 had Qwen ahead, 98 to 61.
- **R2: REI against plain search P.** Supported if REI's gains exceed its losses and p < 0.05.
- **R3: in-stream memory**, `BESTD-v2` against `BESTDNM-v2`. Descriptive.
- **R4:** solves by family and by tier, for REI, its variants and Qwen.
- **R5: reliability.**
  - Visible-only fits per system.
  - For REI, the evidence guard as a confidence flag: `exnihilo.evidence.accept(visible cases, examined = 20 × 12,000
    = 240,000)`, margin 4. Wrong answers are reported separately among flagged-confident and other answers.
  - Nothing is withheld; the flag does not change R1 or R2.
- **Costs** (reported, not matched): REI CPU seconds; Qwen GPU wall time, tokens and attempts.

## Limits stated in advance
- **Compute is not matched:** a 20 s CPU budget against a 4B model on a GPU with 3 attempts and feedback.
- **One run, one material.**
- **The material is development-adjacent.** Round 1 (same author, prompt family, families) shaped REI-best.
  Round 2's tasks are new, but their distribution is not independent of what REI-best was tuned on. The same holds
  for Qwen only in the sense of its general training.
- **Qwen may know these classic functions from training.**
- **Engineered, not developed.** REI's tools at checkpoint 14 were engineered (taught) by Claude. A result here is
  about the current system's competence, not about autonomous development.

## Pins
Code is the commit that adds this file. sha256 values for the runners, the lineage checkpoint, the material manifest
and the metadata are in `results/ext2-2026-12-07/pins.json`.
