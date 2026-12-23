# A0: REI's baseline, by function

Roadmap item A0 (`docs/roadmap.md`). VISION §24, fourth step: capture what REI can actually do today, before
architectural changes. This file lists, per function, the material, the runner, whether it runs in this repository and
the current number. Results are added only from runs recorded under `benchmarks/results/` or `experiments/`, or as
**imported** (the source's number, not re-run here).

Status values:
- **reproduced here:** re-run from this repository, with the result compared to the source.
- **runs here:** a runner exists; no reference to compare against.
- **imported:** the source's recorded number, not re-run.
- **missing:** no runnable implementation or no material yet.

| # | function | baseline | material (author) | runner | status | current number |
|---|---|---|---|---|---|---|
| B1 | procedural acquisition (learner) | pilot 1 quiet re-judge | engine-mined laws (development) | `experiments/R0-repro-pilot1` | **reproduced here** (exact) | EXPERIENCE 0.92 / 1,794 held-out; FIXED 0.91 / 1,781 |
| B2 | procedural memory (recall and reuse) | E3a over 20 hash seeds | synthetic capability graph, 600-request stream (development) | `benchmarks/e3a_seeds.py` | **reproduced here**, distribution | recall −48.9 % ± 3.7 % expansions (range −41.5 to −55.0 %), equal solves 20/20, 0 unsafe; macros +29.4 % |
| B3 | associative activation / retrieval | SC development: plain, full-scan memory, MAC/FAC, MAC only, random shortlist, concept graph | 40 fresh tasks (development, `engine/data/sc-fresh`, generated) | `engine/examples/sc_study.py --part development --no-access` | **reproduced here** (exact for all 12 arms; CPU differs by machine) | P 11, SG 13, MF 12, KG 15 of 40; activations MF 5,142 vs SG 361,905; CPU SG 505, MF 521, P 639 s on this PC (`benchmarks/results/sc-development-rerun`) |
| B4 | generalization (program synthesis) | EXT-1 | Rule et al. 200 untouched evaluation tasks (external) | `engine/examples/ext1_run.py` | **imported** (not re-run: the set is untouched, so each run should be pre-registered) | TG 61 vs P 60 of 200, CPU per solve 22.1 vs 31.4 s |
| B5 | generalization (independently authored) | EXT-2 | 120 Kimi-authored tasks (independent, LLM-authored) | `engine/examples/ext2_*.py` | **imported** | REI 38, plain 14, qwen3:4b 53 of 120; confident answers 35 right / 2 wrong |
| B6 | grounding (language to symbols) | BABEL held-out v1; CLINC half B | Gemini-authored 80 requests (custodian, `D:\automata-eval`); CLINC (external) | `lineages/rei2/research/rei2/babel*` | **imported** (needs the MiniLM ONNX encoder and custodian data; runs only under the custodian protocol) | BABEL-2 10/71 correct, 2/80 wrong; BABEL-4 X 22/71, 3/80; CLINC half B 74/83 |
| B7 | semantic memory / multi-hop knowledge | CONSTELLATION G4 | 2WikiMultiHopQA dev (external) | Automata `research/constellation/g4` (not imported: needs the LMs and the dataset) | **imported** | a 350M model with verified paths + composed answer 282/400 vs flat 90 |
| B8 | cognitive control | LIQUID CORTEX Phase 1 | liquid-stream-v1 (two independent authors) | Automata `research/liquid` (not imported) | **imported** | negative: recurrent −0.025 [−0.065, +0.014] vs stateless MLP |
| B9 | independent runtime (Stage I) | end to end without an LLM | — | — | **missing** (roadmap A5) | — |
| B10 | compositional generalization (Stage II) | held-out families | GEN-1 items (owner, custodian) | — | **missing** (roadmap A6; items not yet written) | — |
| B11 | efficiency | reported with every row | — | each runner | partial | CPU, expansions or activations per row above |

## Notes

- **B2 was not deterministic in its source.** E3a iterates over Python sets, so its stream and planner order depend on
  `PYTHONHASHSEED`. The imported 44.8 % is one draw (234 solved). The re-run here shows the spread over 20 seeds; the
  saving holds in every seed.
- **Local data.** B3 reads `engine/data/sc-fresh` and `engine/data/rule-sanitized/development`, copied from the EX
  NIHILO working tree into a gitignored folder. The untouched evaluation split is deliberately **not** copied.
  `data/MANIFEST.json` lists the originals.
- **What A0 does not yet cover:** an end-to-end runtime (B9) and compositional splits (B10). Both are Stage I-II
  requirements and the next items (A5, A6).
