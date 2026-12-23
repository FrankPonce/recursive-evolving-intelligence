# B. Recognition models, library learning, compression, synthetic task generation: code-checked review

Written 2026-12-22 for REI (deterministic bottom-up enumerative synthesizer that learns a library across sessions).

**Method.** The report is based on the code in the local pinned clones under `D:/Repos/arena/`. Papers and READMEs are treated as claims to check against that code. Only working-tree files were read. No git blob fetches, checkpoints, pickles or benchmark test tasks or solutions were opened, and nothing was run.

| clone | pinned commit | what was read |
|---|---|---|
| `dreamcoder-ec` | cb0e63f | `dreamcoder/*.py`, `solvers/*.ml` (enumeration, solver, task, compression, Dreaming, Helmholtz, grammar), `bin/*.py`, `official_experiments`, `official_figures` |
| `stitch` | 350804b | `src/compression.rs`, README, `experiments/` |
| `AbstractBeam` | 133a63b | `crossbeam/experiment/train_eval.py`, `crossbeam/abstraction/dreamcoder2lambdabeam.py`, configs |
| `lilo` | 7812c49 | `src/config_builder.py`, `src/models/stitch_proposer.py`, `library_namer.py`, `gpt_solver.py`, templates. The repo has no license, so its code is described here and not copied. |

**Labels used below.** **[paper]** marks a number or claim taken from a paper. **[code]** marks something verified in the clone, with file:line. **[inference]** marks my own reading. **Paper only** marks a mechanism with no local code.

---

## 1. DreamCoder (Ellis et al., PLDI 2021). Code: `dreamcoder-ec` @ cb0e63f

### 1.1 The loop: one wake/sleep iteration

`dreamcoder/dreamcoder.py:ecIterator` (138), loop body at 371-493:

1. **Test (optional).** If `testingTimeout>0`, held-out tasks are tested every `testEvery` iterations (`:379-384`, `evaluateOnTestingTasks` at `:512`).
   - If a recognition model exists, test search uses **only** the recognition model's per-task grammar (`:514-523`). Otherwise it uses the generative grammar (`:528`).
2. **Dreams, in the background.** If `biasOptimal` is set and `helmholtzRatio>0`, dreams are enumerated (`:387-397`, see 1.4).
3. **Wake, generative.** A task batch is enumerated from the current library grammar, `multicoreEnumeration(grammar, batch, enumerationTimeout)` (`:405-417`, `default_wake_generative` `:548`).
4. **Wake, recognition.** If the recognition model is on, it is trained and then run as a **second** enumeration over the same batch with the same `enumerationTimeout` (`sleep_recognition` `:565-666`, enumeration at `:607-613`).
   - Results are rescored under the generative grammar and merged into `allFrontiers`, keeping the top `maximumFrontier` (`:650-655`).
5. **Abstraction sleep.** `consolidate` (`:668-703`) calls `induceGrammar` and runs unless `--no-dsl` or `--no-consolidation` is set (`:468`).

**Code fact that matters for the paper's ablations [code].** With the recognition model on, every training task is searched **twice** per iteration: once from the generative grammar (step 3) and once from the recognition grammar (step 4), each up to `enumerationTimeout`.
- The `-g` (no recognition) arm runs only step 3.
- The `--no-dsl` arm skips step 3 (`:415-417`) and runs only step 4.
- So the full model gets about twice the wake search per iteration of either ablation.
- Held-out testing is equal across arms: one enumeration, `testingTimeout`, one CPU per task (see 1.2).
- The papers describe the comparison as same-budget only for testing. I found no sentence disclosing the doubled training search. **[inference]** Part of the full model's training-time advantage may come from this extra search, not from the mechanisms themselves.

### 1.2 Enumeration (the OCaml solver)

**Python driver, `dreamcoder/enumeration.py:multicoreEnumeration` (10).**
- **Jobs.** In training, tasks are grouped into jobs by `(grammar, request type)` (`:60-66`). With the generative grammar, every task of one type in the batch shares **one** enumeration, so one program stream is checked against all of them. With the recognition model, each task has its own grammar, so each task is its own job.
- **Bands.** Each job runs in description-length bands of 1.5 nats: `budgetIncrement` returns 1.5 (`:91-96`). Each band is a fresh `solver` process.
- **Scheduling.** Jobs with the lowest lower bound are scheduled first (`:147`). CPUs are allocated round-robin across free jobs (`allocateCPUs` `:102-113`). During testing, each task gets exactly one CPU.
- **Timeout.** The budget is per job, as job wall time (`stopwatches`, `:119`, `:143`). It is not per task.
- **[inference]** Because of job sharing, "same timeout" means different CPU-seconds per task: the generative-only arm shares 64 CPUs across one job per type, while recognition jobs split the CPUs across up to 10 per-task jobs.
- **Stop rule.** A job stops when every task in it has `maximumFrontier` hits or the time runs out (`:115-123`). With `-m 5`, search does **not** stop at the first solution; it keeps looking for 5.

**OCaml enumerator.**
- **Band loop.** `solvers/task.ml:enumerate_for_tasks` (301) loops bands `[lb, lb+increment)` until timeout or until all frontiers are full (`:337-339`).
  - Every enumerated program is run on every task in the job (`:363-379`).
  - Hits are kept in a heap of the best `maximumFrontier` by prior plus likelihood (`:368-375`).
- **Exact-match check.** `supervised_task` (`:33-62`) runs each example under `run_for_interval timeout` and returns 0 or -inf.
- **Per-program time limit.** The evaluation timeout is set per domain: 0.0005 s for lists (`dreamcoder/domains/list/main.py:377`), 1.0 s default in `ecIterator`.

**Search order, `solvers/enumeration.ml`.**
- **Top-down, typed, depth-first within a cost band** (`enumerate_programs'` 255-299, `enumerate_contextual_applications` 301-340).
- **Arrow types.** For an arrow request it pushes the argument type onto the environment and enumerates the body, so a lambda is introduced exactly where the type requires one (`:267-274`).
- **Otherwise.** Candidates are `unifying_expressions`, i.e. grammar productions plus in-scope variables whose return type unifies (`solvers/grammar.ml:66`).
  - Each candidate costs `-log p` under the (contextual, bigram) grammar.
  - The variable probability `logVariable` is split evenly among usable variables (`grammar.ml:107-108`).
- **Inputs.** Several inputs enter as de Bruijn variables of the request's arrow type.
- **Constants.** Constants are ordinary primitives, e.g. 0 and 1 in the list DSL. Text uses a `stringConstant` task handler that substitutes task-specific strings (`task.ml:230-277`).
- **How weights change the order [code].** A higher production probability means lower cost, so the expression lands in an earlier band and is enumerated sooner. The recognition model changes nothing but these weights, per task.
- **Recursion.** If the grammar contains a fix-point primitive, the enumerator searches `request -> request` and wraps a used self-reference in `fix` (`enumerate_programs` 451-493). Recursion primitives are removed from inner positions.
- **Parallelism.** Best-first expansion runs until the fringe has `shatter` = 10 × cores partial programs. Each fringe skeleton is then finished depth-first on a worker (`multicore_enumeration` 408-448, `best_first_enumeration` 208-242). Shatter is 5 for single LOGO tasks (`enumeration.py:291`).

**Pruning and deduplication [code].**
- **No symmetry rules.** `violates_symmetry` and `violates_commutative` both return `false`; the rule tables are commented out (`enumeration.ml:40-79`).
- **No observational-equivalence pruning in wake search.** No program values are cached and no programs are merged by output during waking search.
- **Remaining pruning.** Types, the cost band, `maxFreeParameters`, and an imperative-index rule for continuation types (`grammar.ml:88-106`).
- **Where symmetry is handled instead.** In the learned bigram weights: the paper's LMAP objective, see 1.3.

**Defaults [code].** From `official_experiments` lines 61 (list), 45 (text) and 83 (LOGO), and `bin/*.py`:

| setting | lists | text | LOGO |
|---|---|---|---|
| wake timeout `-t` | 720 s | 720 s | 3600 s |
| batch | 10 | 10 | 50 |
| iterations `-i` | 20 | 20 | 20 |
| `testingTimeout` | 600 s | 600 s | 600 s |

- Common to all three: `--topK 2`, `--arity 3`, `--maximumFrontier 5`, `--pseudoCounts 30`, `--aic 1.0`, `--structurePenalty 1.5`, `-R 3600 -RS 5000`, `--biasOptimal --contextual --auxiliary`, `--taskReranker randomShuffle`.
- `helmholtzRatio=0.5` and `activation='tanh'` come from `bin/list.py:13-18` etc.
- Machines were n1-highmem-64 or n1-megamem-96 (64-96 vCPUs).
- The supplement's hyperparameter table matches: [paper] Lists 12 m / 64 CPUs / batch 10; Graphics 1 h / 96 / 50; Towers 1 h / 64 / 50 ([supplement S4.7](https://www.cs.cornell.edu/~ellisk/documents/dreamcoder_with_supplement.pdf)).

### 1.3 Recognition model

**What it sees.** For list and text, `RecurrentFeatureExtractor` (`recognition.py:1165`):
- A GRU over the token sequence of each example: `[START] inputs ... ENDOFINPUT STARTOFOUTPUT output ENDING`. The list domain sets H=64 and `bidirectional=True` (`domains/list/main.py:150-206`).
- The two directions' final hidden states are summed (`:1299`).
- The result is **averaged** over examples (`:1317`), with at most 100 examples (`MAXINPUTS`). The paper says "MaxPool"; the code has max-pool commented out and uses the mean (`:1311-1317`).
- LOGO and towers use CNN feature extractors.

**What it outputs.**
- The input passes through an MLP with `hidden=[64]` (`:625`, `:651-656`).
- With `--contextual`, the output is a **full-rank bigram grammar**: one distribution over (library + variable) for every argument slot of every library entry, plus "no parent" and "variable parent" rows (`ContextualGrammarNetwork_LowRank` 134-157). `rank=None` means full rank (`LowRank` 1372-1394).
- The output size is (total argument slots + 2) × (|library| + 1), so it grows faster than linearly with the library.
- **[inference]** Because the output layer is shaped by the library, a new model is built each iteration. Weights are copied over only with `--reuseRecognition` (`:684-686`), which the official runs do not use.

**Training, `RecognitionModel.train` (858-1088).**
- Adam, lr 1e-3, until `steps` (5000) or `timeout` (3600 s).
- Each step uses a replay frontier (top-5 entries, normalized) or, with probability `helmholtzRatio` = 0.5, a dream (`:1031-1041`).
- **Loss with `--biasOptimal`.** `frontierBiasOptimal` (826-848) uses -max over the frontier's programs of [log Q(program | task) + log-likelihood]. This trains Q to put mass on one canonical member of a set of equivalent solutions, which is the paper's symmetry-breaking objective.
- **Loss without it.** `frontierKL` (807-823) is a one-sample estimate.
- **Auxiliary loss.** A BCE head predicts which library primitives the best solution uses (`auxiliaryLoss` 688-705). It is always trained; `--auxiliary` decides whether its gradient reaches the feature extractor (`:1012`). The papers hardly mention it.
- **Ensembles.** `ensembleSize` models can be trained; the one that solves the most tasks is kept (`dreamcoder.py:605-627`). Size 1 in the main runs, 2 in one text ablation (see 1.6).

### 1.4 Dreams ("fantasies"): synthetic task generation

There are two paths, chosen by `--biasOptimal`. The official runs use the first.

**Enumerated dreams (`biasOptimal`).** `dreaming.py:backgroundHelmholtzEnumeration` (37) calls the OCaml `helmholtz` binary once per request type, in parallel across types.
- **Enumeration.** `solvers/Dreaming.ml:helmholtz_enumeration` (99-161) enumerates programs from the **current generative grammar** in 1.5-nat bands for `timeout` = the wake `enumerationTimeout` (720 s lists, 3600 s LOGO).
  - It asserts one CPU (`assert (nc = 1)`, `:100`).
- **Bucketing by behavior.** Each program is run on the pooled training inputs of that type (`default_hash` 190-216; special hashes for LOGO images, towers, regex and strings, 218-385).
  - Programs are bucketed by output vector. For each behavior, all programs tied at the highest prior are kept (`update` 105-134). **This is observational-equivalence deduplication, used only for dreams.**
- **Removing ambiguous dreams.** `remove_bad_dreams` (17-96) drops "nightmares": behaviors whose defined outputs are all shared by another behavior.
- **Cap.** At most 50,000 dreams are kept, by random subsampling (`Helmholtz.ml:output_job` 55-62).
- **Inputs.** At training time each dream gets inputs by `taskOfProgram` (`recognition.py:1328-1364`). Half the time it uses random per-argument inputs drawn from the training tasks; half the time it uses the input set of a real training task.
  - Tasks are recomputed after every pass through the dream set (`:941-944`).

**Sampled dreams (without `biasOptimal`).**
- `sampleHelmholtz` draws programs from the grammar with maximum depth 6 (`:1090-1113`), 500 at a time (`helmholtzBatch`).
- The loss is single-program, `frontierKL`.

**No dream-only ablation [code and paper].** I found no run in `official_experiments` that removes fantasies but keeps replays, or the reverse. The paper's "no dreaming" arm (`-g`) removes the whole recognition model, not just the fantasies.

### 1.5 Compression / library learning (abstraction sleep)

**Which compressor ran [code].**
- `commandlineArguments` defaults to `compressor="ocaml"` (`dreamcoder.py:715`). `ecIterator`'s default is `"rust"` (`:147`), but the CLI value overrides it.
- So the official runs used the OCaml version-space compressor `solvers/compression.ml`, except the EC² baselines, which pass `--compressor pypy`.

**Python wrapper, `compression.py:ocamlInduce` (101-186).** It **hard-codes `CPUs = 2`** (`:117`), overriding the CPU logic just above it, and sends:
- `topI=300`, `bs=1,000,000` (`:53-54`);
- `iterations=99`, the maximum number of inventions per sleep (`:121`);
- `arity`, `topK`, `pseudoCounts`, `aic`, `structurePenalty`.

**Steps, `compression.ml`.**
1. **Restrict.** Keep each task's top-K programs (K=2) by posterior under the current grammar (`restrict` 24-31).
2. **Refactor.** Build version spaces of each program under `arity` rounds of inverse beta-reduction (`n_step_inversion ~n:arity`, worker `:241-244`). The `--arity` flag is this number of rounds; it also bounds how many lambda arguments an invention can have.
3. **Candidates.** Take the minimum-cost inhabitants of every reachable version space, keep the `nontrivial` ones (more than one primitive, or one primitive with a repeated variable; `:200-216`), and keep only candidates found in **two or more tasks' frontiers**.
   - The candidate list is deduplicated within each frontier (worker `:280-286`). The master concatenates the lists across frontiers and keeps entries that occur more than once (`occurs_multiple_times`, master `:493`; definition `solvers/utils.ml:43-50`).
4. **Rank by a cheap score.** Beam search over refactorings (`beam_costs'`, bs = 10⁶) gives each candidate an approximate cost. Keep the best `topI` = 300 that are well typed and not already in the library (`:505-519`).
5. **Rescore exactly.** For each of the 300, rewrite all frontiers (`BatchedRewrite`, `:527-531`) and score `grammar_induction_score` (70-88):
   - inside-outside refits the production weights with pseudocounts 30 (`inside_outside` 34-67);
   - score = marginal log-likelihood of the frontiers − `aic` × |library| − `structurePenalty` × Σ size(all productions).
   - This is an MDL/Bayesian score. The structure penalty counts every production's size, so bigger libraries pay continuously.
6. **Accept or stop.** Accept the best candidate only if it beats the current score (`:558-573`). Rewrite the whole corpus with it (`FinalFrontier`) and refit the weights.
7. **Repeat.** Steps 1-6 repeat (`compression_loop` 734-775) until no candidate improves the score or 99 inventions have been added in this sleep.

**How library growth is bounded [code].**
- Only by the score (AIC plus structure penalty) and the 2-task occurrence rule.
- I found no step that removes or prunes an existing invention, and no fixed cap on library size.
- **`aic > 500` turns library learning off entirely** (`compression.ml:840-842`); the grammar is returned unchanged. The list "no abstraction" arm uses this switch (`--aic 1000`, see 1.6).

**Memorize baseline.** `memorizeInduce` (`compression.py:70-90`) adds each task's best whole program as a primitive and resets the grammar to **uniform**.

**EC baseline.** `--arity 0`: no inverse-beta rounds, so only closed common subtrees can become inventions. Combined with `-g`.

### 1.6 Which runs produced the paper's ablation curves (from `official_figures`)

The figure-generation commands name the checkpoint families plotted [code: `official_figures` lines 8, 16, 27, 35, 43]:

| domain | full | "no dreaming" (no recognition) | "no abstraction" (no library) | EC |
|---|---|---|---|---|
| list | `list_ellisk_2019-01-25*` | `list_no_recognition` (`-g`) | `list_no_dsl_no_ensemble` (`--aic 1000`: grammar never changes, top-down search still runs) | `baseline_ec_list` |
| text | `text_ellisk_2019-01-2*` | `text_no_recognition` | `text_no_generative` (`--no-dsl`: no top-down search, no consolidation; run also lacks `--auxiliary`) | `baseline_ec_text` |
| LOGO | `logo_batch_50_1h` | `logo_no_recognition_batch_50_1h` | `logo_no_dsl_auxiliary_batch_50_1h` (`--no-dsl`) | `baseline_ec_logo` |
| towers | `tower_batch_50_3600` | `tower_no_recognition_batch_50_3600` | `tower_no_dsl_batch_50_3600` (`--no-dsl`) | `baseline_ec_tower` |
| symbolic regression | `rational_batch` | `rational_noRecognition` | `rational_no_dsl` | `rational_baseline_ec` |

**[code finding]** The "no library" ablation is **not the same intervention across domains**:
- In lists it only freezes the library.
- In text, LOGO, towers and regression it also deletes the generative-grammar wake search.
- The `official_experiments` file also contains `text_no_dsl` with `--aic 1000.0 --ensembleSize 2` (line 52), i.e. two recognition models, but the text figure command plots `text_no_generative`.
- The command lines' color names (teal, purple, orange, cyan) do not match the final figure legend colors. I matched curves by checkpoint name, not by color.

### 1.7 DreamCoder ablation numbers [paper]

All figures are on held-out test tasks after 20 wake/sleep iterations, mean over 5 seeds.
- Main sources: PLDI 2021 Fig. 7A/B, p. 845 ([PDF](https://www.neurosymbolic.org/papers/EllisWNSMHCST21.pdf)); arXiv 2006.08381 Fig. 6A, p. 14 ([arXiv](https://arxiv.org/abs/2006.08381)); supplement Fig. S11/S12 ([PDF](https://www.cs.cornell.edu/~ellisk/documents/dreamcoder_with_supplement.pdf)).
- **The papers give no table.** The numbers below are **my reading of the curves**, about ±5 points.

| domain (test size) | full | no abstraction (= dreaming only) | no dreaming (= abstraction only) | EC | enumeration 24 h |
|---|---|---|---|---|---|
| List (≈109 test of 218, 50/50; easy tasks removed in code) | ≈92 | ≈78 | ≈42 | ≈42 | ≈22 |
| Text (108 SyGuS test; 128 generated train) | ≈74 | ≈62 | ≈40 | ≈32 | ≈32 |
| Symbolic regression (100 tasks) | ≈83 | ≈45 | ≈45 | ≈45 | ≈65 |
| LOGO (80 test of 160) | ≈92 | ≈57 | ≈40 (wide band) | ≈6 | ≈25 |
| Towers (≈54 test of 107) | ≈97 | ≈62 | ≈60 | ≈10 | ≈9 |

**Statements the papers do give as text [paper]:**
- On the ablations: "neither ablation ever solves more than 60% of held-out tasks while DreamCoder learns to solve nearly 100% of them" for LOGO and towers (PLDI §5, p. 844).
- On search time: mean 54.1 s and median 15.0 s per solved test task.
- Text, single model: 3.7% → 79.6% within 10 min; 84.3% with 1 h × 8 CPUs, against CVC4's 82.4% (arXiv p. 9).
- **Refactoring versus memorizing or EC²** (PLDI Fig. 7B and text p. 844): "refactoring algorithm helps the most for functional programming (list processing), but we also get modest gains for construction tasks (LOGO/towers)".
- **Library depth.** The correlation between library depth and solve rate is r = 0.79. The recognition model gives deeper libraries.

**Compute [paper].**
- About a day on 20-100 CPUs per run to convergence (PLDI §5).
- 10 cycles × 2 h of search on 64 CPUs for list and text (supplement S3).
- The origami (1959-Lisp) run took about 5 days on 64 CPUs.
- About 1 CPU-year in total for origami (arXiv p. 18).

**[inference]** One run at 64 CPUs for one day is about 1,500 CPU-hours; 5 seeds × several arms × 6 domains is far more. LILO puts DreamCoder at "more than two CPU-months" per domain ([LILO §1](https://arxiv.org/abs/2310.19791)).

### 1.8 Where the code differs from the papers, or does things they hardly mention

1. The full model gets two wake enumerations per task per iteration; each ablation gets one (1.1).
2. The training timeout is per job of tasks sharing a grammar, not per task, so CPU-seconds per task differ between arms (1.2).
3. The "no abstraction" arm is a different intervention in lists than in the other domains (1.6).
4. The feature extractor averages over examples where the paper says max-pool (1.3).
5. Wake enumeration does not stop at the first solution; it searches for up to `maximumFrontier` = 5 solutions per task, which spends budget on already-solved tasks (1.2).
6. The symmetry-breaking rule tables in the enumerator are disabled. Symmetry is handled only by learned weights (1.2).
7. Observational-equivalence deduplication exists only in dream generation (1.4).
8. The compressor runs on 2 CPUs (hard-coded) and adds up to 99 inventions per sleep. No library pruning exists (1.5).
9. The list test split drops tasks in `EASYLISTTASKS` and forces `train_necessary` tasks into training (`domains/list/main.py:209-220`, `383-401`). The PLDI paper says only that the list test set was made "harder".
10. The auxiliary primitive-usage loss is part of the full model (1.3).

### 1.9 Limitations relevant to REI [paper and inference]

- **Long programs built from known pieces.**
  - [paper] Abstraction helps by shortening programs: hierarchical inventions turn deep programs into short ones (sorting via nth-largest, etc.).
  - [inference] Inventions only appear after a task has been solved without them, and at least two tasks must share the fragment. A long program whose pieces are known but whose composition is new gets no help unless the composition itself recurs.
- **Vocabulary blow-up.**
  - [code] Each invention adds a production, so the branching factor grows. Unused inventions keep probability mass through pseudocounts (30). The bigram recognition head grows with library².
  - [code] The only brakes are the MDL score (AIC 1.0, structure penalty 1.5) and the 2-task rule.
  - [paper] The memorize baselines, which add whole programs as primitives, do clearly worse in LOGO and towers (PLDI Fig. 7B). Adding without compressing hurts.

---

### 1.10 DreamCoder verification status

**Checked at file:line, cb0e63f:**

| topic | where |
|---|---|
| wake budget and double search | `dreamcoder.py:405-455` |
| job grouping and per-job timeout | `enumeration.py:60-66`, `:115-123`, `:137-178` |
| 1.5-nat bands | `enumeration.py:91-96` |
| OCaml band loop and hit heap | `task.ml:301-402` |
| search order and symmetry stubs | `enumeration.ml:40-79`, `:255-340`, `:408-493` |
| candidate weights | `grammar.ml:66-108` |
| recognition inputs and outputs | `recognition.py:499-531`, `:624-716`, `:1165-1364`; list extractor `domains/list/main.py:150-206` |
| training loop and losses | `recognition.py:807-1088` |
| dream enumeration and filters | `dreaming.py:37-69`, `Dreaming.ml:17-216`, `Helmholtz.ml:55-73` |
| dream inputs | `recognition.py:1328-1364` |
| compressor choice and parameters | `dreamcoder.py:715`, `compression.py:17-186` |
| candidate generation, scoring, acceptance, loop | `compression.ml:24-88`, `:200-216`, `:227-573`, `:734-775`, `:840-843` |
| no library pruning (searched, not found) | `compression.ml` |
| run settings and plotted runs | `official_experiments`, `official_figures` |

**Not checked (read only partly, or not at all):**
- the internals of `beam_costs'` / `n_step_inversion` (`solvers/versions.ml`, not read). The "cheap beam score" description rests on the call sites and the supplement S4.5.3;
- the LOGO and tower CNN extractors;
- the Rust and pypy compressors (not used by the main runs, per `dreamcoder.py:715` and the commands);
- the contents of `EASYLISTTASKS`;
- whether every plotted checkpoint used exactly the command lines shown. `official_experiments` holds several variants per name.

## 2. Stitch (Bowers et al., POPL 2023). Code: `stitch` @ 350804b

**What it does.** A corpus-guided top-down search **synthesizes** one abstraction at a time, with branch-and-bound on an upper bound of compression. It then rewrites the corpus and repeats.

**Code walk.**
- **Search loop.** `src/compression.rs:stitch_search` (944-1138) pops a partial pattern with holes and expands one hole (depth-first hole choice by default) into every syntactic expansion seen at its match locations, plus abstraction variables.
- **Pruning applied to each expansion:**
  - single use (`:1004`, `should_prune_single_use` 1140-1148);
  - **single task**: abstractions used in only one task are dropped unless `--allow-single-task` (`:1009`, 1150-1155);
  - free variables in the body (`:1017`);
  - **upper bound** (`:1027-1035`). The bound is Σ over match locations of max(0, cost(node) − paths × cost(new prim)) (`compressive_utility_upper_bound` 1521-1534);
  - useless or redundant arguments (`:1050-1057`).
- **Utility (MDL style).** Corpus cost reduction computed **per task as the minimum over that task's programs** (`compressive_utility_from_marginals` 1553-1580), minus `structure_penalty` × body size (`noncompressive_utility` 1507-1516).
- **Default costs.** Terminals and variables 100, app and lam 1 (`CostConfig` 369-393).
- **Multistep loop.** `multistep_compression_internal` (1783-1883) runs `iterations` steps, each adding the single best abstraction and rewriting. It stops early when none is found (`:1857-1859`).
- **CLI defaults.** `iterations=3`, `max_arity=2`, `threads=1`, `structure_penalty=1.0` (`:30`, `:76-81`, `:214`).
- **Growth control.** Users must pick `iterations`. No pruning of earlier abstractions.
- **Scope.** Stitch neither enumerates nor solves tasks. `experiments/` holds compression and timing benchmarks only (claims 1-4); I found no solve-rate code.

**Paper numbers [paper]** ([arXiv 2211.16605](https://arxiv.org/abs/2211.16605), §6):
- 3-4 orders of magnitude faster and 2 orders of magnitude less memory than DreamCoder's compressor (Figs. 8-9). Stitch ran on 1 CPU, DreamCoder on 8.
- Compression ratio is ≥ DreamCoder's in LOGO, towers, text and physics, and usually ≥ in lists (Fig. 7). Lists lose sometimes because Stitch cannot learn higher-order abstractions.
- **End-to-end solve rates: none reported.**
- Downstream solving evidence exists only through LILO, which uses Stitch inside a DreamCoder-style loop (§4).

---

## 3. LILO (Grand et al., ICLR 2024). Code: `lilo` @ 7812c49, no license, described only

**What it does.** Per iteration:
1. An LLM proposes programs for each task from language plus example programs.
2. DreamCoder-style enumeration (the recognition model plus the OCaml solver) also searches.
3. Stitch re-derives the library from all solved programs.
4. "AutoDoc" asks an LLM to name and document each abstraction, so the LLM can use it in prompts.

**Code walk.**
- **Library learner**, `src/models/stitch_proposer.py:get_compressed_grammar_mdl_prior_rank` (43-202):
  - **Removes all existing abstractions** from the grammar (`replace_existing_abstractions`, `:77-80`);
  - beta-reduces solved programs back to the base DSL;
  - calls Stitch with `iterations=10`, `max_arity=3` (`config_builder.py:41-45`), `eta_long=True`, `utility_by_rewrite=True`, and **`no_other_util=True`**, which turns the structure penalty off (`:216-223`);
  - adds the returned abstractions and refits weights with one inside-outside pass, pseudocounts 30 (`:163-181`);
  - replaces all frontiers with the rewritten programs.
- **Library size is therefore capped at 10 abstractions at all times, and the library is rebuilt from scratch each iteration [code].**
- Despite the function's name, I saw no reranking of candidate libraries in it (`candidates_per_iteration=1`).
- **AutoDoc**, `src/models/library_namer.py:generate_library_names` (139-):
  - one prompt per abstraction, containing the library so far plus up to 10 usage examples (language and program);
  - 5 samples, max 256 tokens;
  - the first valid parse is taken (`_select_result` 484-488).
- **LLM solver**, `src/models/gpt_solver.py:infer_programs_for_tasks` (39-):
  - `n_queries_per_task` prompts × `n_samples_per_query` samples;
  - optional extra queries with no abstractions;
  - completions are parsed, type-checked and evaluated on the task examples.
- **Templates.**
  - The repo templates contain placeholders (`enumeration_timeout: 10`, `engine: gpt-3.5-turbo`, temperature 0.7) that `config_builder` overrides from the CLI.
  - **Only `template_lilo.json`, `template_dreamcoder.json` and `template_llm_solver.json` exist.** The templates for the ablation arms (`gpt_solver_stitch`, `gpt_solver_stitch_namer`, `..._search`) are not in this commit, and `scripts/` holds only older `stitch_codex` runs.
  - So the Table 1 ablations cannot be regenerated from this commit as is.

**Paper numbers [paper]** ([arXiv 2310.19791](https://arxiv.org/abs/2310.19791), Table 1, §4.1, p. 7). Test solve rate, mean over 3 seeds.

| model | REGEX (500 test) | CLEVR (103) | LOGO (111) |
|---|---|---|---|
| DreamCoder (language-guided, Stitch compressor) | 43.93 | 94.50 | 28.53 |
| LLM Solver (no library) | 76.13 | 88.67 | 32.13 |
| LLM Solver + Search | 76.60 | 96.44 | 37.84 |
| LILO, no search, no AutoDoc | 53.20 | 85.76 | 21.02 |
| LILO, no search | 62.93 | 88.03 | 21.02 |
| LILO | 77.07 | 96.76 | 48.95 |

**Offline test of the final library** (enumeration only, no language, fixed budget; Table 1 lower half):

| library | REGEX | CLEVR | LOGO |
|---|---|---|---|
| Base DSL | 22.00 | 29.13 | 0.90 |
| DreamCoder library | 41.60 | 91.59 | 30.63 |
| LILO library | 64.27 | 92.56 | 41.14 |

- **Adding Stitch abstractions to the LLM without AutoDoc hurt:** −30.60 REGEX, −2.91 CLEVR, −11.11 LOGO, measured as max values (§4.1).
- **Settings [paper and code].**
  - Codex `code-davinci-002` for search: 4 prompts × 4 samples, temperature 0.90. gpt-3.5-turbo / gpt-4 for AutoDoc.
  - Timeouts: REGEX 1000 s, CLEVR 600 s, LOGO 1800 s. Batch 96, on 96-CPU c5.24xlarge.
  - Iterations: 16 for REGEX, 10 for the others. 10k recognition steps per iteration (App. A.4-A.5).
- **Cost [paper].**
  - About 0.8-1.2 M tokens per training iteration.
  - About $1.6-2.2 per iteration at gpt-3.5-turbo prices.
  - One LLM search iteration is said to cost about the same as 48 CPU-hours of enumeration (App. C.1, Table 6).
- **Tasks [paper].** REGEX 491/500, CLEVR 191/103, LOGO 200/111 train/test (Table 3).

---

## 4. AbstractBeam (Zenkner et al., 2024). Code: `AbstractBeam` @ 133a63b, library side

**What it does.** LambdaBeam (a neural, execution-guided bottom-up search with lambdas) plus a DreamCoder-like loop:
- Stitch abstracts solved programs into new DSL operations.
- Synthetic training data is regenerated with the enlarged DSL.
- The policy network is extended with one argument-selector module per new operation.

**Code walk.**
- **Main loop**, `crossbeam/experiment/train_eval.py`. Every `eval_every` = 10,000 steps it:
  - evaluates on the **handwritten training tasks** (`:289-292`);
  - collects up to `top_k=2` shortest solutions per task (`build_compression_programs`);
  - calls `stitch_core.compress(iterations=num_inventions_per_iter, max_arity=invention_arity-1, ...)` (`:307-310`).
- **Note the off-by-one [code]:** `invention_arity=2` in the training config becomes a Stitch `max_arity` of 1. The eval config uses 3, giving 2.
- **Adding operations**, `dreamcoder2lambdabeam.py:build_inventions` (525-606):
  - parses each abstraction into a LambdaBeam operation;
  - **arity-0 abstractions are evaluated and added as new constants** (`:550-563`). The paper does not mention this;
  - single-operation, constant-free abstractions are skipped (`pruning` and `abstraction_refinement`, `:565-566`);
  - duplicates of existing inventions are skipped (`:568-571`);
  - the new operation gets a policy module initialized from its outermost operation's module ("top", `:591`);
  - **the Adam optimizer is re-created, which resets its state** (`:592`);
  - `max_invention` caps the additions per call; the counter resets on every call, so it is **not a cap on total library size** [code]. Nothing ever removes an invention.
- **Synthetic data.** It is regenerated every 10k steps (`dynamic_task_gen`, `:355-371`). The DeepCoder-style exhaustive bottom-up search:
  - runs 300 searches across 30 processes;
  - samples 800 tasks per program weight, weights 3-10, 80% containing lambdas;
  - has a 1000 s timeout **plus 100 s per added operation** (`bottom_up_data_generation.py:206`, `dynamic_time_increase`).
- **Training configs differ between arms [code]** (`configs/train/abstractbeam.py` against `baseline.py`):

| setting | AbstractBeam | LambdaBeam baseline |
|---|---|---|
| `max_search_weight` | 10 | 20 |
| `max_task_weight` | 10 | 15 |
| `timeout` | 100 s | 200 s |
| `shuffle_ops` | True | False |
| `abstraction_refinement` | True | False |

  - The eval configs are identical apart from paths: 100 s per task with 10 s restarts, `use_ur=True`, `invention_arity=3`, `max_invention=99`.
  - The paper says both arms used 100 s per task and the same hyperparameters "other than" lower values for limited compute (§Configurations).

**Paper numbers [paper]** ([arXiv 2405.17514v3](https://arxiv.org/abs/2405.17514)). Handwritten LambdaBeam tasks, 2-fold, 50 test tasks per fold, 5 runs each:

| | LambdaBeam | AbstractBeam |
|---|---|---|
| fold 1 | 50.2 ± 2.0% | 53.6 ± 2.3% (p < 0.05) |
| fold 2 | 36.0 ± 2.5% | 39.6 ± 1.5% (p < 0.05) |
| synthetic tasks, fold 1 / fold 2 | 53.8 / 51.2% | 52.6 / 52.4% (no significant difference) |

- Gains appear only at program lengths where solutions use abstractions; length 7 is the clearest (Fig. 2).
- Mean time on tasks both arms solved: 2.57 s for AbstractBeam against 4.57 s for LambdaBeam.
- Training used 10 iterations on 4 RTX 2080 Ti GPUs.
- **Limitations stated.** Abstractions do not transfer out of distribution. Library learning needs enough repeated structure and enough solved tasks in early iterations. "adding abstractions that are not used and bloat the DSL will shift this balance".

---

## 5. Babble (Cao et al., POPL 2023): paper only (no local clone)

- **Method.** Library learning modulo an equational theory. E-graph anti-unification proposes candidates, and beam-search extraction picks a set of abstractions jointly ([arXiv 2212.04596](https://arxiv.org/abs/2212.04596)).
- **[paper]** Better compression than DreamCoder on its benchmarks while 1-2 orders of magnitude faster (§6.1, Fig. 12). It scales to the 2D-CAD corpora (Table 2: compression ratio 4.07-10.90, 18-133 s).
- **End-to-end solve rates: none.**
- **Limitations stated.** Equational theories must come from domain experts. Anti-unification is incomplete (§8).

## 6. Other library-learning work 2024-2026 with end-to-end ablations: paper only

- **"Library Learning Doesn't"** (Berlot-Attwell et al., NeurIPS 2024 MATH-AI workshop, [arXiv 2410.20274](https://arxiv.org/abs/2410.20274)) [paper]:
  - LEGO-Prover: of more than 20,000 learned lemmas, 1 was reused verbatim once.
  - TroVE (MATH): 15 functions learned; 3 successful reuses in 3,201 questions.
  - A no-reuse ablation **matches or beats** TroVE: count 0.250 vs 0.236, number 0.290 vs 0.258 (Table 2).
  - The gains are attributed to self-correction and self-consistency. A follow-up ([arXiv 2504.03048](https://arxiv.org/abs/2504.03048)) finds that LEGO-Prover does not beat a compute-matched prompting baseline.
- **ReGAL** (Stengel-Eskin et al., ICML 2024, [arXiv 2401.16467](https://arxiv.org/abs/2401.16467)) [paper, abstract]: with CodeLlama-13B, +11.5 points LOGO, +26.1 date understanding, +8.1 TextCraft. Code: github.com/esteng/regal_program_learning.

## 7. Large-scale synthetic task generation

- **DreamCoder dreams:** [code] see 1.4. At most 50,000 behavior-deduplicated enumerated programs per request type per iteration, and 50/50 mixing with replays. No isolated with/without-fantasy ablation exists.
- **AbstractBeam / LambdaBeam data generation:** [code] see 4. Exhaustive bottom-up search over random inputs, regenerated each time the library changes.
- **BARC** (Li et al., 2024, [arXiv 2411.02272](https://arxiv.org/abs/2411.02272)), paper only [paper]:
  - 100-160 human seed programs.
  - 100k / 200k ("ARC-Heavy") / 400k ("ARC-Potpourri") synthetic problems written by GPT-4 and GPT-4o-mini.
  - Llama-3.1-8B-Instruct fine-tuned. Induction: 18.78% at 100k → 38.00% at 400k on the 400-task validation set (Tables 1-2). Ensemble with test-time training: 56.75%.
  - Fig. 7: accuracy rises with more synthetic data and saturates in the number of seeds.
- **re-ARC** (Hodel, [arXiv 2404.07353](https://arxiv.org/abs/2404.07353)), paper only: 400 hand-written generators, one per ARC training task. No training results in the paper.
- **CodeIt** (Butt et al., ICML 2024, [arXiv 2402.04858](https://arxiv.org/abs/2402.04858)), paper only: prioritized hindsight relabeling; 15% of the ARC evaluation tasks (abstract). Ablation numbers were not checked in this pass.
- **SOAR** (Pourcel et al., ICML 2025, [arXiv 2507.14172](https://arxiv.org/abs/2507.14172)), paper only: an LLM fine-tuned on its own search and refinement traces; 52% of the ARC-AGI public test set (abstract). Ablations were not checked in this pass.
- **RobustFill / DeepCoder random program generation:** not checked in this pass.

---

## 8. Three caveats that matter most for REI

1. **DreamCoder's ablations were not equal-compute in training.**
   - [code] The full model searches each training task twice per iteration (generative grammar plus recognition grammar); each ablation searches once.
   - [code] Timeouts are per job of tasks sharing a grammar, not per task.
   - [code] The "no library" arm is a different intervention in lists than in the other four domains.
   - Test-time budgets are equal: 600 s, 1 CPU per task.
   - Read the gaps in 1.7 as upper bounds on each mechanism's effect under equal compute **[inference]**.
2. **No system here bounds library growth well, and the measured end-to-end gains from libraries are modest or conditional.**
   - DreamCoder: MDL score plus the 2-task rule, no pruning.
   - Stitch: a fixed iteration count.
   - LILO: rebuilds at most 10 abstractions each iteration with no structure penalty.
   - AbstractBeam: per-call caps, no removal.
   - Measured gains: AbstractBeam +3.4 / +3.6 points and only in-distribution. LILO's abstractions hurt the LLM without AutoDoc. TroVE and LEGO-Prover show almost no reuse.
3. **The strongest synthetic-data gains are LLM-era and not enumerative.** BARC's 400k problems give 38% induction against 18.8% at 100k.
   - DreamCoder's dream data is coupled to the current library and filtered by behavioral deduplication.
   - Its effect is entangled with the recognition model and has no isolated measurement.
   - For a bottom-up deterministic synthesizer, the reusable idea is AbstractBeam's: regenerate training data from the current DSL after every library change. The cost is extra generation time per added operation: [code] +100 s per operation.
