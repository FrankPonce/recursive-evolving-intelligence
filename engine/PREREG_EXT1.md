# PREREG_EXT1: external competence of REI's frozen configuration on Rule et al.'s 200 evaluation tasks
Frozen 2026-12-07, before any evaluation task is read. Source commit `f9cd3a5` (the runner's commit); pins below. Design
history: `research/prereg_ext1_draft.md` and `docs/INVENTION_ENGINE.md` sections 58, 61–66.

## Amendment disclosed
The draft (58) chose REI's configuration by a factorial over recognition, Stitch and OOPS. **After M3's development
results (65.1) and before any evaluation data was read,** the configuration was amended to include semantic memory,
the curriculum and guarded recall (TG), on Frank's and Astra's approval (2026-12-07). TG missed M3's own success
threshold by one task (13 against 14 needed, p = 0.625). It is chosen as the strongest development configuration,
not as a confirmed effect. The draft's SLM and Claude-with-Python baselines need Frank's separate approvals
(downloads, API budget). They will be run later on the same 200 tasks, without changing anything below.

## Material
- **Tasks:** Rule et al.'s 200 evaluation list functions (BIG-bench commit ead5298), sanitized; no description is
  read.
- **Integrity:** every file is checked against `results/rule-list-functions-manifest-2026-12-05/sanitized_hashes.json`
  before it is read; the run stops on any mismatch.
- **Protocol:** each arm sees the 8 visible cases. A task is solved when the returned program reproduces all hidden
  cases. Hidden cases are used only to score.
- **Order:** one stream, sorted ids shuffled with seed 5803, the same for all arms.

## Arms (`examples/ext1_run.py`, one run)
- **Runtime:** profile `accelerated` set explicitly; folds, numeric, typed and strict-v1 installed; C = 200,000
  candidates per task.
- **TG (REI's frozen configuration):**
  - starting memory: the G3 corpus (108 programs, transferred) plus curriculum `cs_v0` and `math_v1` (44 verified
    lessons, taught);
  - similarity activation (limit 8);
  - recall guard (20,000 candidates);
  - plain share 50 %;
  - solutions remembered in-stream.
- **P:** plain search; the mandatory same-runtime baseline.
- **DG:** memory without the curriculum, guarded.
- **TIG:** 44 random size-matched programs instead of the curriculum, guarded.
- **Accessibility check:** every task TG solves and P does not is rerun with plain search at 4C.

## Readings (fixed now)
1. **Competitive with P:** TG ≥ P − 6 (3 % of 200).
2. **Advantage over P:** TG ≥ P + 10 and exact McNemar p < 0.05 on the paired outcomes.
3. **Teaching-specific:** TG ≥ max(DG, TIG) + 6.
4. **Efficiency:** under (1), TG's task-solving CPU per hidden-valid solve is below P's. Setup cost (memory
   construction, lesson verification) is reported separately. The curriculum's authoring cost (Claude writing and
   checking 44 lessons) is not CPU-measured and is stated as such.
5. **Accessibility:** reported as "solved within C by TG, not by plain search at 4C". This is bounded computational
   accessibility, not unreachability or added expressiveness.

Failure of (1) is reported as failure. None of these readings concerns autonomous development (REI-A against REI-B is
separate and untested). Exposure note: BIG-bench is public. That does not affect REI or P, which learned nothing from
it beyond the development tasks; it matters for the later LLM baselines.

## Pins (sha256)
| file | sha256 |
|---|---|
| `examples/ext1_run.py` | `5c96c46c7cfc6afb91a06c865b566fac4518741ebcf47dd2d6031f0da41fed7d` |
| `examples/memory_m3.py` | `265fbe7dcd944176112cbde40920398565f6e7d02b79db084d0088ccd39565a3` |
| `examples/memory_m1.py` | `a0f9dc9435f1deab398676bdef379b0eb0db9169c4a49e0cfdf6e6e1f7a99cb9` |
| `examples/teaching_m2.py` | `d064d706f67cae759bf486bca59769d7a100dd20ee69a4813b2e2e08280d8dc9` |
| `examples/factorial_f1.py` | `0155a11c5d3240fc56c55d0f5d9067c746ec9b225347b9ec18ba5ac4fc112f39` |
| `examples/guidance_g3.py` | `b40dddb2b419ccc0ac51fa4a87cf98c2c35232191161e7f8a841087d419a461f` |
| `examples/guidance_r1.py` | `057a1b584671ad9169a59562351a81da5a546239193b27ebd488b1d496564333` |
| `examples/ca2_diag.py` | `8a55957db9c40005c871acbd287485be82b9375b49163d5edb09eac08ec97427` |
| `exnihilo/semantic_memory.py` | `68d6e87da3f68e8a80f516e4a5a9678f0fb713ce5927a721edb45a14466abb56` |
| `exnihilo/construction.py` | `69b955c2c99b7c542ccdb60f5c92787c4e0a4b013bb472a60fdfd52d5ef1f463` |
| `exnihilo/guidance.py` | `04140413442faaec94951f3f160ad059ff35930d507f9246d3e4da024aab8d0e` |
| `exnihilo/numeric.py` | `560abdca8751cd7a88e8c2a272c1a1a72b8438d1f0aca8d4b9c8c64354b9008a` |
| `exnihilo/folds.py` | `14d82d13ac77f8234b1bc713bf8cec90be8163485373374015ed8e2d7593e44d` |
| `exnihilo/typed.py` | `f8a610f6b213bd7b84b996e981296161a3dd13c8320ae425e89d77ef763fa0c8` |
| `exnihilo/strict.py` | `3584b2ef8e68575f8dc943f86ace5a3921c9a5a72f3e3c9165aca9de8dd90a67` |
| `exnihilo/lineage.py` | `a1d0d746a37d263297b2034dc36276ac36b3f4468b4728de7eb6c8e38a360cad` |
| `curriculum/cs_v0.json` | `2411c38248170a80353bf841e351d088c8d13bf78454676a0d07dd2bf5c417a9` |
| `curriculum/math_v1.json` | `181396aaf3340c879557723d2f77b8ef243cdb9c6d0f0e54c64348a973940f83` |
| `results/guidance-g3-2026-12-06/rows.jsonl` | `792f7bfa8c29061d53ef3d98338010d14b4d98d6c59c4e5121c13335151e0c43` |
| `results/rule-list-functions-manifest-2026-12-05/sanitized_hashes.json` | `22d4ba6bd1389d82f0e5b9141172e1dce9aac356e64683f4939a7b50e44d6637` |
| `lineage/rei/checkpoints/0013-a7d5056eb6ec1a38.json` | `c45b5f2b08b5e6d37cdda8355e3a274c4c1795ebddb61a52046755afc7799eed` |
