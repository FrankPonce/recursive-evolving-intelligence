# PREREG_SC2: chaining known concepts before search, on externally authored tasks

Frozen 2026-12-07, before any SC-2 task exists. Design background: `docs/SEMANTIC_COGNITION.md` sections 6 and 8.
SC-2 is exploratory programme work. It is separate from EXT-1 and from REI-A/REI-B, and it touches neither `lineage/rei`
(forks only) nor any file pinned by `PREREG_EXT1.md`.

## Source and runtime
- **Machinery commit:** `666934a` on `explore/semantic-cognition`. This file is committed directly after it. Results
  record the source commit (`EXN_SOURCE_COMMIT`) and `pulsar.stamp`.
- **Runtime:**
  - profile `accelerated`;
  - contexts folds, numeric, the substrate context, typed and strict-v1 (`memory_m3.ctx`);
  - C = 200,000 candidates per task;
  - guard 20,000 and plain share 0.5 (M3);
  - the probe setting is not used.
- **Machine:** run locally, one process per arm (7 processes), with the tasks in sorted id order. Memory arms remember
  what they solve along the stream.
- **Starting memory (memory arms):** the G3 experience corpus (transferred) and the 44 curriculum lessons (taught),
  exactly as in SC-1. Lineage `lineage/rei`, HEAD sha256 `7586f972870cea1806991f9a291b41188cf40b983cbbfeb7799227073f61d319`.
- **Parameters, as in the code at `666934a`:**
  - KG: depth 3, 3 paths per state, at most 3,000 chain-check executions, top 12 chains, up to 8 macros;
  - MEM-chain: beam 8, at most 20,000 executions;
  - MFKG: MAC/FAC limit 24, k_min 24, k_max 48;
  - KG-shuf: permutation seed 7302.

## Material
- **Author.** Kimi, model `kimi-k3-1-pro` on Verda's inference endpoint, through `tools/sc2_kimi.py`. Four parts of 30
  tasks, each its own single-message call with no system prompt and nothing about this repository, REI, the curriculum
  or any results.
- **The prompt** is `research/sc2_task_prompt.md`: Astra's text verbatim, plus a neutral delivery clause naming each
  part's two families and id prefix (A Sequence transformations / Arithmetic and numerical relationships; B Aggregation
  / Conditional behavior; C Multi-step transformations / State-dependent computations; D Mathematical patterns /
  Combinatorial reasoning) and a module interface.
- **Retries.** At most one retry per part with the identical prompt, if the reply has no code block, crashes, or fails
  the safety review. A part that fails twice is missing, and the material is smaller (reported).
- **Safety review.** Claude reads each module before running it, only to check that it imports nothing outside random,
  math, itertools, functools, collections and statistics, and touches no files, network or processes. Nothing in a
  module is edited. A module that fails the review counts as unusable.
- **Building.** `examples/sc2_build.py` runs each module twice (`python -I`, an empty working directory), with seed
  20261207 + part index, and keeps the first 8 visible and first 32 hidden examples.
- **Drop rules, applied mechanically:**
  - unknown family;
  - any disagreement with the module's own reference;
  - fewer than 8 visible or 32 hidden examples;
  - inputs not lists of int, or outputs not int, bool or a list of int;
  - repeated inputs, or visible and hidden inputs overlapping;
  - all 8 visible outputs identical;
  - a nondeterministic generator;
  - a duplicate id.
- **Hashes** of the raw modules and every task file go to `results/sc2-material-2026-12-07/hashes.json`. `data/` stays
  git-ignored.
- **The sort defect is not accommodated.** Negative and multi-digit values stay.
- **Disclosed exposure.** Claude sees the modules during the safety review, after this protocol is frozen. No setting,
  arm, reading or analysis step may change after that. Any deviation is reported as a deviation.

## Arms (`examples/sc_study.py --part sc2 --arms sc2`)
- **P:** plain search;
- **SG:** semantic memory, full-scan activation, guarded (EXT-1's TG configuration);
- **KG:** concept graph;
- **KG-noqual:** the same frontier, no consistency filter or goal score;
- **MEM-chain:** a behavioural beam over the same concepts, no graph;
- **MFKG:** MAC/FAC picks the graph's memories;
- **KG-shuf:** permuted qualifiers.

Then the accessibility check: every task any arm gains over P is rerun with plain search at 4C.

## Analysis (`examples/sc2_analyze.py`, fixed now)
- **Clean tasks:** tasks that no curriculum lesson solves outright on all 40 cases. All readings use clean tasks; the
  overlap tasks are reported separately.
- **Primary:** KG against P on clean tasks. Exact two-sided sign test on discordant tasks. **Supported if KG has more
  gains than losses and p < 0.05.**
- **Secondary, with Holm correction at family-wise alpha 0.05.** Three superiority comparisons on clean tasks, each an
  exact two-sided sign test:
  - KG > SG (does chaining beat memory activation?);
  - KG > MEM-chain (is the graph a better chain selector?);
  - KG > KG-noqual (does goal-directed type guidance help?).
- **Descriptive only (no significance claim):**
  - MFKG non-inferior to KG (at most 1 clean task fewer), with its costs;
  - KG-shuf against KG;
  - reliability: visible-only fits per arm. **Reliability is acceptable if KG's visible-only fits ≤ P's + 2**; this is
    a primary reliability reading, reported next to the primary result;
  - costs: candidates including activation, activation executions, storage executions, CPU, and CPU per solve;
  - every arm's solves per task family, so a gain confined to one family is visible as such;
  - accessibility at 4C.
- **Interpretation rules:**
  - a supported primary with a failed reliability reading is reported as "more solves, less reliable", not as a gain;
  - SC-1 and the SC-2 diagnostic are development evidence and are not pooled with SC-2.

## Pins (sha256 at `666934a`)
| file | sha256 |
|---|---|
| `examples/sc_study.py` | `96c95e1a75289c95181c039281d9e34997a2b8ea6f48ee8ca612a272089a2e58` |
| `examples/sc2_build.py` | `369a9fb588ae37591d06238442354aa77515b4874c6301c1ba6519e46060d659` |
| `examples/sc2_driver.py` | `13e5f86b75e69cd55a6db622c8f487155d727d0e0cb72f78fcdcc5bec8a0b656` |
| `examples/sc2_analyze.py` | `2a8d451dc529dbab18f31914c57989d352fdc2c18fccf5f3640f2baf4e5000b4` |
| `tools/sc2_kimi.py` | `56b3cb9a096308a2fd5952dbdd4d25001747671b08067f5b9b8a40d8163ad0cc` |
| `research/sc2_task_prompt.md` | `605be0ad0a2b644d5a0bb7c62ff01b801eda7ee6b825a44f14de91984eb25689` |
| `exnihilo/concept_graph.py` | `3af3ad8915edb5c3ec8279192db804b8f30332bc3eb777f02815e9a2cee261c2` |
| `exnihilo/macfac.py` | `766cfba314d12e229a29456c16c3a29c33e36f4ebff14f743fa35e808135b203` |
| `exnihilo/probe.py` | `d623bc67ae944e1ef0b4d4da0b1ef8fe9db785edcf86e8e5a8e11d16d8b44b67` |
| `exnihilo/semantic_memory.py` | `68d6e87da3f68e8a80f516e4a5a9678f0fb713ce5927a721edb45a14466abb56` |
| `exnihilo/construction.py` | `69b955c2c99b7c542ccdb60f5c92787c4e0a4b013bb472a60fdfd52d5ef1f463` |
| `exnihilo/guidance.py` | `04140413442faaec94951f3f160ad059ff35930d507f9246d3e4da024aab8d0e` |
| `exnihilo/traces.py` | `d26577165aabb3492fcf72cabb4ccaaa004a4c36cb138d7cdd22ce99704bd8aa` |
| `exnihilo/schedule.py` | `d61e2ad8f978211e1e7f59743a78abc7676bb23117421f281974ab7f411d5875` |
| `exnihilo/search.py` | `399ea0e1862a4fc216037d86fe242ff96dd7eb358adc3e12c33e5954d7dc5064` |
| `exnihilo/cosmos.py` | `2883af15c12c71fdacd5d8f5a7d4cda1b3d0eb395f167b1eab3598080f70e0d3` |
| `exnihilo/folds.py` | `14d82d13ac77f8234b1bc713bf8cec90be8163485373374015ed8e2d7593e44d` |
| `exnihilo/numeric.py` | `560abdca8751cd7a88e8c2a272c1a1a72b8438d1f0aca8d4b9c8c64354b9008a` |
| `exnihilo/typed.py` | `f8a610f6b213bd7b84b996e981296161a3dd13c8320ae425e89d77ef763fa0c8` |
| `exnihilo/strict.py` | `3584b2ef8e68575f8dc943f86ace5a3921c9a5a72f3e3c9165aca9de8dd90a67` |
| `exnihilo/lineage.py` | `a1d0d746a37d263297b2034dc36276ac36b3f4468b4728de7eb6c8e38a360cad` |
| `exnihilo/pulsar.py` | `6ec4a46722495573b50ea2683bf20ca4fd1f7ca4973c6b0888e6dcb4755ccce0` |
| `exnihilo/genesis.py` | `b72d8e9b02aeaac5496832ac913bd0b431c69252820a4bf145b9b7d00aded84e` |
| `examples/memory_m1.py` | `a0f9dc9435f1deab398676bdef379b0eb0db9169c4a49e0cfdf6e6e1f7a99cb9` |
| `examples/memory_m3.py` | `265fbe7dcd944176112cbde40920398565f6e7d02b79db084d0088ccd39565a3` |
| `examples/teaching_m2.py` | `d064d706f67cae759bf486bca59769d7a100dd20ee69a4813b2e2e08280d8dc9` |
| `examples/factorial_f1.py` | `0155a11c5d3240fc56c55d0f5d9067c746ec9b225347b9ec18ba5ac4fc112f39` |
| `examples/guidance_g3.py` | `b40dddb2b419ccc0ac51fa4a87cf98c2c35232191161e7f8a841087d419a461f` |
| `examples/sc_fresh_tasks.py` | `a2e639965955d14af6a1e9e005a4d3083fd95edae4b3a971c193087f9f534527` |
| `curriculum/cs_v0.json` | `2411c38248170a80353bf841e351d088c8d13bf78454676a0d07dd2bf5c417a9` |
| `curriculum/math_v1.json` | `181396aaf3340c879557723d2f77b8ef243cdb9c6d0f0e54c64348a973940f83` |
| `results/guidance-g3-2026-12-06/rows.jsonl` | `792f7bfa8c29061d53ef3d98338010d14b4d98d6c59c4e5121c13335151e0c43` |
