# EXT-3 development pilot: Qwen3.5-2B (RESULT, 2026-12-20; DEVELOPMENT ESTIMATES ONLY)

**Run:**
- Launched by the main session on Verda: script `experiments/EXT-3/verda_llm_pilot.sh` at commit `2564b52`; 22.3 min
  total; all steps OK.
- **Hardware:** 1× NVIDIA RTX 6000 Ada (48 GB, driver 580.196.07); host CPU AMD EPYC 7443; Ubuntu 24.04.5.
- **Software:** vLLM 0.19.1 (torch 2.10.0+cu128), `--language-model-only`, BF16; `Qwen/Qwen3.5-2B` at `15852e8c`
  (safetensors sha256 `aa33250c…`, verified).
- **Load test:** reply `'OK'` (2 tokens). **Smoke:** 3/3 hidden passes.
- **Raw outputs (outside git):** `D:\Repos\rei-build\ext3-llm\out\ext3\` (env.txt, logs, JSON). The harness JSONs (ids,
  tokens, latency, verdicts; no response text) are copied to `results/verda/`.
- **Data handling:** results were read with `python -I`; nothing in them was executed.

**Items:**
- the same 77 native development tasks as REI's pilot (`PILOT_RESULT.md`);
- 72 have hidden cases (61 list_functions, 10 MBPP+, 1 HumanEval+); the 5 LCB tasks have public tests only and are
  not scored.

**Protocol:**
- Track 1, example-only prompt (the model sees exactly REI's visible cases);
- `visible-3` (up to 3 attempts, with visible-case feedback);
- card sampling per mode; `max_tokens` 4,096 (thinking off) and 16,384 (thinking on);
- 16 and 24 concurrent requests;
- code scored only in the isolated sandbox.

## 1. Accuracy on a matched denominator (72 hidden-scored tasks)

| source (dev) | n | Qwen3.5-2B, thinking off | Qwen3.5-2B, thinking on | REI, 2 reference s | REI, 10 reference s |
|---|---|---|---|---|---|
| list_functions | 61 | 5 (8.2 %) | 14 (23.0 %) | 11 (18.0 %) | 17 (27.9 %) |
| MBPP+ (examples only) | 10 | 1 | 3 | 3 | 3 |
| HumanEval+ (examples only) | 1 | 0 | 0 | 0 | 0 |
| **all scored** | **72** | **6 (8.3 %)** | **17 (23.6 %)** | **14 (19.4 %)** | **20 (27.8 %)** |

**Paired, against REI at 10 s:**

| comparison | both solve | REI only | model only |
|---|---|---|---|
| thinking off | 3 | 17 | 3 |
| thinking on | 8 | 12 | 9 |

- The overlap is small: REI and thinking-on Qwen solve largely different tasks.
- The union of REI-10s and either Qwen mode solves 29/72.
- With 72 items and 21 discordant pairs (thinking on), none of these differences is distinguishable from noise. The
  comparison is decided on the fresh set, not here.

**Visible-case fits** (the model checks its own code against the visible cases under `visible-3`):
- thinking off: 7, of which 6 pass hidden;
- thinking on: 19, of which 17 pass hidden.

## 2. Truncation analysis

| mode | calls | truncated (`finish_reason == length`) | truncated by attempt 1 / 2 / 3 | tasks with ≥ 1 truncated call | median / p90 completion tokens of untruncated calls | final code fails to load |
|---|---|---|---|---|---|---|
| off (4,096) | 231 | **76 (33 %)** | 15 / 31 / 30 | 49 | 198 / 2,706 | 45 tasks |
| on (16,384) | 204 | 17 (8 %); all 17 never closed `</think>` (no answer) | 9 / 5 / 3 | 14 | 1,235 / 3,641 | 5 tasks |
| off, 10-task latency subset | 29 | 2 | 1 / 1 / 0 | 2 | 171 / 2,908 | 1 task |

**Reading:**
- In thinking-off mode, most calls are short: the median is 198 tokens.
- Truncation concentrates in retries: 61 of the 76 truncated calls come after visible-case feedback, and 63 of them
  are on list_functions.
- **The 45 final load errors are mostly syntax errors:**
  - invalid syntax 20;
  - unterminated string 12;
  - unexpected indent 4;
  - unterminated triple-quoted string 3.
- That pattern fits outputs cut off before the closing code fence, so the extractor fell back to raw text.
- **Unknown:** whether those long outputs were loops or prose reasoning in non-thinking mode. The pilot harness kept
  only a hash of each response, not the text.
- **Logging fix (this commit):** `--save-responses FILE` writes raw responses to a file outside git. The next run
  should use it.
- **Prompt growth:** the multi-turn history carried truncated 4k-token answers forward. Prompt tokens in thinking-off
  mode (420k) are 3.3× those of thinking-on mode (129k).
- **Thinking on** at 16,384 tokens: 17 unclosed thoughts in 204 calls (8 %), 9 of them on the first attempt.

## 3. Cost per solved task (GPU)

- **Energy method:** whole-GPU energy from `nvidia-smi power.draw` sampled every 1 s and integrated.
- **Idle baseline:** 34.9 W, the mean of 31 samples with the server loaded and no requests. Net = measured − 34.9 W ×
  duration.
- **Concurrency caveat:** concurrent runs share the GPU across requests. Per-task figures are run totals divided by
  solved tasks, which favors batching.
- **GPU memory:** the 42 GB peak is vLLM's preallocation (`--gpu-memory-utilization 0.85`; 35.5 GiB KV cache), not
  the model's need. BF16 weights are about 4.5 GB.

| run | wall | completion tokens | net GPU energy | solved | tokens / solve | wall / solve | net energy / solve |
|---|---|---|---|---|---|---|---|
| thinking off, 16 concurrent | 261.6 s | 423,894 | 65.3 kJ | 6 | 70.6k | 43.6 s | 10.9 kJ |
| thinking on, 24 concurrent | 363.4 s | 673,808 | 92.3 kJ | 17 | 39.6k | 21.4 s | 5.4 kJ |
| thinking off, 10 tasks, 1 at a time (uncontended) | 144.8 s | 26,612 | 37.7 kJ | 2 | 13.3k | 72.4 s | 18.9 kJ |

**Per-call latency:**

| run | median | p90 |
|---|---|---|
| uncontended, thinking off | 1.16 s | 19.8 s |
| under 16-way concurrency, thinking off | 7.0 s | 35.5 s |
| under 24-way concurrency, thinking on | 12.6 s | 117.1 s |

Mean GPU power during the runs was 285-296 W, against a 34.9 W idle draw.

## 4. REI on the same items, for orientation only (hardware mismatch)

**Setup:**
- One process on the development laptop (13th Gen Intel Core i5-13500HX; Windows; not pinned; other load present);
- Python reference path, accounting v6;
- 10 reference s per task (`PILOT_RESULT.md`).

| | REI 10 s | REI 2 s |
|---|---|---|
| wall, 77 tasks | 211.1 s | 59.6 s |
| solved (of 72 scored) | 20 | 14 |
| wall / solve | 10.6 s | 4.3 s |
| peak RSS | 69 MB | 47 MB |
| energy | **not measured** (no RAPL / powercap access on Windows) | not measured |

**Not comparable as measured:**
- REI ran on a laptop CPU in one process; the model ran on a 300 W datacenter GPU with batching.
- The numbers above are on different hardware and must not be read as an efficiency comparison.
- Equal-wall-clock and equal-resource comparisons belong to the separate track (design section 6). That track needs
  REI on Verda (native2, pinned, with RAPL where the VM exposes it) and the model on matched resources, including the
  phase-2 CPU arm.
- REI's internal v7 work accounting is a separate axis and is not used in this comparison.

## 5. What to change before the next run (development decisions, not result-driven tuning)

1. **Keep raw responses** (`--save-responses`, outside git) to settle the loop-versus-prose question for
   thinking-off truncation.
2. **Drop truncated text from retry history.** Send "(your previous answer was cut off; reply with a shorter
   solution)" instead, so prompts do not grow by 4k tokens per retry. This is a protocol change and needs freezing
   before any evaluation run.
3. **Token caps:** consider 8,192 for thinking off and the card's 32,768 for thinking on in the preregistration.
4. **Score LCB:** add its private tests with a safe decoder (JSON only; pickle refused) or drop LCB from scored tracks.

No claims beyond development. The headline comparison waits for the fresh custodian set.
