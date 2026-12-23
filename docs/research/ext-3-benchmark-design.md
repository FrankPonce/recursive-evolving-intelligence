# EXT-3: external algorithmic reasoning and programming benchmark, REI vs small language models (DESIGN, 2026-12-20)

**Status: design, compatibility audit and development pilot only. Nothing held out has been read or run. No model
weights have been downloaded; no cloud machine has been launched.** Requested by the owner (relayed from the advisor,
Astra) through the coordinating session.

**Companion documents:**
- the paper session's proposal (branch `claude/paper-docs-f3b1a2`, `docs/research/external-benchmark-proposal.md`);
  this design adopts its list-functions protocol, custody rules and canary disclosure, and does not duplicate them;
- the benchmarks section of `docs/research/lit-review-development.md` on the same branch.

**Deliverables on this branch (`claude/ext3-benchmark-11088f`):**
- this document;
- `experiments/EXT-3/compat_audit.py` and its RESULT;
- `rei/to_python.py` and `experiments/EXT-3/TO_PYTHON_RESULT.md`;
- the pilot: `experiments/EXT-3/pilot_rei.py`, `llm_harness.py`, `sandbox.py` and `PILOT_RESULT.md`.

Facts marked *(verified 2026-12-20)* were read from the primary source that day, as cited. Anything not verified is
marked **unverified**.

## 1. Question and ground rules

**Question.** On identical, independently authored algorithmic tasks, how does the EXISTING REI core compare with small
language models in:
- accuracy;
- cost (latency, memory, energy, cumulative compute);
- learning efficiency?

And how much of each standard benchmark can REI represent at all?

**Ground rules:**
1. **Existing core first.** REI runs exactly as on `main` (default `Rei()`: fork of checkpoint 14, BESTD plan, named
   library), with no language extension. LANG-2b I1 is not merged and is not part of phase 1. A later arm "REI + I1"
   needs its own preregistered amendment.
2. **No language model inside REI.** The language model is only an external baseline. The REI-to-Python compiler
   (`rei/to_python.py`) translates a program REI already found. It searches nothing and calls nothing.
3. **Coverage is reported, never hidden.** Every benchmark is scored on the FULL set, where a task REI cannot represent
   counts as a failure, and on the compatible subset. The audit reports the reasons for every unsupported task.
4. **Preregister before any held-out evaluation.** Sealed REI families are untouched: no EXT-3 step reads CTX-2,
   C2-SEALED, G0-G11, H0-H5 or anything under `D:\automata-eval\`.
5. **Compute discipline.** Model downloads and cloud machines are approved and launched by the main session only,
   within the $50/day cap. The laptop runs short smokes only (at most 2 processes).

## 2. Systems

### 2.1 REI (existing core)

- **Configuration:** `Rei()` defaults (`rei/solver.py`); one `exam()` per task (learning off) in Tracks 1-3; learning
  on in Track 4 (`learn` + `consolidate`).
- **Backend:**
  - confirmatory: native2 (`solver.REIBEST_NATIVE`, `native_exec.EXTENDED_HIGHER`, `BIDIR_ENUMERATOR`,
    `NATIVE_EXEC`, `MEMO_CONCEPTS`); Gate 0 showed it identical to Python at equal work and 2.4× faster in wall time;
  - the pilot: the Python reference path (no build needed).
- **Budget:** a strict work allowance per task in reference seconds (accounting v6, rates `rome-7b12-2`). Primary
  10 s; curve points 0.5, 2, 10 and 50 s.
- **Answer:** the first program that fits the visible cases. It is compiled to Python and scored on the hidden cases
  in the same sandbox as model code.

### 2.2 Language models

| model | role | params (safetensors total) | weights created | license | knowledge cutoff | source |
|---|---|---|---|---|---|---|
| Qwen3.5-2B (post-trained) | **primary** | 2,274,069,824 (incl. vision encoder) | 2026-02-28 | Apache-2.0 | **not published** | HF `Qwen/Qwen3.5-2B`, sha `15852e8c…` (verified 2026-12-20) |
| Qwen3.5-0.8B | smaller control | 873,438,784 | 2026-02-28 | Apache-2.0 | not published | HF `Qwen/Qwen3.5-0.8B`, sha `2fc06364…` (verified) |
| Qwen3.5-4B | larger control | 4,659,865,088 | 2026-02-27 | Apache-2.0 | not published | HF `Qwen/Qwen3.5-4B`, sha `851bf6e8…` (verified) |
| Qwen3.5-9B | larger control (optional) | 9,653,104,368 | 2026-02-27 | Apache-2.0 | not published | HF `Qwen/Qwen3.5-9B`, sha `c2022362…` (verified) |

**Model card facts for Qwen3.5-2B** (read 2026-12-20):
- a causal language model with a vision encoder;
- 24 layers in a hybrid layout of Gated DeltaNet and Gated Attention blocks;
- native context of 262,144 tokens;
- non-thinking by default; thinking is switched with `enable_thinking` (`chat_template_kwargs`), and the `/think` and
  `/nothink` soft switches are not supported;
- recommended sampling, text tasks:
  - thinking: temperature 1.0, top_p 0.95, top_k 20, presence_penalty 1.5;
  - non-thinking: temperature 1.0, top_p 1.0, top_k 20, presence_penalty 2.0;
  - thinking for "precise coding": temperature 0.6, top_p 0.95, top_k 20, presence_penalty 0;
- a warning that the 2B model in thinking mode "is more prone to entering thinking loops".

**Knowledge cutoff.** The card gives no cutoff, and a web search found no official one. The only date we can use is the
open-weights release, February 2026. **Every public benchmark below predates it and is treated as potentially seen in
training.**

**Continuity arm (optional).** `qwen3:4b` through Ollama, the model of the imported EXT-2 comparison (31.7 % REI vs
44.2 % qwen3:4b on 120 language-model-authored tasks). It links this study to the earlier one.

## 3. The four tracks

| track | what both systems receive | sources (pinned) | REI's role |
|---|---|---|---|
| **T1** identical example-based induction | exactly the same visible input/output examples; nothing else | BIG-bench `list_functions`; MBPP+ / HumanEval+ items of the native tier, presented as examples only; FRESH-T1 | full participant |
| **T2** standard natural-language programming | model: benchmark prompt + the visible tests; REI: the visible tests only (it cannot read language) | MBPP+, HumanEval+ | participates on what it can represent; the asymmetry is declared |
| **T3** competitive algorithmic reasoning | model: problem statement + public tests; REI: public tests where representable | LiveCodeBench release_v6 slice; FRESH-T3 | expected near-zero coverage; reported as such |
| **T4** continual acquisition and learning efficiency | a stream of example-based tasks in fixed order; each system may keep what it learns | FRESH-T4 families (custodian-authored); development families for the pilot | REI learns (library, memory); the model keeps a growing store of its own verified solutions in context |

### 3.1 Sources, licenses, versions, contamination

| source | items | version / pin | license | released | vs Qwen3.5 (Feb 2026) | notes |
|---|---|---|---|---|---|---|
| BIG-bench `list_functions` (Rule 2020; Srivastava et al., arXiv 2206.04615) | 250 sub-tasks `c001`-`c250` | google/BIG-bench commit `ead52988` (last change to the folder 2023-02-03) | Apache-2.0 (repo; verified) | 2021-2022 | **before**; carries the BIG-bench canary | the paper proposal's Track-1 choice; `c001` and the README's worked examples go to development only (paper session decision, 2026-12-20) |
| MBPP+ (EvalPlus; Liu et al., NeurIPS 2023, arXiv 2305.01210) on MBPP (Austin et al., arXiv 2108.07732) | 378 | HF `evalplus/mbppplus` sha `b2d74c91` (2024-04-17; the v0.2.0 content of the official release) | EvalPlus Apache-2.0; MBPP CC-BY-4.0 (verified) | 2021 / 2023 | **before** | `test` holds `inputs` (base first, then plus) and `results` as literals, parsed with `ast.literal_eval`; nothing shipped is executed |
| HumanEval+ (EvalPlus) on HumanEval (Chen et al., arXiv 2107.03374) | 164 | HF `evalplus/humanevalplus` sha `d32357cf` (2024-05-01) | Apache-2.0 (dataset card); HumanEval MIT (verified) | 2021 / 2023 | **before** | as MBPP+ |
| LiveCodeBench (Jain et al., arXiv 2403.07974) | release_v6: 1,055 problems May 2023-Apr 2025; the v6 slice (`test6.jsonl`) has 175 (Feb-Apr 2025) | HF `livecodebench/code_generation_lite` sha `0fe84c39` (2025-06-05); repo last pushed 2025-07-16, no release after v6 | code MIT; dataset card says only "cc"; statements are the platforms' (LeetCode, AtCoder, Codeforces) | 2023-2025 | **before** (newest slice ends ~10 months before the weights) | private tests are pickled: never unpickled (untrusted pickle executes code); classify from public tests |
| PSB2 (Helmuth and Kelly, arXiv 2106.06086) | 25 | Zenodo 5084812 | MIT (per the paper proposal) | 2021 | before | candidate for a later string-extension arm; not phase 1 |
| **FRESH-T1 / FRESH-T3 / FRESH-T4** | 60 / 30 / 8 families × 6 | authored after 2026-12-20, sealed by hash | project-owned | Dec 2026 | **after** | the only contamination-controlled evidence (section 7) |

**Contamination statement:**
- Every public item predates the model and may be in its training data.
- The BIG-bench canary asks that the data never appear in training corpora; that does not prove absence.
- The implementer (Claude) may also have seen these public items in its own training.
- The paper session read the `list_functions` README and `c001`; those items are development only.
- **The headline comparison therefore rests on the FRESH sets.** Public benchmarks give coverage, comparability with the
  literature, and a contamination contrast: the gap between public and fresh accuracy, per system.
- **Contamination probe (declared, run once per model):**
  - for each public item in the evaluation split, the model gets the first half of the official prompt (or test
    file) and continues greedily;
  - the item is flagged if the continuation reproduces at least 50 % of the remaining tokens verbatim (longest common
    substring over the reference continuation);
  - flagged rates are reported per benchmark. Scores are never filtered by the flag; it is descriptive.

## 4. Compatibility audit (phase 1, existing core)

**Representable format, read from the code:**
- `cosmos.execute(p, x, {})` takes ONE JSON value. Kinds: number, text, list, record, bool, null.
- Bounds: |v| ≤ 1e12, ≤ 256 items, nesting depth ≤ 8, ≤ 64 KiB serialized.
- Every REI component builds `{'cases': [{'input', 'output'}]}`.
- REI's operators and search were built for flat lists of numbers: language-v2 bodies receive flat number lists;
  `h_map` and `h_filter` bodies take numbers. Text and record operators exist in the base kernel, but no REI component
  was developed or validated on them.

**Tiers** (`experiments/EXT-3/compat_audit.py`):

| tier | definition | phase 1 |
|---|---|---|
| `native` | one argument, a flat integer list; output an integer list, an integer or a bool; inside the bounds | evaluated |
| `kernel-scalar` | one integer argument, same outputs | evaluated; reported separately (never used in REI's development) |
| `packable` | several integer or integer-list arguments | not evaluated: needs a declared encoding (an extension) |
| `unsupported` | anything else; reasons by priority | counted as failures in full-benchmark scores |

The reasons, in priority order:
1. no parseable tests;
2. stdin/stdout text I/O;
3. zero arguments;
4. string, float, none, dict, set or tuple data;
5. a bool argument;
6. a list of bools;
7. nested lists;
8. a mixed-type list;
9. a value beyond the kernel's bounds;
10. other;
11. multiple non-integer arguments.

**Results** (`experiments/EXT-3/COMPAT_RESULT.md`, counts by benchmark, split, tier and reason). Native tier:
- list_functions: 250/250;
- MBPP+: 27/378 (7.1 %);
- HumanEval+: 14/164 (8.5 %);
- LiveCodeBench v6: 10/175 (5.7 %; every AtCoder problem uses stdin).

Strings, floats, EvalPlus's bool-as-int inputs, tuples and multi-argument signatures dominate the unsupported tasks.

## 5. Language-model protocol

**Runtime:**
1. **GPU (primary):** vLLM **0.19.1**, official BF16 safetensors with no quantization, on one Verda GPU.
   - Qwen3.5 has been supported since v0.17.0. 0.19.1 is the last PyPI wheel built for CUDA 12; v0.20.0 moved to
     CUDA 13.
   - Text-only (`--language-model-only`) when available.
   - The safetensors SHA-256 is checked against the Hugging Face LFS record.
   - Script: `experiments/EXT-3/verda_llm_pilot.sh`.
2. **CPU (secondary, cost comparison on REI's hardware):** llama.cpp `llama-server` on the same Verda CPU type as
   REI's runs (AMD EPYC 7B12), with a GGUF converted by us from the official safetensors. llama.cpp's
   `convert_hf_to_gguf.py` gives BF16, and `llama-quantize` gives Q8_0, with every hash recorded. No third-party
   re-quantization is used (main-session rule, 2026-12-20: official Qwen weights only).
   - **Quantization:** 8-bit (Q8_0), documented as a deviation from BF16. A BF16 GGUF CPU run is the fallback if the
     conversion's Q8_0 accuracy differs from vLLM BF16 on development items.
   - The CPU arm answers "what does the model cost on REI's hardware"; accuracy claims use the GPU BF16 arm.

**Generation settings:**
- **Thinking:**
  - `off`: card non-thinking settings; `max_tokens` 4,096;
  - `on`: card thinking settings; `max_tokens` 16,384;
  - truncation (`finish_reason == length`) is recorded and counts as a failure;
  - a precise-coding variant (temperature 0.6) is one preregistered secondary arm, not a tuning knob.
- **Seeds:** fixed per (task, attempt) from SHA-256 of (base seed, task id, attempt), base 20261220. Determinism
  across GPU kernels is not guaranteed by vLLM; the seed and the response hash are logged.
- **Samples:**
  - primary: 1 sample per attempt;
  - secondary: pass@5 at the card temperature (unbiased estimator from n = 5).
- **Retry and execution policies** (each a separate arm):
  - `none`: one attempt;
  - `visible-3`: up to 3 attempts, each run on the VISIBLE examples in the sandbox, with the first failing example
    fed back. This is the analogue of REI checking candidates against the visible cases.
  - No hidden-test feedback, ever. No tool-calling agent in phase 1.
- **Prompts:** frozen in `experiments/EXT-3/llm_harness.py` (SHA-256 recorded at the freeze):
  - T1: examples only, write `f(xs)`;
  - T2: the benchmark prompt plus the same visible tests REI sees;
  - T3: the statement plus public tests.
  - The `predict` mode (direct output prediction from the hidden inputs) gives the model more information than REI. It
    is secondary and reported apart.

**Execution and isolation** (`experiments/EXT-3/sandbox.py`), identical for model code and REI's compiled code:
- a fresh `python -I -S` process in an empty temporary directory, with a timeout;
- on Linux: rlimits (address space 1 GiB, CPU, files, file size, no core) and `unshare -rn` (no network) when
  available;
- each test result is a JSON line; scoring is JSON equality with sorted keys.

## 6. Metrics and fairness

**Accuracy:**
- **Primary measure:** hidden-valid solve rate, where every hidden case must pass.
- Reported on the full benchmark and on the compatible subset, with Wilson 95 % intervals.
- Paired comparisons on identical items use an exact McNemar test.

**Matched information:**
- In T1 both systems see identical visible examples, and both may check against them: REI by construction, the model
  under `visible-3`.
- In T2 and T3 the model has strictly more information (the natural-language statement). The comparison is labeled
  "REI without language vs model with language" and is not called matched.

**Compute, on separate axes** (no single exchange rate is claimed):
- **REI:** work units (deterministic, integer), reference seconds, real wall and CPU seconds on declared hardware.
- **Model:** prompt and completion tokens (thinking included), attempts, wall seconds, GPU-seconds (or CPU-seconds for
  llama.cpp), and an estimated forward-pass FLOP count of 2 × N_params × tokens.
- **Common axes:** wall time per task and energy per task on declared hardware.
- **Curves, not points:**
  - REI's solve rate against its work allowance (0.5, 2, 10, 50 reference s);
  - the model's solve rate against its token budget (1k, 4k, 16k) and attempts (1, 3).
  - On wall-time and energy axes the curves are compared directly.
- **Lifecycle costs** (REI's earlier learning; the model's pretraining) are listed separately and never folded into
  per-task cost.

**Peak memory:**
- REI: process peak resident set (`psutil` peak working set on Windows, `ru_maxrss` on Linux).
- Model: process RSS plus GPU memory (`nvidia-smi --query-gpu=memory.used` sampled every 0.5 s; peak).

**Energy:**
- CPU: package energy from RAPL / powercap (`/sys/class/powercap/*/energy_uj`) where the VM exposes it.
- GPU: `nvidia-smi --query-gpu=power.draw` sampled every 0.5 s and integrated, or NVML total energy where supported.
- Otherwise "not available" (the laptop pilot). Idle baselines are measured and subtracted, and the method is recorded
  per run.

**Cumulative compute and learning efficiency (T4):**
- solves against cumulative compute over the stream;
- the area under the learning curve (solve rate over stream position);
- solves gained per unit of compute spent on learning (REI: consolidation and memory; model: longer prompts from its
  solution store);
- transfer: the first-attempt solve rate on new families after k earlier families;
- retention: a re-test of earlier items at the end of the stream.

## 7. Held-out and fresh-problem plan

**Public benchmarks (custody):**
- The owner, or a script the owner runs, downloads the pinned files into `D:\Repos\rei-build\ext3-data\` (outside git)
  and records SHA-256.
- **Split:** a salted hash `SHA-256("EXT3-dev-v1|bench|task_id")`. The lowest 20 % is development; the rest is
  evaluation.
  - `list_functions` follows the paper proposal instead: 50 development tasks (the 50 lowest hashes, plus forced-dev
    items: `c001` and the README's worked examples) and 200 evaluation tasks.
- The implementer reads development items and aggregate evaluation counts only. `compat_audit.py` writes per-item rows
  for the development split only.

**Fresh problems** (the contamination-controlled sets):
- **Authors:** a separate Sonnet subagent, the custodian, started by the main session with the brief in
  `experiments/EXT-3/CUSTODIAN_BRIEF.md` (draft) written by the
  implementer. The implementer never reads the problems, their tests or their per-item results.
- **Location:** `D:\automata-eval\ext3\` (custodian area, never opened by implementers), with SHA-256 recorded in the
  plan.
- **Sets:**
  - **FRESH-T1:** 60 example-based integer-list problems in REI's format: 8 visible and 24 hidden cases each, a
    reference Python solution, and a difficulty tag. Its brief forbids copying known benchmark functions.
  - **FRESH-T3:** 30 LeetCode-style problems: a natural-language statement, a function signature, 3 public and ≥ 20
    hidden tests, and a reference solution. Mixed types are allowed, so coverage is part of the result.
  - **FRESH-T4:** 8 families of 6 related integer-list tasks, ordered easy to hard, for the continual track.
- **Validation:**
  - a script checks that each reference solution passes its own tests, that the cases are deterministic, and that the
    REI-format bounds hold;
  - a second subagent (validator) checks that statements match tests, reporting aggregate validity only;
  - invalid items are fixed by the custodian before the freeze, never after.
- **Bias statement:** the authors share the implementer's vendor (Anthropic) and differ from the models under test
  (Alibaba). Same-vendor authorship of the problems may favor neither system, or either; this is stated, as in A1-1.
  The paper proposal's preference for a third-vendor author can be met by adding a second fresh set later.

## 7b. Phase 2: multi-argument packing (approved by Astra 2026-12-20)

- **Encoding:** `rei/packing.py` (`args-v1`): a reversible, boundary- and type-preserving packing of integer and
  integer-list arguments into one kernel value. No operator and no engine change.
- **Representable after Phase 2:**
  - MBPP+ 13.5 % (was 7.9 %);
  - HumanEval+ 20.1 % (was 14.0 %);
  - LiveCodeBench v6 18.3 % (was 5.7 %);
  - list_functions 100 %.
- **Development accuracy:** `experiments/EXT-3/PHASE2_RESULT.md`, which reports the three metrics separately.
- **The fresh set:** specified in `experiments/EXT-3/FRESH_AUTHORING_SPEC.md`, with both forms per problem, independent
  testers and multi-vendor authorship options. It decides the headline; public benchmarks are context.

## 8. Pilot (development material only)

See `experiments/EXT-3/PILOT_RESULT.md`. On 77 native development tasks, REI (existing core, Python path, learning
off):
- at 2 reference s: 25 fit the visible cases and 14 pass the hidden cases;
- at 10 reference s: 32 and 20 (list_functions 17/61).

All 57 found programs were compiled and re-scored in the sandbox with 0 disagreements. The model harness was tested
end to end with a canned-response backend; the live-model commands (section 10) wait for the main session.

## 9. Preregistration skeleton (to be completed and frozen before any evaluation run)

1. **Hypotheses:**
   - H1 (T1, FRESH-T1, primary): REI's hidden-valid solve rate at 10 reference s vs Qwen3.5-2B (thinking off and on,
     `visible-3`), paired.
   - H2 (coverage): the share of each public benchmark in the native tier.
   - H3 (contamination contrast): each system's public-minus-fresh accuracy gap.
   - H4 (T4): REI's area under the learning curve vs the model with a solution store.
2. **Primary endpoint:**
   - FRESH-T1 hidden-valid solve rate, REI (10 s, native2) vs Qwen3.5-2B in its better preregistered mode, chosen on
     development items only and frozen before the evaluation run.
3. **Decision rules (frozen):**
   - "REI ≥ model": a paired McNemar p < 0.05 with REI ahead.
   - "Model > REI": the same with the model ahead.
   - Otherwise "no significant difference", reported with the 95 % interval of the paired difference.
   - Wall-time and energy claims need curves whose 95 % bands do not overlap at the compared points.
   - No claim of general superiority from T1 alone. T2 and T3 are reported descriptively with the full/compatible
     split.
4. **Frozen before the run:**
   - REI commit, configuration and budgets;
   - model shas, runtime versions, quantization, sampling, seeds, prompts (hash) and policies;
   - the sandbox code (hash);
   - split salts and data hashes;
   - the analysis script.
5. **Exclusions:**
   - items invalid by the custodian's validation (decided before the freeze);
   - infrastructure failures re-run once with identical settings and logged;
   - nothing else.
6. **One run.** Evaluation items run once. Every negative result is kept. Deviations go in a run-notes file before any
   result is read.

## 10. Exact commands for the live-model pilot (awaiting main-session launch; not run)

**Committed script:** `experiments/EXT-3/verda_llm_pilot.sh`. Target: 1RTX6000ADA.10V, image 24.04.cuda12.9; the archive
root is the repository plus `data/ext3/dev_native_all.jsonl`. Its steps:
- a data hash check, `nvidia-smi`, then vllm 0.19.1 and huggingface_hub 2.6.0 in separate venvs;
- the model download at the pinned revision, with the safetensors hash verified;
- `vllm serve`, with a readiness poll capped at 15 min, and a 30 s idle GPU-power baseline;
- a few-token load test, the 3-problem smoke, and a 10-task latency subset (one request at a time);
- the 77 dev tasks with thinking off (16 concurrent) and with thinking on (24 concurrent, 16,384 tokens);
- the versions recorded to `results/ext3/env.txt`, then the server stopped.

Each harness output JSON records per-call latency and tokens, truncation, and GPU energy (nvidia-smi power.draw sampled
every 1 s, trapezoid). The CPU llama.cpp arm (phase 2) would use the commands below.

```
# Verda GPU instance (main session launches): vLLM, BF16, thinking per request
pip install "vllm>=<version with qwen3_5 support, recorded>"
huggingface-cli download Qwen/Qwen3.5-2B --revision 15852e8c16360a2fea060d615a32b45270f8a8fc --local-dir /data/qwen3.5-2b
vllm serve /data/qwen3.5-2b --served-model-name Qwen/Qwen3.5-2B --dtype bfloat16 --max-model-len 32768 --seed 20261220 --port 8000
python experiments/EXT-3/llm_harness.py TASKS.jsonl --backend openai --url http://127.0.0.1:8000 --model Qwen/Qwen3.5-2B --think off --policy visible-3 --max-tokens 4096 --out results/llm_q2b_off.json
python experiments/EXT-3/llm_harness.py TASKS.jsonl --backend openai --url http://127.0.0.1:8000 --model Qwen/Qwen3.5-2B --think on  --policy visible-3 --max-tokens 16384 --out results/llm_q2b_on.json

# CPU arm (same CPU type as REI): llama.cpp on a GGUF converted from the official weights
git clone https://github.com/ggml-org/llama.cpp && cd llama.cpp && git checkout <pinned tag, recorded> && cmake -B build && cmake --build build -j
python convert_hf_to_gguf.py /data/qwen3.5-2b --outtype bf16 --outfile /data/gguf/qwen3.5-2b-bf16.gguf
./build/bin/llama-quantize /data/gguf/qwen3.5-2b-bf16.gguf /data/gguf/qwen3.5-2b-q8_0.gguf Q8_0
sha256sum /data/gguf/*.gguf
./build/bin/llama-server -m /data/gguf/qwen3.5-2b-q8_0.gguf -c 32768 -t 8 --seed 20261220 --port 8001 --jinja
python experiments/EXT-3/llm_harness.py TASKS.jsonl --backend openai --url http://127.0.0.1:8001 --model q2b-q8 --think off --policy visible-3 --out results/llm_q2b_cpu_off.json

# Load test first, on the GPU instance (a few tokens), before any task run
python -c "import json,urllib.request as u; r=u.urlopen(u.Request('http://127.0.0.1:8000/v1/chat/completions',data=json.dumps({'model':'Qwen/Qwen3.5-2B','messages':[{'role':'user','content':'Say OK.'}],'max_tokens':8,'chat_template_kwargs':{'enable_thinking':False}}).encode(),headers={'Content-Type':'application/json'})); print(json.load(r)['choices'][0]['message'])"
```

**No local model run.** The laptop is limited to a few-token load test, and Qwen publishes no official GGUF, so there
is no local smoke. Even the load test needs torch and transformers, or a self-converted GGUF. It runs on the Verda
instance instead (command above).

**Development items for the first live run:**
- `D:\Repos\rei-build\ext3-data-converted\dev_native_all.jsonl`: 77 native development tasks, the pilot's set;
- the 3-problem harness smoke: `experiments/EXT-3/smoke_tasks.jsonl --limit 3`.

## 10b. Pilot review amendments (approved 2026-12-20; see `experiments/EXT-3/LLM_PILOT_RESULT.md`, `DISAGREE_RESULT.md`)

**Approved preliminary wording** (no stronger claim until the matching controls pass):

> On an exploratory 72-task example-based program-induction benchmark, REI solved 20 tasks, compared with 17 for
> Qwen3.5-2B with reasoning enabled. The difference was not statistically significant. The systems exhibited
> substantial disagreement in solved tasks. Hardware differences, task selection and generation truncation limit
> comparative interpretation.

**Exact pilot REI configuration:**
- branch base `3440915`, pilot commit `da11331`;
- `Rei()` defaults: a fork of checkpoint 14, the BESTD REI-best plan, preloaded semantic memory, and an EMPTY named
  library (a fresh fork has none);
- learning off (`exam()` per task); Python reference backend (no native execution, no native enumerators);
- accounting v6, rates `rome-7b12-2`, 10 reference s;
- no LANG-2b I1, no CTX, no development mechanism.
- Main now runs v7 accounting, so every re-run names its configuration as a separate arm.

**A. Model protocol (implemented in the harness; `verda_llm_pilot_v2.sh`):**
- raw responses kept outside git;
- per-call finish reason, prompt and completion tokens, reasoning tokens when the server reports them, and
  answer/total characters;
- bounded retry history: a complete answer is replaced by its code only; a cut-off answer by a one-line summary;
- a per-call and per-task outcome taxonomy: truncated, repetitive, no answer, no code, invalid syntax, load error,
  runtime error, visible fail, hidden fail, pass;
- token caps compared on development items: 4k vs 8k (thinking off), 16k vs 32k (thinking on);
- sampling verified: vLLM applied no model defaults (no `generation_config`), so the card settings sent with each
  request are the ones used;
- the original pilot is kept unchanged (`results/verda/`; `--history raw` reproduces its protocol);
- LiveCodeBench stays excluded from scoring until a safe extraction without pickle exists.

**B. Disagreement diagnostic:** `DISAGREE_RESULT.md` (development material only).

**C. Model and REI arms:**
- **Qwen:** 0.8B, 2B, 4B, each with thinking on and off; a quantized 2B deployment arm (vLLM on-the-fly FP8 of the
  official weights; no third-party quantizations).
- **REI:** persistent learning off (the pilot configuration) and on (Track 4). The incumbent and each development
  mechanism (I1 body induction, parameter induction, and so on) are separately named arms.

**D. Resource tracks, reported separately and never pooled:**
1. best capability under declared allowances;
2. equal wall clock;
3. equal hardware where practical;
4. CPU-only deployment (REI native2 vs llama.cpp on a GGUF converted from the official weights, on the same Verda CPU
   type);
5. equal memory ceilings;
6. energy;
7. continual learning.

Each track reports:
- accuracy and coverage;
- end-to-end per-task latency (not throughput divided by solves) and throughput;
- peak RSS, incremental working memory and model storage;
- total energy, energy per attempted task and energy per solved task;
- initialization and warm-up costs.

Both systems are measured on Linux with CPU (RAPL/powercap) and GPU (NVML) power where available. vLLM's reserved KV
memory is never reported as the model footprint. REI's internal v7 work accounting stays a separate axis.

**E. Confirmatory benchmark:**
- the fresh set (`FRESH_AUTHORING_SPEC.md`), 300 independent part-A problems from the prospective power analysis
  (10-point minimum effect at the pilot discordance), stratified by author vendor;
- the freeze covers: distributions, representation rules, eligibility, model versions, generation settings, execution
  access, retries, budgets, the primary test, and the minimum meaningful effect;
- compatible-subset and full-benchmark results reported separately.

**F. Continual learning:**
- REI frozen vs continually learning, against Qwen with a fresh context, Qwen with retrieved earlier verified
  programs, and Qwen with persistent external memory;
- retrieval, storage, consolidation and added-context costs charged;
- disjoint learning and evaluation material.

## 11. Coordination with the paper session

- **Shared:**
  - the list-functions protocol (split, 8 visible and 24 hidden, description stripping, forced-dev items);
  - the custody area and canary disclosure;
  - one materializer (`compat_audit.py` converts every source to REI's task format);
  - one sandbox for every system.
- **New here:**
  - the T2/T3/T4 tracks;
  - Qwen3.5 as the model family;
  - the compiler;
  - the native/compatible scoring split;
  - the fresh-set plan.
- **Open questions** (for the owner and Astra):
  1. Approve FRESH-T1, T3 and T4 authorship by a Sonnet custodian (same vendor as the implementer)?
  2. Approve the downloads and GPU time in section 10?
  3. Is `packable` (multi-argument by a declared encoding) worth an amendment after phase 1?
  4. Add REI + I1 as a second REI arm once I1 is merged?
