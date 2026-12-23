# C. Cost-guided and probabilistic search, pruning, decomposition, multiple inputs, loops

Literature check for REI's three problems: (P1) search explosion as the vocabulary grows, (P2) tasks with several
inputs and text, (P3) long programs built from known pieces.

**Method (changed mid-task on the owner's instruction).** The report is based on the code. Papers and READMEs are
treated as claims to check against it. Four local clones under `D:/Repos/arena/` were read with Read/Grep/Glob only:
no git commands, nothing run, no checkpoints or pickles opened, no benchmark tasks or solutions read.

| clone | pinned commit | language |
|---|---|---|
| `exedec` | ef046ce | Python/JAX |
| `Probe` | 4d1d43d | Scala |
| `DeepSynth2` | ca8451e | Python (Heap Search, Bee Search, Eco Search) |
| `hysynth` | f839739 | Python. No license: described here, not copied |

Line numbers refer to those working trees. Ablation numbers come from the papers, are marked **[paper]**, and were
checked against the arXiv/ar5iv HTML linked next to them. Anything marked **[inference]** is my reading, not a claim by
the authors. Mechanisms with no local clone are marked **paper only** and kept brief.

---

## 1. Learned decomposition into subgoals: ExeDec (Shi et al., ICLR 2024)

Paper: https://arxiv.org/abs/2307.13883 (HTML: https://ar5iv.labs.arxiv.org/html/2307.13883). Code: https://github.com/google-deepmind/exedec, local commit ef046ce.

### What it does
ExeDec uses two Transformers. A *SpecDecomposer* reads the current specification and predicts the next subgoal: the
intermediate output, one per example. A *Synthesizer* reads the current inputs and that subgoal and predicts one
program step. That step is executed, the specification is updated, and the loop repeats. A single beam search runs
over the whole multi-step process. The "no-subgoal ablation" (`--prediction_type=joint`) drops the SpecDecomposer, so
the Synthesizer predicts the next step straight from the remaining specification.

### How the code works (`spec_decomposition/end_to_end_predict.py`)
- **Models** (`load_spec_decomposer_model` l.423–486, `load_synthesizer_model` l.489–554). Both are
  `DecomposeAttentionTransformer` encoder-decoders with relative attention. Defaults: embedding 512, MLP 1024, 3 layers,
  4 heads (l.90–97). Decoding is autoregressive. `SLOW_DECODE=True`, and fast decoding raises `NotImplementedError`
  (l.140, 393).
- **What the models see.**
  - *RobustFill*: the original input string per example, plus the *remaining* output (the part of the target output
    not yet produced).
  - *DeepCoder*: the whole program state per example, written as `x0 = [..] | x1 = .. | ...` (input variables plus
    every intermediate variable produced so far), plus the *final* output, which never changes (`split_outputs`
    l.729–735; `join_inputs` l.741–768).
  - *Outputs*: the SpecDecomposer emits one subgoal string per example, separated by `|`. The Synthesizer emits the
    tokens of one statement (DeepCoder) or one concatenated expression (RobustFill).
- **Search** (main loop l.1061–1368; beam in `decode.py` l.196–441).
  - One global beam of `beam_size` items (default 10, l.132). Each model call expands every live item and keeps the
    top-B by *cumulative* log-probability, with brevity penalty `alpha=0` (l.404).
  - Scores carry across steps and across the two models, so step-level alternatives from different histories compete
    in one beam.
  - Items that finish or become invalid leave the live set but keep their scores in the "finished" set
    (`decode.py` l.383–406).
  - *There is no other backtracking*: a lost alternative is gone. **[inference from code]**
- **Step execution and checks** (l.1225–1297, with `use_execution=True` as the default).
  - Every predicted step is parsed (`process_and_decode_program` l.799–820) and run on all examples (`run_program`
    l.822–850). A parse failure or runtime error makes the item invalid, gives it score −1e7, and marks it finished.
  - *RobustFill*: the executed output (not the predicted subgoal) must be a prefix of the remaining output, or the item
    is invalid. The remaining output becomes `output[len(part):]` (l.714–728).
  - *DeepCoder*: the executed result is appended to the state as a new variable (l.1252–1257). **The code never checks
    that the executed result equals the predicted subgoal.** The item is "last step" when the executed result equals the
    final output (l.735).
  - The SpecDecomposer's subgoal is validated only for format: the right number of `|`-separated parts, not all empty,
    and parseable as a DeepCoder value (l.687–700). **[code fact; the paper describes subgoals as guiding the
    synthesizer, and this check is weaker than "verify the subgoal"]**
- **Duplicate detection** (`discard_repeat_functionality`, default True, l.1268–1276). Each beam item's full execution
  trace on the spec inputs is computed. For DeepCoder this is the string of the whole program state. If a
  higher-scored item already has the same trace, the earlier-indexed item is marked invalid. This is observational
  equivalence *inside the beam* on the given examples only.
- **Step limit**: 20 steps for RobustFill. For DeepCoder it is `MAX_NUM_VARIABLES (10) − number of inputs` (l.1062–1064).
  There is no wall-clock limit; the budget is the beam size times the number of steps.
- **Success criterion** (l.1372–1389): a final program counts as solved if its outputs equal the *same* I/O examples it
  was given (`program_outputs == decoded_outputs`). No held-out examples are used. **[code fact; worth knowing when
  comparing with REI, which may score on held-out examples]**
- **Several inputs** (DeepCoder only). The initial program is `x0 = INPUT | x1 = INPUT ...` (l.1018–1026), and the
  number of inputs is read from the count of `|` in the input string (l.987–988). Inputs are just more variables in the
  state the model reads. Nothing in the search handles them specially.
- **Loops and lambdas**: none are built. Lambdas are fixed tokens in the DeepCoder DSL (`(+1)`, `(*2)`, `(>0)`,
  `(+)`, `(min)` and others), passed to `Map`, `Filter`, `Count`, `ZipWith` and `Scanl1`
  (`tasks/deepcoder/deepcoder_dsl.py` l.633–706).

### Training data (code)
- **DeepCoder generator**: `tasks/deepcoder/sample_random.py::sample_programs_experiment` l.314–446 and
  `_get_programs_of_length` l.214–305, called from `tasks/deepcoder/dataset/write_data.py::generate_tasks_for_experiment`
  l.213–285.
  - It is an *exhaustive, depth-first enumerator* over statements, with random early stopping at 0.0, 0.7 or 0.9 by
    length (l.358–376).
  - It rejects dead code, redundant code, duplicate outputs and constant outputs.
  - It keeps one program (the first found, shortest lengths first) per tuple of outputs on the example inputs
    (observational equivalence, l.297–303).
  - It drops any test program that a *shorter* train-distribution program matches on the examples (l.395–405).
  - Each task has 1 to `max_program_arity`=2 inputs (write_data l.222), 3 examples, list length ≤5, and integers in
    [−50, 50] (`run_data_generation.sh`).
- **Splits** (code matches the paper):
  - `LENGTH_GENERALIZATION`: train on lengths 1–4, test on 5.
  - `COMPOSE_DIFFERENT_CONCEPTS`: train programs are all first-order+Map or all higher-order-without-Map; test programs
    mix both.
  - `SWITCH_CONCEPT_ORDER`: the order of the two groups is reversed between train and test.
  - `COMPOSE_NEW_OP`: Scanl1 appears only in length-1 training programs (25% of the training data, write_data
    l.260–278); test programs contain Scanl1 composed with other operations.
  - `ADD_OP_FUNCTIONALITY`: in training, Scanl1 uses only `(-)` or `(min)`; at test it uses `(+)`, `(*)` or `(max)`.
- **Decomposition training examples** (`write_data.py::serialize_decomposition_examples` l.167–210). Each statement of
  a ground-truth program yields one example: (state before the step, final outputs, the step's outputs, the step's
  text). Corrupted subgoals for robustness training exist but are off by default (`corruption_rate` 0.0).
- **Scale** (`run_*_training.sh`, data-generation comments): 500K steps × per-device batch 16 × 8 devices, about 64M
  programs. Learning rate 2e-4, dropout 0.1, 5 seeds (10–50). Paper: 8 TPU v2, about 1 day (RobustFill) and about
  5 h (DeepCoder) per model **[paper, App. E]**.
- **RobustFill**: 4 examples, input length ≤20, 128 shards × 500K programs (`run_data_generation.sh`). I did not read the
  RobustFill sampler line by line.

### Code vs paper
1. DeepCoder subgoals are never checked against execution (see above). The subgoal only conditions the Synthesizer.
2. Success means consistency with the given examples. There is no generalization test.
3. Search is a plain global beam (B=10) with execution-based invalidation and in-beam deduplication. There is no
   tree search and no re-expansion of discarded alternatives.
4. Test programs that a shorter training program matches are removed, which makes the test splits "harder by
   construction" (sample_random l.395–405). This is not prominent in the paper.
5. In `run_deepcoder_end_to_end_predict.sh`, the `synthesizer_max_program_cross_embed_distance` expression refers to
   `max_program_length` before it is defined. It is a minor script bug with no effect on the main path **[inference]**.

### Ablation at the same budget [paper, Table 2, beam 10, 1,000 test tasks per split, mean of 5 seeds, https://ar5iv.labs.arxiv.org/html/2307.13883]

| | RobustFill NoGen | RobustFill GenAvg | DeepCoder NoGen | DeepCoder GenAvg |
|---|---|---|---|---|
| ExeDec | 95.5 | 87.0 | 61.2 | 23.1 |
| No-subgoal ablation (joint) | 94.9 | 80.2 | 64.7 | 18.1 |
| Transformer baseline (whole program) | 90.9 | 42.4 | 53.6 | 5.7 |
| Latent Programmer | 76.1 | 33.7 | 46.5 | 3.5 |

- At beam 1: ExeDec GenAvg is 73.1 (RobustFill) and 8.4 (DeepCoder) **[paper]**.
- Most of the gain over the baseline comes from *step-by-step execution*, which the joint ablation also has. Explicit
  subgoals add about 5–7 points on generalization and *lose* 3.5 points on in-distribution DeepCoder. **[inference from
  the paper's numbers]**

**Limitations [paper §7]**: needs ground-truth decompositions in the training data; decomposes line by line; predicts
subgoals as token sequences, which may not scale to complex objects. The LLM variant (PaLM 2, few-shot, programs of
length ≤3) is in `run_llm_experiment.py`; I did not inspect it.

**For REI [inference]**: the transferable part is cheap. Execute each step, carry the new value forward as a variable,
and deduplicate on execution traces. Learned subgoal prediction is the expensive part and adds a few points on top.

---

## 2. Just-in-time learning of a probabilistic grammar: Probe (Barke, Peleg, Polikarpova, OOPSLA 2020)

Paper: https://arxiv.org/abs/2010.08663 (HTML: https://ar5iv.labs.arxiv.org/html/2010.08663). Code: https://github.com/shraddhabarke/probe, local commit 4d1d43d.

### What it does
Probe runs bottom-up enumeration in order of integer cost, where cost = round(−log2 p) per grammar rule. While it
searches, it collects *partial solutions*: programs that satisfy some but not all examples. It raises the probability
of every rule appearing in them and restarts the search with the new costs.

### How the code works
- **Entry**: `ProbeMain.runBenchmarks` calls `Main.synthesize(file, sizeBased=true, probBased=true, cegis=false)`.
- **Same code path for the ablation.** `sizeBased=true, probBased=false` gives plain size-based enumeration with
  uniform costs and no updates; `sizeBased=false` gives the height-based `Enumerator` (`Main.scala` l.59–63). The
  paper's Probe-versus-size ablation is therefore a one-flag difference in one code path: a clean ablation
  **[code fact]**.
- **Timeout and success** (`Main.synthesizeTask` l.59–87): `timeout: Int = 600` seconds by default. A program succeeds
  when its value on every example equals the output.
- **Cost-ordered enumeration** (`enumeration/ProbEnumerator.scala`).
  - `costLevel` increases by 1 at each level. For each grammar rule (`BasicVocabMaker.probe_init` l.136–153): a leaf
    is emitted if its cost equals the level; an operator with root cost c < level gets children whose costs sum to
    level − c.
  - Child cost tuples come from `ProbCosts.getCosts`, which takes every permutation of combinations of bank costs that
    sum to the target. Children come from `bank: Map[cost, programs]` (`ProbChildrenIterator.scala`).
  - The bank holds only observationally unique programs.
- **Duplicate detection** (`enumeration/OEValuesManager.scala::InputsValuesManager`). A program is kept if its list of
  values on *all current examples* is new, using one global `HashSet[List[Any]]` across types. Programs that throw
  are discarded (l.86–92).
- **Grammar keys** (`ProbUpdate.getAllNodeTypes` l.30–36): an operator is keyed by its AST class. Literals and
  variables are keyed by (class, literal text). So each constant and each input variable has its own weight, and
  SyGuS nonterminals are collapsed to types.
- **Several inputs**: each SyGuS function parameter becomes a variable leaf with its own learnable weight
  (`SygusFileTask` l.42). Nothing else is special.
- **Partial solutions and the update** (`ProbUpdate.update` l.98–124, called at each level change from
  `ProbEnumerator.changeLevel` l.114–137).
  - For each program enumerated at the finished level, fit = (examples passed) / (total examples).
  - If fit > 0 *and its exact set of passed examples has not been seen before* (`cacheCost` keyed by that set), it is
    a partial solution. Because enumeration is in cost order, this is the paper's "first cheapest" selection.
  - Every rule key R occurring in it is updated `probMap(R) := probMap(R)^(1-fit)`, guarded by
    `if !fitMap.contains(R) || fitMap(R) > (1-fit)`.
- **Restart** (`changeLevel` l.121–133).
  - Every `2*timeout` levels, where `timeout = 3 * priors.head._2` (the initial uniform cost C, so every 6·C levels,
    matching the paper's 6·C), and *only if at least one new partial solution was found in that phase*.
  - On restart: `updatePriors` normalizes `probMap` and sets cost = round(−log2 p) with minimum 1 (l.126–141).
    `resetEnumeration` clears the bank, the OE set and the cost level (l.65–75). **Restarts throw away all enumerated
    programs.**
  - Side effect: each restart appends the new priors to `motivating.txt` (l.37, 127).
- **CEGIS variant** (SyGuS with logical spec): on a counterexample, examples are added and enumeration restarts
  (l.164–199). Not used for PBE.

### Code vs paper [paper formula from ar5iv §5.2]
1. The paper defines p(R) = p_u(R)^(1−Fit)/Z, with p_u uniform and Fit the best fit among partial solutions containing
   R. The code instead raises the *current* `probMap(R)`, which was already updated and normalized at earlier restarts,
   so updates *compound* across phases. Its guard compares a stored *probability* (`fitMap(R)`) with `1 − fit`, which
   are different quantities. **[inference from code]** In effect a rule's weight can be raised several times, and the
   "max fit" bookkeeping is not what the paper describes.
2. Literal constants and input variables are separate keys, so Probe learns *which constant* and *which input* are
   useful. The paper mentions this only briefly.
3. The repo also contains `PCFGCompute.scala` and commented-out lines in `ProbEnumerator` (l.50–51) that load
   LLM-derived priors from `completions/*.json`. This is the HySynth string-domain hook (section 4).

### Ablation at the same budget [paper, §6.2, Fig. 13; 10-min timeout; https://ar5iv.labs.arxiv.org/html/2010.08663]

| suite (n) | Probe | size-based | height-based |
|---|---|---|---|
| String (82) | 48 | 42 | 9 |
| String, extended grammar (70) | 25 | 9 | 1 |
| BitVec (27) | 21 | 20 | 13 |
| Circuit (31) | 22 | 22 | 22 |
| All (210) | 116 | 93 | 45 |

- Against other solvers on 140 benchmarks (§6.4, Fig. 15): Probe 91, EuPhony 50, CVC4 107. CVC4's solutions are larger
  and overfit more **[paper]**.
- Partial-solution selection ablation (§6.3, Fig. 14): "all partial solutions" is worst, and solves 0 Circuit tasks
  **[paper]**.

**Scaling [paper + inference]**: the gain grows with grammar size. On the extended string grammar Probe solves 25
against size-based 9; on the small Circuit grammar it ties and is slower because of restart overhead. The guidance is
only as good as the partial solutions; tasks where no small program passes any example get no signal. No training
data, no model, no compute beyond search.

**Stated limitations [paper]**: no condition abduction (EuPhony BitVec benchmarks excluded); slower on small grammars;
cost rounding only approximates likelihood order.

---

## 3. Cost-ordered enumeration from a learned PCFG: Heap Search, Bee Search, Eco Search (DeepSynth / DeepSynth2)

- Papers: Heap Search, https://arxiv.org/abs/2110.12485 (AAAI 2022). Bee Search, https://arxiv.org/abs/2310.04327
  (Ameen & Lelis, JAIR 77, 2023). Eco Search, https://arxiv.org/abs/2412.17330 (AAAI 2025; arXiv extended version).
- Code: https://github.com/SynthesisLab/DeepSynth, local DeepSynth2 commit ca8451e. The Eco Search paper cites the
  `jair_rerun` branch for its experiments, which is not the commit read here.

### What it does
A neural network maps the I/O examples to a probabilistic grammar. An enumerator then lists programs in
(near-)decreasing probability: cost = −log p, summed over rules.
- *Heap Search*: top-down, with one heap per nonterminal plus successor links.
- *Bee Search*: bottom-up best-first over "cost tuples", never builds a program costlier than the solution.
- *Eco Search*: bottom-up with per-nonterminal banks, shared per-derivation queues and bucket queues, giving constant
  delay per program for integer costs.

### How the code works
- **Driver**: `examples/pbe/solve.py`.
  - `--search` default is `cd_search`, which is Eco Search with k=20 (`SEARCH_ALGOS` l.58–68).
  - `--timeout` defaults to 300 s (l.109).
  - Runtime pruning `-p {dfta, obs-eq}` is off unless given (l.70, 112–118, `setup_filters` l.212–233).
  - The solver (`synth/pbe/solvers/pbe_solver.py::PBESolver.solve` l.73–104) checks each enumerated program on all
    examples. The timeout is checked per enumerated program.
- **Duplicate detection** (`synth/filter/obs_eq_filter.py::ObsEqFilter` l.10–39). This is optional. When on, it keys
  on the tuple of outputs on the spec inputs, per type, and rejects any program that is `None` on an input.
  - **Without `-p obs-eq` there is no observational-equivalence pruning at all** in the current driver.
  - The older `evaluate_deprecated.py` (l.410–438) called `enumerator.merge_program` on output collisions.
  - **[code fact; affects comparisons with Probe-style bottom-up search, which always deduplicates]**
- **Costs.**
  - Eco Search: rule cost `-int(log(p) / 1e-5)` (`constant_delay.py::enumerate_prob_grammar` l.436–447).
  - Bee Search: `int(-log(p) * 100)` (`bee_search.py::enumerate_prob_grammar` l.274–285).
  - *The two searches discretize costs at different precisions (1e-5 against 1e-2)*, so Bee Search sees more ties.
    **[inference: a possible confound in comparisons at this commit]**
- **Eco Search internals** (`constant_delay.py::CDSearch`).
  - Each nonterminal S has a heap of `Derivation(cost, combination index, rule)`.
  - Each tuple of argument nonterminals has a `CDQueue` (bucket queue, `constant_delay_queue.py`) of `CostTuple`s, i.e.
    vectors of cost *indices* into each argument's sorted cost list.
  - Programs are produced per cost index (`query` l.333–395, `query_derivation` l.259–331) and memoized in
    `_bank_nt[S][cost_index]`, so subprograms are reused.
  - The bucket width M is set from the actual spread of costs per nonterminal (`__compute_bounds__` l.198–232), giving
    the O(1) delay result.
  - Successor generation increments one coordinate of the cost tuple, with a "frugal" de-duplication rule
    (l.301–316).
- **Heap Search** (`heap_search.py::HSEnumerator`): per-nonterminal heaps seeded with the max-probability program per
  rule (l.115–191). The successors of a popped program change one argument to its next-best (l.207–238).
- **Model** (`examples/pbe/model_loader.py::MyPredictor` l.21–60).
  - Pipeline: IO encoder, token embedding, 1-layer LSTM, 2-layer MLP, then `DetGrammarPredictorLayer`
    (`synth/nn/det_grammar_predictor.py`).
  - The output layer predicts log-probabilities for a *bigram* grammar: rules conditioned on parent and argument
    position (`cfg_bigram_without_depth`).
  - Defaults: hidden 512, encoding 512, batch 16, 1 epoch, learning rate 1e-3, weight decay 1e-4 (model_trainer
    l.60–95).
- **Several inputs** (`det_grammar_predictor.py` l.166–190): *all variables together get a fixed probability mass of
  0.2 (`--var-prob`), split uniformly.* The network cannot express "use input 2, not input 1". **[code fact; relevant to
  REI's P2]**
- **Training data** (`examples/pbe/dataset_generator.py`, `synth/pbe/task_generator.py::reproduce_dataset`
  l.269–400).
  - Random programs are sampled from a uniform PCFG with depth ≤ max depth (default 5, size 1,000 tasks).
  - The generator *fits its type requests, number of examples, list lengths, element values and max depth to a
    reference dataset given by `--dataset`* (l.307–357). With `--uniform` off, it also fits the sampling PCFG to that
    dataset's *solutions* (l.379–395).
  - **[code fact; which dataset the papers passed is not visible here. If it was the evaluation set, the training
    distribution of type signatures (including the number of inputs) mirrors the test set.]**
- **Loops/lambdas**: the DreamCoder list DSL includes `fold`/`unfold`/`map` as primitives with lambda arguments built
  from the grammar. The DeepCoder DSL has fixed lambdas, as in ExeDec.

### Ablations / same-budget comparisons [paper]
- **Heap Search paper** (§6.2, Fig. 7, Table 1; 137 DreamCoder `int list → int list` tasks; 100 s; ≤1M programs;
  https://ar5iv.labs.arxiv.org/html/2110.12485):
  - Solved: Heap Search 97, A* 85, Threshold 83, SQRT sampling slightly below A*.
  - Throughput: Heap 38,735 programs/s, A* 6,071 programs/s.
  - Model: GRU(10) + 3-layer MLP trained on 10,000 random tasks for 1 epoch. Neural query time is excluded from the
    timeout.
- **Eco Search paper** (Table 3; 5 seeds; 300 s; FlashFill 205 tasks, grammar 27–28 rules; DeepCoder 792 tasks, 1,320–1,383 rules; model trained 10 epochs on 1,000 synthetic programs; https://arxiv.org/html/2412.17330):

| algorithm | FlashFill solved (mean, min–max) | DeepCoder solved |
|---|---|---|
| Eco Search | 129.6 (127–133) | 633.4 (620–646) |
| Eco, no bucketing | 124.6 | 626.0 |
| Bee Search (re-implementation) | 106.8 | 435.4 |
| Heap Search | 76.4 | 563.8 |

  - Ingredients: per-nonterminal structures with frugal expansion add +17.8 (FlashFill) and +190.6 (DeepCoder) tasks
    over Bee Search; bucket queues add +5.0 and +7.4.
  - Grammar scaling (§5.2): Bee Search slows 2.2× from 4 to 16 nonterminals, Eco Search 1.3×. Heap Search is 3–5×
    slower than Eco Search on rule scaling.
  - Stated limitations (§5.3):
    - All three searches are implemented in Python.
    - Bee Search is a re-implementation.
    - **The learned priors are close to uniform**: mean solution cost 22.4–25.1 against 22.5 under a uniform grammar on
      FlashFill.
    - Runs are sequential.
- **Bee Search's own paper** (JAIR): I could not extract its numbers. The PDF did not parse and the arXiv HTML build
  failed (https://arxiv.org/html/2310.04327). Its abstract claims gains over Probe/Bustle-style search with larger DSLs
  and a tie with simpler ones **[paper abstract]**.

**For REI [inference]**:
- In Eco Search's own runs, the enumeration order is worth about 20–70% more solved tasks at a fixed 300 s, even with
  near-uniform priors. Most of that gain is engineering (memoized per-nonterminal banks, cheap successor generation),
  not better probabilities.
- The order gains are measured *without* observational-equivalence pruning by default; REI's bottom-up enumerator
  already deduplicates.
- The fixed 0.2 mass for variables shows that this line of work does not address the choice between several inputs.

---

## 4. LLM-derived PCFG guiding search: HySynth (Barke et al., NeurIPS 2024)

Paper: https://arxiv.org/abs/2405.15880 (HTML: https://arxiv.org/html/2405.15880v2). Code: https://github.com/shraddhabarke/hysynth, local commit f839739, **no license**. The code is described here, not copied.

### What it does
Sample about 100 GPT-4o completions per task in the target DSL. Count rule uses in those completions and turn the
counts into a smoothed PCFG, then into integer costs. Run an existing bottom-up synthesizer with those costs:
- Probe for String;
- TF-Coder for Tensor;
- a custom transform+filter synthesizer for ARC.

### How the code works
- **ARC cost estimation** (`compute_pcfg.py`).
  - `processtask` (l.46–80) parses the task's GPT-4o generations from
    `dsl/v0_3/generations/gpt4o_20240514/<task>_valid_programs.txt` (only programs that parsed).
  - Counting: `t_extract_rules_from_ast` / `f_extract_rules_from_ast` count transform, filter and token uses (l.136–169,
    270–308).
  - `compute_probabilities` (l.172–189) normalizes counts to frequencies.
  - Smoothing: `laplace_smoothing_transforms` (l.191–215) and `laplace_smoothing_for_filters` (l.310–341, called with
    alpha=1) add α=1 *to those already-normalized frequencies*: (p + 1)/(Σp + n). Results are rounded to 2 decimals.
  - **[inference from code]** With 13 transform rules, a rule used in every completion gets about 2/14 and an unused
    rule 1/14, so the LLM signal is compressed to at most a 2:1 ratio, about one nat of cost difference. For the filter
    categories the denominator sums keys that the counting step never produces, so these "probabilities" are not
    normalized. `Not`/`And`/`Or` are never counted.
- **ARC cost conversion** (`run_synthesize.py::compute_costs` l.89–134): cost = −ln p (natural log), rounded half-up.
  Missing probabilities get cost 1.
- **Is the guidance applied?** **In `run_synthesis` the call is commented out (`#compute_costs(taskNumber)`, l.154).**
  As checked in, the ARC runner enumerates with default sizes, i.e. *unguided*. The batch loop that writes results
  (l.403–416, inside a string literal) writes `unguided_arc.csv`. **[code fact; the guided ARC configuration used for
  the paper is not reproducible from this commit without editing it]**
- **ARC search** (`run_synthesize.py::run_synthesis` l.153–365). This is a *divide-and-conquer* synthesizer, relevant
  to P3.
  1. `TSizeEnumerator` enumerates transforms by size, with observational equivalence on the serialized transformed
     graphs (`OEValuesManager.py::ValuesManager.is_representative` l.20–39).
  2. Each transform is credited with the output pixels it gets right on each training pair.
  3. Once the union of transforms covers every output pixel, a greedy set cover picks a minimal transform set
     (l.290–331).
  4. For each chosen transform, `synthesize_filter` enumerates filters (`FSizeEnumerator`) until one selects exactly
     the input objects that the transform must apply to (l.212–223, 333–365).
  - Filter results are cached per transform.
  - The `timeout` parameter of `synthesize_filter` is unused, and the main loop has no time limit. The paper's
    10-minute limit must come from an outer harness not present here. **[inference]**
- **TF-Coder costs** (`tf_coder/tfcoder_pcfg_modified.py` l.256–276): Laplace smoothing (α=1) on *raw counts*, then cost
  = round(−log2 p). This is the textbook version; the ARC path differs.
- **String domain**: costs for Probe come from completions JSON via `PCFGCompute.scala` in the Probe repo (section 2).

### Ablations [paper, §4.2, Fig. 4–5; 299 tasks = Arc 160 + String 70 + Tensor 69; 10 min including LLM sampling; GPT-4o, 100 samples]
- Overall solved: HySynth 58%, unguided search 40%, LLM sampling alone 6%. Tensor: 96% guided; GPT-4o alone 0.
- Samples used to fit the PCFG (10/20/50/100): Arc and Tensor differ by ≤2 tasks; String loses 9 tasks with 10
  samples.
- A "binary surrogate" (allowed or not allowed) does worse than unguided search on Arc and Tensor.
- Arga's reported 57 Arc tasks reproduced as 51 on the authors' hardware.
- Per-domain counts for Probe, TF-Coder and unguided search appear only in plots.
- **[paper limitations §4.3]**: each new DSL needs a synthesizer; LLM cost; many irrelevant operators can make guided
  search slower than unguided; possible contamination.

**For REI [inference]**:
- The LLM signal can be very weak after the ARC smoothing and still help. That suggests the gain comes mostly from
  pruning operators the LLM never uses, not from fine-grained ordering.
- The transform/filter set-cover decomposition is a concrete, symbolic way to build long programs from pieces (P3).
  It is independent of the LLM.

---

## 5. Version-space / deductive pruning: FlashMeta / PROSE (Polozov & Gulwani, OOPSLA 2015). Paper only

- **What it does**: the DSL designer writes *witness functions* (inverse semantics) per operator. The synthesizer
  propagates the output spec top-down into subspecs for subexpressions and stores all consistent programs in a version
  space algebra.
- **Ablation**: not checked. The paper (https://www.microsoft.com/en-us/research/wp-content/uploads/2016/12/oopsla15-pbe.pdf)
  did not parse, and I found no same-budget comparison against enumeration in accessible text.
- Indirect evidence: in Blaze's evaluation, PROSE took 113.13 s on average and solved 36/39 matrix tasks, where Blaze
  solved 39/39 at 3.35 s (section 6).
- **Training**: none.
- **Code**: PROSE SDK (binary, Microsoft).
- **Limitations**: witness functions are hand-written per operator. Version spaces blow up when many substrings or
  intermediate values are consistent (Blaze §7.3).

## 6. Abstraction-refinement / conflict-driven / type pruning. Paper only

- **Blaze** (Wang, Dillig, Singh, POPL 2018; https://ar5iv.labs.arxiv.org/html/1710.07740).
  - Mechanism: finite tree automata over abstract values; spurious programs refine the abstraction.
  - Same-budget results **[paper, Fig. 20 and 22]**:
    - Strings (108 SyGuS tasks, 10-min timeout): Blaze 90 solved, 0.49 s average. CFTA (the same automaton without
      abstraction, i.e. the clean ablation) 56 solved, 73.91 s. ENUM-EQ 54. FlashFill 87.
    - Matrix (39 tasks): Blaze 39, Prose 36, ENUM-EQ 38, CFTA 27. Speedups 262× over CFTA and 90× over Prose.
  - Programs average 25 AST nodes (strings) and 16 (matrix).
  - Limitations: no let-bindings; lambdas treated as constants; abstract domain must be decidable.
  - Code: not stated in the excerpt.
- **Synquid** (Polikarpova et al., PLDI 2016; https://ar5iv.labs.arxiv.org/html/1510.08419; code
  https://bitbucket.org/nadiapolikarpova/synquid/).
  - Mechanism: refinement-type-directed synthesis.
  - Results **[paper, Table 1]**: all 64 benchmarks solved. Without MUSFix 37/64 time out; without round-trip checking
    33/64 time out (2-min limit). Largest output: binary heap constructor, 246 AST nodes.
  - Needs logical specs and user-supplied component signatures.
- **Neo** (PLDI 2018), **Morpheus** (PLDI 2017), **SyPet**, **Trinity**: not checked. No arXiv HTML was available and
  time went to the code. No numbers are reported here.

## 7. Divide-and-conquer and subgoal work beyond ExeDec. Paper only, brief

- **TIIPS** (Zenkner, Sesterhenn, Bartelt; arXiv 2505.14744, ECML PKDD 2026; https://arxiv.org/abs/2505.14744).
  - Interleaves transduction (predict outputs) and induction (synthesize programs) cooperatively.
  - Claims to beat baselines on 3 PBE domains. Numbers were not extracted.
- **EUSolver / DryadSynth**: not checked.
- **HySynth's ARC synthesizer** (section 4) and Probe's partial solutions are the two code-verified forms of "solve
  subsets of the examples, then combine".

## 8. Multiple input arguments

Code-verified:
- **ExeDec** (DeepCoder): inputs are state variables `x0..`, with 1–2 per task in the data (`max_program_arity=2`).
- **Probe**: each parameter is a separately weighted leaf, and partial solutions can raise one input's weight.
- **DeepSynth**: variables share a fixed 0.2 mass uniformly.

Paper only:
- **LambdaBeam** (https://ar5iv.labs.arxiv.org/html/2306.02049): tasks have 1–3 inputs; no breakdown by number of
  inputs is reported.
  - LambdaBeam with restarts solved 67.2/100 handwritten tasks at 10 min. Model about 13M parameters, about
    1 week on 8 V100, about 6.5M synthetic tasks.
  - Code: https://github.com/ellisk42/LambdaBeam (local clone exists but was not read in this pass).
  - **No paper in this group reported solve rate as a function of the number of inputs.** That is a gap REI could fill.

## 9. Loops and recursion. Paper only

- **Burst** (POPL 2022; https://ar5iv.labs.arxiv.org/html/2107.06253): bottom-up synthesis of recursive programs with
  angelic execution. 43/45 solved from I/O examples, 43 from reference implementations and 41 from logical specs
  **[paper intro]**. Timeouts and ablation numbers are not in the excerpt read.
- **λ², Myth, Escher, SyRup**: not checked beyond the Synquid comparison table. There, λ² took 231 s on "list remove
  duplicates" against Synquid's 0.36 s **[paper, Synquid Table 2]**.
- **Code-verified lambdas**: DeepCoder-style DSLs (ExeDec, DeepSynth) use a fixed menu of lambdas. DreamCoder's DSL in
  DeepSynth has `fold`/`unfold` as primitives.

---

## Verification status (as of this pass)

**Checked in code** (file:line at the pinned commit, given in the sections above):
- **ExeDec**:
  - the beam, step execution, prefix check, deduplication, step limit and success criterion
    (`end_to_end_predict.py`);
  - the DeepCoder generator and splits (`sample_random.py` l.214–446; `write_data.py` l.167–285);
  - training and eval flags (`run_deepcoder_*.sh`, `run_data_generation.sh`).
  - The README (l.152–153) confirms that the paper's "CombinedModel" (no-subgoal ablation) is `JointModel`, i.e.
    `--prediction_type=joint`.
- **Probe**: the update, restart, OE, cost enumeration, ablation flag and timeout (`ProbEnumerator.scala`,
  `ProbUpdate.scala`, `ProbChildrenIterator.scala`, `ProbCosts.scala`, `OEValuesManager.scala`, `Main.scala`).
- **DeepSynth2**: driver defaults, the OE filter, Eco/Bee/Heap cost discretization and internals, the model, the
  fixed variable mass, and the generator fitting to a reference dataset.
- **HySynth**: ARC smoothing and cost conversion, the commented-out `compute_costs`, set-cover decomposition, the OE
  key, and TF-Coder smoothing.

**Not checked in code (marked as paper only, or open):**
- ExeDec: the RobustFill sampler and its length splits (1–6 / 7–10) come from the paper; the LLM experiment code
  (`run_llm_experiment.py`) was not read.
- DeepSynth: which `--dataset` the papers passed to the generator; the `jair_rerun` branch actually used for the Eco
  Search tables (only ca8451e was read).
- HySynth: the harness that produced the paper's ARC numbers (not found in this commit); the String-domain path
  through Probe's `PCFGCompute.scala` was read only at the top.
- Bee Search's own JAIR numbers (PDF not parseable); FlashMeta, Neo, Morpheus, SyPet, Trinity, λ², Myth, Escher,
  SyRup, EUSolver and DryadSynth numbers; TIIPS numbers. LambdaBeam and CrossBeam have local clones that were not read.

## Three most important caveats

1. **The released code does not match the paper description in places that matter.**
   - Probe's grammar update compounds across restarts and its guard compares a probability with a fit.
   - HySynth's ARC runner has the LLM-cost call commented out, and its ARC smoothing flattens the LLM signal to at most
     a 2:1 ratio.
   - DeepSynth's current driver deduplicates only if asked, and Bee and Eco Search discretize costs at different
     precisions.
   - Paper numbers were produced by configurations that cannot be reproduced exactly from these commits.
2. **Success criteria and budgets differ across the papers.**
   - ExeDec: consistency with the given examples, beam 10.
   - Probe / HySynth / Blaze: wall-clock 10 min.
   - DeepSynth: 100–300 s, excluding neural time.
   - Cross-paper comparisons are not like for like, and none uses work budgets.
3. **Training distributions are tied to the test distribution.**
   - DeepSynth's generator fits type signatures, values and depth to a reference dataset.
   - ExeDec filters test programs against shorter training programs.
   - Eco Search's own authors find its learned priors near uniform.
   - Gains attributed to "learned guidance" are partly search engineering, step-by-step execution (ExeDec's joint
     ablation gets most of the gain) and pruning.
