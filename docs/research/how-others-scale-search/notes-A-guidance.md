# Group A: trained guidance inside bottom-up and execution-guided search (code-based)

Date: 2026-12-22. Method: owner's instruction to treat papers and READMEs as claims and check them against the
code. I read working-tree files of the local clones under `D:/Repos/arena/` with read-only tools. I ran no code,
no git commands, opened no checkpoints or pickles, and read no benchmark task files, solutions or result JSONs.
Paper numbers are marked **[paper claim]** with a link. Anything I could not check in code is marked
**[paper only]**. My own reasoning is marked **[inference]**.

Pinned clones: LambdaBeam `61986dc`, CrossBeam `c43cb52`, AbstractBeam `133a63b`, PCCoder `82bfc5a`,
bustle-zaxtax `d591a72` (third-party BUSTLE re-creation; the original Java BUSTLE is not cloned).

---

## 1. LambdaBeam (Shi, Dai, Li, Ellis, Sutton, NeurIPS 2023): neural policy over a bottom-up value table, with lambdas

Paper: https://arxiv.org/abs/2306.02049 (NeurIPS version: https://openreview.net/forum?id=qVMPXrX4FR).
Code: `LambdaBeam@61986dc`, Apache-2.0 (file headers). The README says the trained checkpoint
`lambdabeam-model.ckpt` ships in the repo and that the training data does not.

### 1.1 How it works, step by step (code)

Entry points: `run_lambdabeam.sh` -> `lambdabeam/experiment/run_lambdabeam.py:main` (97-140) ->
`experiment/train_eval.py:do_eval` (110-185) -> `algorithm/synthesis.py:synthesize` (175-206) ->
`synthesize_single_restart` (209-469).

1. **Initial table** (`synthesis.py:init_values`, 28-42): constants `[-1, 0, 1, 2, 3, 4]`
   (`dsl/domains.py:122-137`), then one `InputVariable` per input, then the two free-variable tokens `v1, v2`
   (`algorithm/variables.py`, `MAX_NUM_FREE_VARS = 2`). Several inputs enter simply as several table rows; the
   I/O encoder pads or truncates to 3 inputs (`property_signatures.py`, `FIXED_NUM_IO_INPUTS = 3`).
2. **Outer loop**: repeat forever; inside, loop over all 28 operations in fixed order
   (`deepcoder_operations.get_operations`, 23 first-order + Map, Filter, Count, ZipWith, Scanl1).
   For each operation, type masks are updated incrementally (`update_masks`, 45-62); an operation with no
   type-feasible value for some argument is skipped.
3. **What the model sees** (per operation): the I/O embedding, the embeddings of every value in the table plus a
   learned embedding of each value's weight (`model/encoder.py:ValueWeightEncoder`, 523-533, weights capped at 20),
   mean-pooled and projected by an operation-specific layer (`model/op_init.py:OpPoolingState`, 110-121).
   - Concrete values: a property signature over the I/O examples, reduced to (fraction applicable, fraction true)
     per property (`property_signatures.py:_reduce_across_examples`, 314-332), each fraction quantized into 12 bins
     and embedded in 2 dimensions (`encoder.py:Signature`, 158-181), then an MLP with LayerNorm
     (`LambdaSigValueEncoder`, 400-422).
   - Lambdas: run on 16 hard-coded canonical argument tuples (`VALUES_TO_TRY`, 70-93; ints only, 1- or 2-argument),
     one I/O example per tuple in round-robin (`run_lambda`, 378-402), signature of each result alone, versus the
     task output, and versus its arguments; separate MLP.
   - Exact feature construction (all in `property_signatures/property_signatures.py`):
     `property_signature_value` (440-451) dispatches on `num_free_variables`. Concrete value: per example,
     `_basic_signature(x)` + `_compare(x, output)` (`_property_signature_single_object`, 306-311), then reduced
     across examples. `_basic_signature` (183-195) = type one-hot (`_type_property`, 105-109: is_lambda, bool,
     int, list, None) + basic properties of "relevant" derived objects (`_relevant`, 152-172: for a list:
     itself, length, number of unique items, max, min, max-min, sum, first, last; `_basic_properties`, 112-150:
     16 int tests such as `== -1/0/1/2`, sign, parity, mod 3, |x| < 5/10/20/35/50/75/100; 3 list tests: sorted,
     reverse-sorted, all unique). `_compare` (243-267) = same-type comparisons (`_compare_same_type`, 197-241:
     9 int relations, 14 list relations), and for mixed types, comparisons of derived objects; fixed-length mode
     pads every type slot with -1 (= not applicable). Lambda value (`_property_signature_lambda`, 415-437): for
     each successful canonical run, `_type_property(lambda)` + `_compare(result, task_output[example])` +
     `_property_signature_single_example(args, result, ...)` with the lambda's arguments treated as inputs (up to
     `FIXED_NUM_LAMBDA_INPUTS = 2`, line 96) and without the inputs' own basic signatures. I/O signature
     (`property_signature_io_examples`, 345-358): output basic signature + each input's basic signature and its
     comparison to the output, inputs padded or truncated to 3.
   - Encoders (`model/encoder.py`): `Signature` (158-181) quantizes each (frac applicable, frac true) pair into
     12 bins (`quantize`, 167-168: 0 if < 1e-8, else floor(10f)+1), embeds each in 2 dims and flattens.
     `LambdaSigIOEncoder` (184-210): MLP Linear -> ReLU -> Linear to `2*embed_dim`. `LambdaSigValueEncoder`
     (400-480): separate MLPs for concrete and lambda signatures (Linear -> LayerNorm -> ReLU -> Linear ->
     LayerNorm, to `embed_dim`); free-variable tokens get learned vectors (407-408). `ValueWeightEncoder`
     (523-533) adds a learned weight embedding. `PoolingState` (`model/op_init.py`, 71-103): mean-pools value
     embeddings, concatenates with the I/O embedding (3*embed_dim) and projects to `embed_dim`, one projection per
     operation (`OpPoolingState`, 110-121). The selector is `LSTMArgSelector` (`model/op_arg.py`, 64 ff.,
     `n_lstm_layers = 1` default at line 65) with `MLPStepScore` (26-48: MLP on [state; candidate], masked, then
     log-softmax).
4. **What the model outputs**: an autoregressive pointer sequence: `arity` pointers into the table (type-masked),
   then for each chosen argument that is itself a lambda, `arity(arg)` variable tokens from {v1, v2, u1, u2}
   (`algorithm/beam_search.py:beam_search`, 128-193). Variable-token choices are not masked; invalid ones fail at
   execution. The pointer score is an MLP over [LSTM state; value embedding] with hidden size 256
   (`model/deepcoder_model.py:52-55`, `model/op_arg.py:MLPStepScore`), normalized with log-softmax.
5. **Building lambdas (MERGE)**: `dsl/operation_base.py:OperationBase.apply` (64-146) builds a Python source
   string such as `lambda v1: apply([lambda u1: arg_0(v1,u1), arg_1])` and `eval`s it once per I/O example with
   empty builtins. It rejects non-canonical free-variable order (90-92) and rejects binding an argument variable to
   an input variable (105-106). Any exception returns `None`.
6. **Sampling at evaluation**: UniqueRandomizer (`synthesis.py`, 305-336). For each operation it draws distinct
   argument lists one at a time until it has `k = 10` *new kept* values or has drawn `10*k = 100` lists
   (384-386, the factor 10 is hard-coded). All pointers refer to `frozen_all_values`, the table as it was before
   this operation, so new values become usable only at the next operation.
7. **Pruning and duplicates** (400-412): discard if execution failed, weight > `max_weight`, any value outside
   ints in [-256, 255] or lists longer than 20 (`deepcoder_operations.py:deepcoder_small_value_filter`, 7-19), an
   existing equal value, or a lambda that fails or leaves range on all 16 canonical inputs
   (`property_signatures.py:is_value_valid`, 405-412).
   **Equality** (`dsl/value.py:__repr__/__eq__`, 38-75): a concrete value is identified by the repr of its outputs
   on all given I/O examples (observational equivalence on the examples only; an int that is the same on every
   example collapses to one value, so it equals the matching constant). **A lambda is identified by its
   canonical expression string, not by behavior**: two lambdas that compute the same function are both kept.
   If a duplicate concrete value has lower weight, the stored value's expression is rewritten in place to the
   lighter one (`update_with_better_value`, 65-83), so stored weights can drop during search.
8. **Weight** (`value.py:177-179`): operation weight 1 + sum of argument weights + number of free variables of the
   result.
9. **Success test** (420-421): the new value equals the output on every given example (same repr). The domain's
   `checker_function` is not called in this path. Held-out cases are checked offline
   (`data/deepcoder/evaluate_held_out.py`, not read).
10. **Budgets and restarts** (`synthesize`, 175-206): with `restarts_timeout` set, each restart is a fresh search
    with its own timer; the overall timeout is checked only after a restart returns, so a run can overrun the
    nominal limit by up to one restart period (6 s handwritten, 30 s synthetic) **[inference from code]**.
    `max_values_explored` (a candidate budget) cannot be combined with restarts (raises, 183-184). The candidate
    counter includes failed and duplicate applications (`update_stats_value_explored`, called at 398).
    Without UR (plain beam search), the loop stops when a full pass over the operations adds nothing (273-276).

### 1.2 Real settings in the scripts

- `run_lambdabeam.sh`: `timeout=600`, `restarts_timeout=6` (handwritten) or `30` (synthetic), `eval_config.py`.
- `eval_config.py`: `beam_size=10`, `use_ur=True`, `max_search_weight=12`, `embed_dim=64`,
  `max_num_inputs=3`, `encode_weight=True`, `use_op_specific_lstm=True`.
- Training configs (`experiment/deepcoder/configs/*.py`): `beam_size=10`, no UR in training, `grad_accumulate=4`,
  `max_search_weight=12`, `lr=5e-4` (1e-4 in `exp_singlegpu.py`), `train_steps=1,000,000`, validation on 250
  synthetic tasks every 5000 steps, best checkpoint kept by validation success (`train_eval.py:292-296`).
  The configs are **sweeps**: `exp_multigpu.py:8-10` sweeps `embed_dim` over 64, 128 and 256;
  `exp_curriculum_gpu1.py:8-13` and `exp_curriculum_multigpu.py:8-13` sweep `schedule_type` over a weight
  curriculum (`halfhalf`: stage 0 trains only on the lightest weight, each later stage puts half the probability on
  the next weight; `experiment/task_iterator.py:TaskScheduler`), `uniform`, and `all-k`. Which sweep arm produced
  the released checkpoint is not recorded in the repo; `eval_config.py`, which loads it, sets `embed_dim=64`.
- Training loop (`train_eval.py:318-373`): per gradient step, `grad_accumulate` tasks; for each, run the search
  with beam search (no time limit, only `max_weight`) while walking a randomly ordered post-order trace of the
  ground-truth program (`datasets/data_gen.py:trace_gen`). When the search reaches the trace's next operation,
  it records the beam; if the true argument list was not in the beam it is appended and the true value is forced
  into the table (`synthesis.py:432-462`). Loss (`task_loss`, 78-107) = negative log-likelihood of the true
  argument and variable tokens under the per-step softmax over **all** table values (no type mask in training,
  type mask at inference). The proposed beam supplies only the search context, not negatives
  (`score_normed=True` default; the contrastive variant is the non-default `score_normed=False`).

### 1.3 Training data generator (code)

`datasets/bottom_up_data_generation.py:perform_search` (38-137), launched by `datasets/launch_xm_deepcoder_gen.sh`:

- Random inputs (`datasets/deepcoder_data.py:deepcoder_inputs_dict_generator`, 91 ff.): 1-3 inputs, each int or
  int list (list twice as likely), shared formats between inputs, rejection of identical inputs/examples.
- Exhaustive bottom-up enumeration (`algorithm/baseline_enumeration.py:synthesize_baseline`, 119-271) on those
  inputs with dummy outputs, `tout=3600` s per search, weights 3-15 requested.
  Per target weight it enumerates concrete values first, then 1- and 2-variable lambdas (183-185).
- Candidates: values of int or list type whose expression mentions **every** input name (89-93).
  Per search and weight, up to `num_tasks_per_weight` values with an 80% lambda target
  (`lambda_fraction=0.8`, 98-127).
- Train split: 10,000 searches, 200 tasks per weight per search, seeds from 10,000. Validation: 1,000 searches,
  5 per weight.
- `datasets/filter_training_data.py` drops any training program whose output on a test task's inputs (same type
  signature) equals that test task's outputs. Note that this filter imports the test tasks.
- Paper wording: "time limit of 1 hour per data generation search (reaching programs of weight at most 12),
  sampling up to 1600 tasks per search" **[paper claim]**, consistent with 200 per weight across about 8 weights
  **[inference]**.

### 1.4 Where the code differs from the paper, or does something the paper hardly mentions

1. **Model size.** Appendix E says: I/O MLP 512, value MLP 512 -> 256, "operator-specific 3-layer LSTM with hidden
   size of 256", prediction head "2-layer MLP with hidden size of 512", "about 13 million trainable parameters"
   **[paper claim]**. In code every width is `embed_dim` or `2*embed_dim`
   (`deepcoder_model.py:33-62`). The LSTM depth is the `LSTMArgSelector` default `n_lstm_layers=1`
   (`op_arg.py`), because `decoder_rnn_layers=3` is never passed. The head hidden size is 256
   (`mlp_sizes=[256, 1]`). The paper's widths match the `embed_dim=256` arm of the sweep (`exp_multigpu.py:10`),
   but the evaluation config that loads the released checkpoint uses 64 (`eval_config.py`). `decoder_rnn_layers=3`
   exists in `common/configs_all.py:17` but `DeepCoderModel` never passes it. I did not open the checkpoint, so its
   true size and depth are **unverified**.
2. **Lambda deduplication is syntactic** (point 7 above). The paper's canonicalization claim is about variable
   naming. Behaviorally equal lambdas are not merged.
3. **Restart timing** can exceed the 600 s limit by one restart period (point 10).
4. **A weight curriculum was swept** in two training configs; the paper does not describe one, and whether the
   final model used it is not recorded **[my reading of the paper found no curriculum]**.
5. **Training loss** is plain NLL with unmasked normalization. The paper's section 2 wording ("instead of other
   argument lists that the policy network actually proposed") describes the non-default contrastive option.
6. Candidate lists can reach length 20 inside search (filter), although inputs are generated with lengths up to 10
   **[paper claim for inputs]**.

### 1.5 Ablations and scaling (paper claims, not re-run)

- Same-budget ablation: LambdaBeam with restarts vs without restarts, 5 trials each, 600 s per task, 100
  handwritten + 100 synthetic tasks. Numbers are in Figure 4 only. Text: with restarts "solves 67.2 out of 100
  tasks on average, which is 24% more tasks than the next best method λ2" (Section 4.3) **[paper claim]**. No
  ablation removes the learned policy (for example, a random-argument policy) for LambdaBeam.
- Scaling with program size: Figure 5, success by solution weight (buckets of at least 15 tasks), all methods
  degrade with weight; the authors say LambdaBeam "scales better to larger programs" **[paper claim]**. Synthetic
  tasks: 10 per weight 3-12. Handwritten median weight 9 versus 7.5 for synthetic; lambdas in 85% versus 53%
  of tasks (Section 4.3, Appendix F).
- Training compute: "about 6.5 million tasks ... about a week of training using 8 V100 GPUs"; evaluation on 1 V100
  **[paper claim]** (Section 4.2).
- Stated limitations: slow on-policy training; many duplicate values across sampling phases and restarts; small
  DSL; lambdas take at most 2 variables **[paper claim]**; lambdas only over ints **[code: `VALUES_TO_TRY`]**.

---

## 2. CrossBeam (Shi, Dai, Ellis, Sutton, ICLR 2022): the same policy, first-order string and logic DSLs

Paper: https://arxiv.org/abs/2203.10452 (https://openreview.net/forum?id=qhC8mr2LEKq). Code: `crossbeam@c43cb52`,
Apache-2.0 headers; the README says trained models are in `trained_models/` (not opened).

### 2.1 How it works (code, `crossbeam/algorithm/synthesis.py:synthesize`, 79-256)

Same skeleton as LambdaBeam, without lambdas, with these differences:
- **One shared argument-selector LSTM for all operations** (`model/joint_model.py:64-67`, `self.arg = ...`), plus an
  operation-specific pooled initial state (`OpPoolingState`). The LSTM is 1 layer by default and the pointer score
  is an MLP (`step_score_func='mlp'`, `exp_common.py:21`), not the dot product `exp(h_t^T E_Si)` written in
  Section 3 of the paper.
- **UR loop** (126-187): up to `10*k` draws per operation, stops at `k` new values; new values are appended after
  the operation finishes.
- **Budget check** once per operation (112-114), not per candidate, so a 50,000-candidate budget can be overshot by
  up to 100 candidates **[inference from code]**.
- **Duplicates**: same repr-based observational equivalence on the given examples; lighter duplicates rewrite the
  stored expression (58-70). Values are filtered by `_bustle_small_value_filter` (ints |x| < 100, strings shorter
  than 100; `dsl/domains.py:74-84`).
- **String features**: BUSTLE-style property signatures (`algorithm/property_signatures.py`: 14 string, 7 int,
  1 bool, 17 string-comparison, 7 int-comparison properties; `MAX_INPUTS = 3`), each entry one of 5 states embedded
  in 2 dimensions, then MLP (`model/encoder.py:BustlePropSigValueEncoder`, 291-312).
- **Constants**: `datasets/bustle_data.py:bustle_constants_extractor` (104-139) = always `['', 0, 1, 2, 3, 99]`
  + longest common substrings (length >= 2) between pairs in the same input column or among outputs + listed
  common delimiters found in any string. The function carries "TODO(kshi): Reimplement
  ConstantExtraction::extractConstants" (a re-implementation, not BUSTLE's Java extractor), and line 137
  calls `sorted(...)` without using the result, so extracted constants come in set-iteration order, which for
  strings varies with Python's hash seed **[code; effect on results not measured]**.
- **DSL**: 22 operations (`dsl/bustle_operations.py:get_operations`, 418-443).
- **Ablation hooks in code**: `random_beam=True` training draws `k` argument lists of uniformly random table
  indices, with no type mask (190-193): the paper's "Random training". `use_ur=False` gives deterministic beam
  search; `stochastic_beam=True` gives multinomial sampling.

### 2.2 Real settings

- Evaluation (`iclr2022/bustle_experiments.sh`, 50-140; `maxsw=20` at line 51, flags at 66-77): `max_search_weight=20`, `beam_size=10`, `use_ur=True`,
  `max_values_explored=50000`, `timeout=600`, 5 runs (seeds 1-5) for models `vw-bustle_sig-vsize` (normal) and
  `randbeam` (random training), plus beam-search and sampling evaluations of the normal model. `embed_dim` defaults
  to 512 (`common/config.py:33`).
- **The script's enumeration baseline runs with `timeout=30` seconds, not a 50,000-candidate budget**
  (`run_baseline_synthesizer`, `bustle_experiments.sh:35-47`). The paper's 50k-candidate baseline, BUSTLE, RobustFill and DeepCoder curves are
  "borrowed" from the BUSTLE paper (Section 4.1) **[paper claim]**.
- Training (`experiment/bustle/bustle_main_dist.sh:25-61`): 8 GPUs, `grad_accumulate=4`, `beam_size=10`,
  `max_search_weight=12`, `embed_dim=512`, `train_steps=1,000,000`, validation every 10,000 steps.
- Data (`datasets/run_bustle_gen.sh:19-60`, `bottom_up_data_generation.py:perform_search`, choices at 59-61, timeout drop at 50-57): 10,000 searches x up to 1,000
  tasks = up to 10M train tasks (matches the paper's 10M), 120 s per search, weights 3-10, 2-4 examples, 1-3 inputs;
  validation 1,000 searches x 10. Tasks are drawn uniformly from all enumerated string-typed values in the weight
  range, so most training targets are near the maximum weight **[inference]**. There is no "uses every input"
  filter (LambdaBeam added one). On timeout the heaviest weight is dropped.

### 2.3 Numbers (paper claims)

- 50,000 candidates, 38 new + 89 SyGuS = 127 string tasks: CrossBeam 28.8 + 66.6 = 95.4/127 (mean of 5); BUSTLE
  15 + 44 = 59/127. 1M candidates: CrossBeam 104.6, BUSTLE 94 (Appendix C). Wall-clock Table 1 (Appendix D):
  CrossBeam Python 30 s 91.8; Python enumeration 30 s 74; Java enumeration 3.4 s 74; BUSTLE Java 3.4 s 101;
  Java enumeration 30 s 91; BUSTLE Java 30 s 112. This confirms the prior survey's figures.
- Same-budget ablations (random training, beam-search evaluation, sampling evaluation): Figure 3 only, no table.
  Text: "all of these ablations perform worse than normal CrossBeam but better than all prior approaches"
  (Section 4.1). No numbers are printed.
- Logic domain, 30 s: near 100% success up to size 16 and over 50% up to size 19, while the other methods reach 0%
  by size 13 (Figure 5); handcrafted relations 28/30 versus Enum 23, Metagol 18/12, Popper 11-18 (Figure 7).
- Training compute: 8 V100, at most 500K steps or 5 days (Section 3).
- Stated limitations: incomplete search (no guarantee of covering the space); Python implementation is slower in
  wall-clock than BUSTLE's Java.

---

## 3. BUSTLE (Odena et al., ICLR 2021): learned reweighting of a complete bottom-up enumeration

Paper: https://arxiv.org/abs/2007.14381. The original Java code is not cloned here: **[paper only]** for the
original. Re-creation: `bustle-zaxtax@d591a72`.

- Mechanism **[paper claim]**: each new value V gets weight `w' = w + 5 - delta`, with delta the model probability
  binned at [0, 0.1, 0.2, 0.3, 0.4, 0.6, 1.0] (Section 3.2). The model can only delay a value (w <= w' <= w+5),
  never promote it, and the search stays complete **[inference]**. Model: fully connected classifier on two
  concatenated ternary property signatures (I/O and value-vs-output), trained on 200,000 examples from 1,000
  searches x 100 targets x (1 positive + 1 negative), "a few hours on CPU" (Section 3.1). Parameter count not
  stated.
- Ablation **[paper claim]**: only Figure 3 curves; text gives BUSTLE 31/38 "within 30 million candidate
  expressions or 30 seconds" and the heuristics-plus-model variant best. No table. CrossBeam's paper
  re-reports BUSTLE at 50k candidates as 59/127 and at 1M as 94/127 (that is model + heuristics).
- Re-creation, checked in code: `bustle.py:bustle` (89-121) enumerates by total argument weight; `ret_addV`
  (200-209) stores each new value at the reweighted level; `discrete_prediction` (272-285) uses the paper's bins.
  The model (`model.py:Rater`, 9-23) is an MLP 25 -> 10 -> 1 on raw float property signatures, one model per
  (input type, output type, value type) (`bustle.py:295-306`). Its README marks the work unfinished and notes "trained ML seems to require
  _more_ subexpressions evaluated!" (README line 38). It is a re-creation, not evidence about the original.

---

## 4. PCCoder (Zohar & Wolf, NeurIPS 2018): execution-state policy for straight-line programs

Paper: https://arxiv.org/abs/1809.04682. Code: `PCCoder@82bfc5a` (LICENSE file present; README credits a
DeepCoder re-implementation).

### 4.1 How it works (code)

- State: for each of 5 examples, up to `max_program_vars = 8 + 3` variables plus the output, each encoded as type
  bits + embedded ints for up to 20 list cells (`params.py:1-27`; `env/env.py:get_encoding`, 47-51). A 10-layer dense block
  (growth 56, output 256) per example, averaged (permutation-invariant), three linear heads: next statement
  (function + lambda + operand indices), next function, which variable to drop.
- Search (`env/search.py:cab`, 66-87): repeated beam searches; beam 100, width 10, then beam x2 and width +10
  per round (`params.py` `cab_*`; `search.py:78-83`), restarting from scratch each round. Beam score is the raw product of statement probabilities
  (132-133). **No observational-equivalence pruning or caching across beams** (docstring, 69-70). When memory is
  full, the variable with the highest drop score is overwritten (119-121; `model/model.py:predict`, 48-52, uses argmax).
- Success (`env/env.py:is_solution`, 53-54 and 134-138; `output_idx` set in `step`, 41-44): the last-written variable equals the output on all 5 examples.
- Data (`scripts/gen_programs.py:gen_program_worker`, 70-124): random programs where every variable is used,
  deduplicated, with examples from backward constraint propagation; test programs are removed if equivalent to a
  training program on the examples (`discard_identical_worker`, 214-228).
- Training (`scripts/train.py:23-25, 125, 131`): Adam lr 0.001, batch 100, 40 epochs, and `StepLR(step_size=4)` with PyTorch's
  default gamma 0.1, so the learning rate falls tenfold every 4 epochs. The paper states only "Adam with a learning
  rate of 0.001 and batch size of 100" **[difference not in paper]**.

### 4.2 Numbers (paper claims)

- Same-budget ablation removing execution state: PCCoder 83% versus PCCoder_No_IO (no intermediate values) 4%,
  1,000 test programs of length 8, 1,000 s, trained on 79,000 programs of length <= 8 (Tables 5 and 6). Other
  ablations: no function head 70%, random drop 77%, both removed 66%, DFS instead of CAB 67%.
- Length scaling (Table 2, 5,000 s, 500 programs per length, 143,000 training programs, memory 11): length 5
  99.6%, 8 91.2%, 10 74.0%, 12 67.2%, 14 60.4%. DeepCoder re-implementation: 63.0%, 11.2%, 7.0%, 4.0%, 2.0%.
- Up to 3 inputs, ints in [-256, 255], straight-line programs only (no lambdas beyond the fixed DeepCoder set).

---

## 5. AbstractBeam (Zenkner et al., 2024): guidance side only

Paper: https://arxiv.org/abs/2405.17514 (v3). Code: `AbstractBeam@133a63b`, a fork of LambdaBeam's code.

- **Guidance is LambdaBeam's policy with one search change**: in `crossbeam/algorithm/synthesis.py` (189-213, 222-226), when restarts
  are on, the first restart runs deterministic beam search (`first_run` sets `use_ur=False`) and later restarts use
  UR (`use_ur_in_valid=True`). The original LambdaBeam uses UR in every restart. This applies to both arms in the
  AbstractBeam repo, so its "LambdaBeam" is not the original code path.
- Evaluation configs (`experiment/deepcoder/configs/eval/lambdabeam_eval.py:18,42,48-49`, same in `abstractbeam_eval.py`): `timeout=100`, `restarts_timeout=10`,
  `max_search_weight=20`, `embed_dim=128`, `beam_size=10`, UR on. The paper does not state the test time limit.
- **The two committed training configs differ in more than abstraction**: `train/abstractbeam.py` versus
  `train/baseline.py`: `max_search_weight` 10 vs 20 (line 17), `max_task_weight` 10 vs 15 (19), `shuffle_ops` True vs
  False (24), wake-phase `timeout` 100 vs 200 (48 / 47), invention arity 2 vs 3 (71 / 70). Whether these exact files produced the reported runs is
  not recorded.
- Model selection uses success on the 50% handwritten fold that is also mined for abstractions
  (`experiment/train_eval.py:292-299`, eval on `original_tasks`, then `build_compression_programs`).
- Numbers **[paper claim]**: handwritten held-out fold 1: LambdaBeam 50.2% ± 2.0 vs AbstractBeam 53.6% ± 2.3;
  fold 2: 36.0% ± 2.5 vs 39.6% ± 1.5 (p < 0.05, 5 runs); synthetic: no significant difference
  (52.6/52.4 vs 53.8/51.2). Trained on 4 RTX 2080 Ti, 10 iterations, at most 10,000 steps per iteration
  ("lower than those used in LambdaBeam ... limited computational resources").

---

## 6. Paper only (no code examined)

- **Ellis et al. 2019, "Write, Execute, Assess" (REPL + learned value + SMC)**, https://arxiv.org/abs/1906.04604.
  Policy and value heads on rendered or executed partial programs; SMC resamples by value. String editing: 87 tasks
  from 34 templates. Value versus no value is shown only as curves (Figure 7: beam with value beats beam without
  value; SMC best), no numbers in the text. CAD: largest programs found are 22 lines/107 tokens (2D) and 19 lines/102
  tokens (3D); "best-performing ablations fail to scale beyond" 19 lines (2D) and 3 lines (3D). Training: strings 2
  days on 1 P100; CAD 3 days pretraining + 5 days RL on 1 P100. Trained on up to 30 actions (average about 8),
  regularly recovers 40+ actions at test.
- **Chen, Liu & Song, ICLR 2019, execution-guided synthesis (Karel)**. The OpenReview PDF sits behind a browser
  check that I did not try to bypass. Secondary sources only: single model 86.04% generalization / 39.40% exact
  (LaSynth Table 3, https://arxiv.org/html/2107.00101v2), versus Bunel et al. 77.12% / 32.17%; the SED paper
  (https://arxiv.org/html/2007.08095, Table 1) gives an execution-guided single-model generalization error of
  12.64%; the best reported result uses a 15-model ensemble. The same-architecture with/without-execution
  ablation is not verified.
- **2024-2026 follow-ups**: not covered. I stopped the literature search when the method changed. AbstractBeam is
  the only follow-up examined. HySynth and ExeDec clones exist in `D:/Repos/arena/` but are outside this brief.

---

## 7. Cross-cutting findings for REI

1. **Pruning in all three Google-lineage systems is observational equivalence on the given examples only**
   (repr of outputs), plus range filters. The lighter-duplicate rewrite means the stored program for a value can
   change during search. LambdaBeam does not merge behaviorally equal lambdas.
2. **Learned-policy bottom-up search gives up completeness.** BUSTLE keeps it (it only delays values). CrossBeam
   and LambdaBeam explore only what the policy samples (at most 100 draws per operation per pass) and rely on
   UniqueRandomizer, and in LambdaBeam on restarts, to avoid stalling.
3. **The headline "same budget" ablations are figure-only** for BUSTLE, CrossBeam, LambdaBeam and Ellis 2019.
   PCCoder is the only one with a tabled no-execution ablation (83% vs 4%). CrossBeam's 50k-candidate baseline
   numbers come from the BUSTLE paper, and its own enumeration script uses a 30 s budget.
4. **Training scale (paper claims, data volumes checked in scripts)**: BUSTLE 200k examples, CPU hours; CrossBeam
   10M synthetic tasks, 8 V100 up to 5 days; LambdaBeam about 6.5M tasks, 8 V100 about a week; PCCoder 79k-143k
   programs; AbstractBeam 4 RTX 2080 Ti, reduced steps.
5. **Paper-versus-code gaps to keep in mind**: LambdaBeam architecture sizes (LSTM depth 1 vs 3, widths), the CrossBeam
   pointer score (MLP vs dot product), PCCoder's learning-rate decay, and AbstractBeam's arms differing in several
   settings besides abstraction.

---

## 8. Verification status (second pass, same pinned commits)

Complete, with file:line at the pinned commit:
- 1.1-1.4 LambdaBeam search loop, MERGE, deduplication, encoders and lambda property signatures, budgets and
  restarts, training loop and loss, data generator, script and config settings.
- 2.1-2.2 CrossBeam search loop, UR, budget check, features, constants extractor, ablation hooks, scripts, data.
- 4.1 PCCoder state, CAB search, success test, data generator, training schedule.
- 5 AbstractBeam guidance-side change (first restart deterministic) and config differences between arms.
- 3 BUSTLE re-creation (bustle-zaxtax) reweighting and model.

Not verifiable or not done:
- Released checkpoints (LambdaBeam `lambdabeam-model.ckpt`, CrossBeam `trained_models/`): not opened, so their real
  width, depth and parameter count, and which sweep arm (embed_dim, curriculum) they came from, are unverified.
- All result numbers (sections 1.5, 2.3, 4.2, 5 numbers, 3 BUSTLE numbers) are paper claims. I did not read the
  result JSONs in `LambdaBeam/results/neurips23/` because they contain benchmark tasks and solutions.
- Original BUSTLE (Java): no code examined. Section 3's mechanism is from the paper only.
- Ellis 2019 and Chen 2019: paper only. Chen 2019 is from secondary sources only (OpenReview browser check).
- AbstractBeam: I diffed only `synthesis.py` against LambdaBeam's; `beam_search.py` also differs and was not
  examined. The library side is out of scope.
- Whether the committed AbstractBeam training configs are the ones behind the reported runs: not recorded.
- 2024-2026 follow-ups (other than AbstractBeam): not covered.
- Points marked [inference] (restart overrun, CrossBeam budget overshoot, training-target weight skew) follow
  from reading the code; I did not run anything to measure them.
