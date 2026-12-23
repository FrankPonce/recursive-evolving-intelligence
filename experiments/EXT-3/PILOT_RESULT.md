# EXT-3 deliverable 4: development pilot (RESULT, 2026-12-20)

**Development material only:**
- the native-tier development split from the compatibility audit (`COMPAT_RESULT.md`);
- 77 tasks: 61 BIG-bench list_functions, 10 MBPP+, 1 HumanEval+ and 5 LiveCodeBench v6 (LeetCode).
- Nothing held out was run.

**Setup:**
- **Hardware:** the Windows laptop, one process.
- **REI:** the existing core: default `Rei()`, the Python reference backend, accounting v6, rates `rome-7b12-2`.
- **Learning off:** one `exam()` per task.

## REI arm

```
python experiments/EXT-3/pilot_rei.py D:/Repos/rei-build/ext3-data-converted/dev_native_all.jsonl --budget 2.0  --out experiments/EXT-3/results/pilot_rei_dev_2s.json
python experiments/EXT-3/pilot_rei.py D:/Repos/rei-build/ext3-data-converted/dev_native_all.jsonl --budget 10.0 --out experiments/EXT-3/results/pilot_rei_dev_10s.json
```

| allowance | fit visible | hidden pass (kernel) | hidden pass (compiled, sandbox) | kernel/compiled disagreements | compile errors | total wall | peak RSS |
|---|---|---|---|---|---|---|---|
| 2 reference s | 25 / 77 | 14 | 14 | **0** | 0 | 59.6 s | 46.6 MB |
| 10 reference s | 32 / 77 | 20 | 20 | **0** | 0 | 211.1 s | 69.0 MB |

**By benchmark, at 10 reference s:**

| benchmark | tasks | fit visible | hidden pass | fit but wrong on hidden | visible / hidden cases per task |
|---|---|---|---|---|---|
| list_functions | 61 | 19 | **17** (27.9 %) | 2 | 8 / 24 |
| MBPP+ | 10 | 8 | **3** | 5 | 2-3 / 2-110 |
| HumanEval+ | 1 | 1 | 0 | 1 | 3 / 1,022 |
| LCB v6 (public tests only) | 5 | 4 | n/a (no hidden cases) | n/a | 2-3 / 0 |

**Notes:**
- **Allowance:** every hidden solve at 2 s is also solved at 10 s. The 10 s run adds 6 list_functions tasks.
- **Finding components:** all 32 found programs came from REI's own components (bidir 28, deduce 4). REI-best found
  none in this sample, but it did in the smoke test (a macfac-v1 strict-profile program, compiled and verified).
- **Program sizes:** 2-16 nodes.
- **Overfitting on EvalPlus:** EvalPlus items give REI only their 2-3 base examples. With that few, 6 of 9 programs
  that fit failed on the hidden plus inputs. This is a property of the information, not of the compiler (kernel and
  compiled verdicts agree). The language-model arm sees the same examples in Track 1, plus the natural-language
  statement in Track 2.
- **LCB tasks** carry only public tests: their pickled private tests are deliberately not decoded. The full benchmark
  needs a safe decoder (base64 + zlib + JSON only, with pickle refused) or the official evaluation container, run on
  Verda.
- **Wall time** is the laptop's (not pinned, other load present). It is descriptive only; the confirmatory runs use
  native2 on Verda.
- **Energy:** not measured on Windows (no RAPL access).

**Compiler on real REI output:**
- every one of the 57 found programs (25 + 32) was compiled to standalone Python and scored in the isolated sandbox;
- the sandbox's visible and hidden verdicts matched the kernel's in every case.

## Language-model arm

**Harness test (no model):**
- `llm_harness.py` with the canned-response backend on 3 problems (`results/llm_harness_dry.json`);
- the cases were: a correct answer, a wrong answer fixed after visible-example feedback (2 attempts), and code that
  does not load;
- the outcome: 2/3 hidden passes, with the right attempt counts.

**No live model ran:**
- **Rule (main session, 2026-12-20):** weights only from the official Qwen organization, no third-party quantizations,
  and nothing beyond a few-token load test on the laptop.
- **Why even the load test was not run:** Qwen publishes safetensors, not GGUF, so Ollama or llama.cpp would need a
  conversion. Transformers plus torch are not installed here (several GB).
- **Next step:** a few-token load test belongs on the Verda instance together with the real runs (design section 10).
  It needs the main session to launch.

## What the pilot settles and what it does not

**Settled:**
- the end-to-end path works: data, materializer, REI under a work allowance, compiler, sandbox and scoring;
- the compiler agrees with the kernel on REI's real programs;
- the coverage numbers hold up.

**Not settled:**
- any comparison with a language model;
- REI's held-out accuracy;
- anything about wall time or energy on the confirmatory hardware.
