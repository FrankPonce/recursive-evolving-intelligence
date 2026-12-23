# D. Recent work (2024-2026) that scales program search: code-checked review

Scope: mechanism group D for REI (deterministic bottom-up enumerative synthesizer, library learning across sessions;
P1 vocabulary blow-up, P2 representation is not solving (multi-input, text), P3 long programs from known pieces).
Method (owner's instruction, 2026-12-22): where a system released code, the implementation was read through raw GitHub
views at a pinned commit, and the paper was treated as claims to check against it. Nothing was cloned, run or
downloaded. No benchmark test tasks or solutions were read. Line numbers come from `curl | cat -n` of the raw file at
the pinned commit. HySynth, CrossBeam, LambdaBeam, AbstractBeam, PCCoder, BUSTLE, DreamCoder, Stitch, LILO, ExeDec,
Probe and DeepSynth/EcoSearch are covered by other agents and are left out here.

Labels: **[paper]** = the authors' claim, with its source. **[code]** = what I read in the repository. **[inference]** =
my own judgment for REI.

## 0. Field-level numbers (ARC Prize reports) [paper]

- ARC Prize 2024 report (Chollet, Knoop, Kamradt, Landers), https://arxiv.org/html/2412.04604v2:
  - Kaggle private-set leaders: ARChitects 53.5%, Barbadillo 40%, alijs 40%. MindsAI scored 55.5% but did not
    open-source, so it was not eligible for a prize.
  - Kaggle limits: one P100, under 12 h, no internet, "the equivalent of $10 of compute" per entry.
  - icecuber (2020, pure brute-force DSL search) scored 20% on the private set. An ensemble of all 2020 entries
    scored 49%.
  - The report says LLM-guided program synthesis "does not yet clearly beat DSL brute-force search": both are
    around 40%.
  - All top scores ensemble induction (programs) with transduction (direct output). The best single-family
    submissions are each around 40%.
- ARC Prize 2025 report, https://arxiv.org/html/2601.10904:
  - ARC-AGI-2 Kaggle leaders: NVARC 24.03% (test-time training plus heavy synthetic data, $0.20/task),
    ARChitects 16.53%, MindsAI 12.64%.
  - The report calls refinement loops, "a per-task iterative program optimization loop guided by a feedback
    signal", the theme of 2025.
  - Poetiq's harness on Gemini 3 Pro: ARC-AGI-2 from 31% at $0.81/task to 54% at $31/task.
  - TRM (7M parameters): 45% on ARC-AGI-1, 8% on ARC-AGI-2.
- Takeaway [inference]: at ARC scale, plain enumerative DSL search is roughly level with LLM program sampling.
  The jumps come from ensembling and from learning from one's own search traces. Both are relevant to REI without a
  large model at inference.

---

## 1. Sample-and-filter with revision and vote (Greenblatt 2024): code read

**What it does.** GPT-4o writes about 5k Python programs per task from several prompt variants. Programs are run on
the training pairs. For tasks with few train-correct programs, the programs closest to the targets are sent back with
their output diffs for revision. The submitted answer is a vote over the test outputs of the train-correct programs.

**Code.** https://github.com/rgreenblatt/arc_draw_more_samples_pub @ `dc4b6080574183b690429a176d5f18437ecf7036`.
- `arc_solve/submission.py` `select_best_to_submit` L26-93:
  - Drops any program that returns the test input unchanged (L32-41).
  - Votes over test outputs: each train-correct program adds 1.0 to its output (L43-58).
  - Fills the remaining submission slots from non-correct programs: outputs are scored by the sum of
    1/(geometric-mean rank of train-output distance) (L67-87).
  - `n_to_submit=3` by default (the 2024 top-3 rule).
- `arc_solve/solve.py`:
  - Initial sampling: `n = 1024` per prompt variant (L375), `max_n_per_round=32` (L445).
  - Revision runs only on tasks with at most 32 train-correct programs: `names_all_issues`, L749-754.
  - Revision budget: `run_all_fix_items` L860-882 sets `target_total_n = 3072` and splits it in geometric decay
    (multiplier 3/4, rounded to multiples of 32) over the k programs closest by distance (L907-915). The code
    comment reads "Concentration of compute is good here."
- Code vs. paper: consistent with the blog's about 5,000 initial and 3,040 revision samples. The revision trigger
  (32 or fewer train-correct programs) and the decay allocation are only in the code.

**Equal-budget ablation [paper]** (https://blog.redwoodresearch.org/p/getting-50-sota-on-arc-agi-with-gpt; 100-task
random subset of the public eval set, SE about 5%):
- V2 prompt alone: 30% at 1,024 samples, 34% at 2,048.
- Four-prompt ensemble with no revision: 37%. Full pipeline with revision: 50% (+13 points; +6 on held-out train).
- The revision comparison is not at equal sample count (about 8k vs. about 4k samples).
- Scaling fit: about +3 points per doubling of samples (log-linear). The blog extrapolates 100k samples to reach
  50% without revision.
- 2024 report: 43% semi-private, 42% public.

**Cost.** No dollar figure is given. About 8,000 samples per problem.

**REI applicability [inference].** Two parts transfer to a CPU enumerator:
- the output-vote rule over all train-consistent programs, a cheap multi-candidate selector;
- concentrating repair budget geometrically on the near-miss programs closest to the targets.
The log-linear samples-vs-solve curve is a warning that more of the same enumeration buys only a constant gain per
doubling.

## 2. Evolutionary refinement with Thompson-sampling parent choice plus self-training on hindsight-relabelled traces (SOAR, ICML 2025): code read

**What it does.** Each generation has two phases:
- Search: an open LLM samples 3k programs per task, then refines 3k more. A Beta-Thompson bandit (REx) picks which
  program to refine next.
- Learn: the LLM is fine-tuned on its own attempts, with each attempt relabelled so that the task is "the task
  whose outputs this program actually produces" (hindsight). The next generation repeats with the improved model.

**Code.** https://github.com/flowersteam/SOAR @ `8ed0890b60b647f4ca8582b30f6dbc2c709ff443`.
- Refinement parent choice, `soar/repair/rex.py`:
  - `thompson_sampling` L109-111: θ ~ Beta(1 + C·h, 1 + C·(1−h) + N), where h = fraction of training pairs
    correct and N = times already refined.
  - `C=20` is hard-coded at the call site (`soar/repair/rex_inference.py` L244-249).
  - The default `--sampling_method` is `REX` (L64-65). An ablation without the N discount exists as
    `REX_ablation_discount` (L113-115, L290-295).
- Loop, `REX.run` L364-417: each iteration picks one parent per unsolved task, batches all prompts, executes the
  children, and appends them to the per-task archive with parent links.
- Per-task stop (`stop_condition` L354-362): 25 refined programs that are correct. On the `train` split,
  "correct" includes the test pair (L357-358). On `val`, train pairs only (L359-360).
- Anti-memorization filter, `soar/post_process/merge_filter.py` `rm_transduction` L133-155: drops a program if
  any line exceeds 200 characters, or if any predicted output's digit string appears literally in the code. This
  removes programs that hard-code answers.
- Hindsight relabel, `soar/training/utils_process_data.py`: L83-85 (sampling data) and L184-186 (repair data)
  overwrite task outputs with `predicted_train_output` / `predicted_test_output`.
- Training-data choice, `soar/post_process/process_sample_for_training.py` `get_sample_task_greedy_div` L79-134:
  50 per task by default.
  - Half are the best by train accuracy, ties broken by shorter code; on the train split test correctness is
    weighted 1.1.
  - The other half are drawn from output-deduplicated programs, preferring those with zero, then one, then under
    half of the train pairs correct.
- Training defaults (`soar/training/train_unsloth.py` L66-165): LoRA r=256, α=32, rsLoRA on, 3 epochs, lr 5e-5,
  grad-acc 32, `--shuffle_grid` on. These match the paper.
- Code vs. paper:
  1. The public run script `experience/qwen.sh` uses Qwen2.5-Coder-**3B**, a size not in the paper's Table 1
     (7B to 123B).
  2. `rex_inference.py` defaults to `--n_completion 4`, while the script passes 1 with 600 budget × 5 seeds, giving
     the paper's 3k refinements.
  3. The tutorial comment says both `train` and `val` mean "public test set" (`experience/tuto_expe.md`), which is
     ambiguous.
  4. Training also saw a `correct`-only option. The paper's "uniform hindsight is worse than correct-only" result
     comes from Table 2.

**Equal-budget ablations [paper]** (https://arxiv.org/html/2507.14172, ARC-AGI-1 public test, 400 tasks, Table 1):

| model | Sample-6k | Sample&Refine-6k | SOAR-6k |
|---|---|---|---|
| Qwen-2.5-Coder-7B | 5.63 | 14.25 | 36.25 |
| Qwen-2.5-Coder-14B | 12.63 | 19.87 | 42.75 |
| Qwen-2.5-Coder-32B | 12.88 | 25.25 | 44.38 |
| Mistral-Large-2 | 19.75 | 26.25 | 45.50 |

- Refinement versus pure sampling is a true equal-budget comparison (6k candidates each).
- The SOAR column is not equal compute: it adds fine-tuning on search traces from ARC-train over several
  generations.
- Training-data ablations (Table 2, 14B, ARC-train, Sample-3k): no fine-tuning 29.29; correct-only 34.67; uniform
  hindsight 32.38; greedy-diverse 36.46.
- Final ensemble with test-time iterations: 52.00% (oracle 57.25%).
- The 7B no-learning baseline plateaus after about 5.2k attempts.

**Compute.** One H100 for training. The paper says fine-tuning is about 5% of total FLOPs. GPU-hour totals were not
found in the text I read.

**REI applicability [inference].** High.
- REx parent selection works with any program generator that has a graded score h, for example a mutation or
  extension operator in an enumerator.
- The hindsight relabel ("every executed program defines a solved task") is model-free and gives REI unlimited
  training pairs for a small learned guide on CPU.
- The `rm_transduction` filter is a useful guard against constant-baking.
- Shown at 400 ARC tasks with 7B+ LLMs. The bandit itself is cheap.

## 3. Expert iteration with hindsight relabelling and prioritized replay over a DSL (CodeIt, ICML 2024): code read

**What it does.**
- A 220M CodeT5+ seq2seq policy writes programs in Hodel's ARC DSL.
- Each sampled program, run on a task's inputs, becomes a new training task (inputs → its own outputs) and goes
  into a replay buffer, prioritized by how well it did on the real demos.
- The buffer is seeded with DSL-mutated tasks. The policy is retrained each meta-iteration.

**Code.** https://github.com/Qualcomm-AI-research/codeit @ `641bb383b5c617ef92796cc4e3c1a20cfbb39e8c`.
- Hindsight relabel, `codeit/policy/inference.py` `create_tasks_and_solutions` L142-215:
  - Every valid output grid becomes a `{"input", "output": terminal_state}` pair (L157-162), and a new `Task` is
    created from them (L196-213).
  - Ground-truth test performance is computed only when a program solves at least one demo (L168-174).
  - L167 averages distance over all programs' rewards, not program j's. This is unused, because
    `distance_penalty: 0`.
- Priority, `codeit/replay_buffer.py` `get_priority` L214-251: a weighted sum of program length, age, distance
  and demo performance.
  - `run/config/base_config.yaml` sets only `performance_penalty: 1`, so in practice priority = demonstration
    accuracy, plus 1e-19 so zero-score entries can still be drawn.
  - Sampling is proportional to priority without replacement (L177-198).
  - Duplicates are keyed by parent task plus program text (L136).
- Defaults (`base_config.yaml`): `n_policy_samples: 24`, `n_iters: 99`, `num_policy_experiences: 90_000`,
  `num_mutated_experiences: 10_000`, temperature 0.95, `sig_alarm: 0.5` s execution timeout, max 10 demos.
  `generator.phi_*` sets the mutation probabilities.
- Code vs. paper: consistent. Note that the "search tasks" are the 400 evaluation tasks themselves. Performance is
  cumulative over 100 meta-iterations of learning on those same tasks, a transductive-over-the-set setting.

**Equal-budget ablation [paper]** (https://arxiv.org/html/2402.04858, Table 2, ARC eval, 400 tasks; columns:
policy-only / cumulative):

| variant | policy-only | cumulative |
|---|---|---|
| full CodeIt | 49 | 59 |
| no relabelling | 24 | 42 |
| no priority | 38 | 58 |
| no pretraining | 9 | 35 |
| no mutation | 17 | 20 |
| no ExIt | 13 | 45 |

- Mutation-only baseline: 42/400.
- Compute: a maximum of 120 h on one A100 80GB.

**REI applicability [inference].** Directly applicable in spirit: REI already enumerates many programs per task. Two
transferable parts:
- Relabelling every enumerated program as a solved task, then training a small guide offline on CPU or a cheap GPU.
- Prioritizing by demo accuracy.
The ablation says relabelling roughly doubles the policy's own solves (24 → 49). Without the DSL-mutation seed data
the method collapses (20). Shown at 220M parameters, which is still a neural guide.

## 4. LLM-written task generators with execution filters, induction vs. transduction ensemble (BARC, Li et al. 2024): code read

**What it does.**
- About 100-160 hand-written seed programs, each with an input generator and a transformation, are remixed: GPT-4
  writes new natural-language task descriptions, and GPT-4o-mini writes code for them with retrieved similar seeds.
- Execution filters turn the code into 100k-400k synthetic tasks.
- Llama-3.1-8B is fine-tuned for induction (write a program) and, separately, for transduction (write the output).
- The two are ensembled.

**Code.** https://github.com/xu3kev/BARC @ `a7b51a6b1ff969da3a78a71c533b6d79a93966e7`.
- Pipeline, `data_generation_script.sh`:
  - Descriptions: 11 rng offsets × batches of 1000 with GPT-4, `--num_descriptions 75` few-shot seeds.
  - Code: GPT-4o-mini `-n 16 -s 4`, run once with and once without `--suggest_function`.
  - Problem generation follows.
- Filters, `generate_problems.py` `generate_problem` L164-254:
  - 30 deduplicated inputs from the program's own `generate_input` (L179).
  - Reject the whole program if it is non-deterministic over 20 reruns (L190-198).
  - Reject if it is not color-permutation equivariant over 20 random non-black permutations (L213-244).
  - Drop individual pairs whose output is malformed (L199-204), all black (L205-209), or equal to the input
    (L246-251).
  - Total timeout 30 s per problem, 1 s per run.
- Induction sampling defaults (`finetune/inference/vllm_inference.py` L22-23, L102): `num_of_samples_per_problem =
  64`, batch 16, max 1,536 tokens.
- Induction fine-tune recipe (`recipes/barc/config_fft_llama3_induction.yaml`): Llama-3.1-8B-Instruct, lr 1e-5,
  2 epochs, max sequence 8,192.
- Code vs. paper:
  1. The inference script default is 64 samples. The paper uses 2,048 (Table 1) and 10k-20k (Table 2).
  2. The commit has **160** seed files named `seeds/<8 hex>.py`, plus helpers such as `seeds/common.py`. This
     matches the paper's ARC-Heavy "160 seeds". Section 3 of the paper says 100.
- Seed retrieval, `generate_code.py` `make_self_instruct_prompt` L31-42: seeds are ranked by cosine similarity
  between the new description's embedding and each seed's embedding, and the top `--num_seeds` are shown.
  - Default `-s` is 1 (L142); the data script passes `-s 4`.
  - Embedding model default: `text-embedding-ada-002` (L147).

**Results [paper]** (https://arxiv.org/html/2411.02272, ARC public validation, 400 tasks, pass@2):
- Table 1, 100k problems: induction 18.78% (2,048 samples), transduction 15.25%, ensemble 26.50%.
- Table 2, ARC-Potpourri, 400k: induction 38.00% (20k samples), transduction with TTT and reranking 43.00%,
  ensemble 56.75%.
- About 9% of train-consistent induction samples are false positives.
- The paper reports no equal-budget with/without ablation for the generator filters. No GPU-hours stated.

**REI applicability [inference].** The generator-plus-filter recipe needs no model at inference:
- run a program on generated inputs;
- reject non-determinism and symmetry violations;
- drop identity and degenerate pairs.
This is a cheap way for REI to manufacture its own curriculum from library programs. The large-LLM part (writing
the generators) can be an offline teacher. The induction/transduction complementarity is the strongest ARC finding,
but transduction needs a neural model.

## 5. Persistent program library as in-context hints for an LLM evolver (Pang 2025): code read

**What it does.**
- Each ARC task gets 5 Grok-4 programs per round, 2 rounds.
- The best program of each task is appended to a global library.
- For a new task, every library program is executed on the task's training inputs and scored. Two are drawn by
  softmax and shown to the LLM, with their failing-example diffs, as "a primitive that you can build upon".

**Code.** https://github.com/epang080516/arc_agi @ `2b1a3c12a38b8a62627b75d78fd0cd55eacff4a1` (README credits
Berman's code; the module layout matches it).
- Library type, `src/models.py` L166-174: a flat list of `Primitive(id, python_code_str)`. There is no
  abstraction, refactoring, dedup or pruning.
- Selection, `src/logic.py` `evaluate_primitive_weighed_async` L624-657 and
  `get_best_primitives_weighed_by_score_async` L659-712:
  - Score = number of train pairs exactly right + mean cell accuracy.
  - Softmax at temperature 1, then sample `k_top=2` without replacement (`run_tree` L986-991).
  - Each primitive execution times out at 5 s.
- Prompt, `src/models.py` L750-791: for each selected primitive, the code plus per-example input / wrong-output /
  expected / diff ASCII.
- Library update, `solve_challenge` L1228-1232 and `solve_challenge_with_accuracy` L1304-1308: the top program is
  appended **unconditionally**, even if it fits no training pair. The code's own TODO reads "only add primitive if
  top one scores better than best primitive on this task".
- Run settings:
  - `src/trees/experiments.py` L964-982: `grok_dreamcoder_tree` = 5 attempts of `Model.grok_4`, temperature 0.95,
    `fixes=[]`. The fix tree in `run_tree` is commented out (L1044-1062).
  - `src/submission.py`: 2 rounds (L286), batches of 60 tasks run concurrently (L287-296), so the library grows
    during a batch.
  - A task is skipped in round 2 only if both top attempts have train accuracy 1.0 (L281-284).
  - The seed library `saved_library_1000.pkl` loads only with `-e` (L164-171). Otherwise the library starts empty.
  - An optional LPN-embedding selector exists (`get_best_primitives_by_lpn_vmap` L429-492); it is off unless `-l`
    is given.
- Code vs. blog: the blog says "adds the best returned program", which the code does. The blog does not say that
  wrong programs are also added. No library ablation exists in the code or the blog.

**Results [paper/blog]** (https://ctpang.substack.com/p/arc-agi-2-sota-efficient-evolutionary):
- ARC-AGI-1: 77.1% at $2.56/task. ARC-AGI-2: 26.0% (semi-private).
- The $3.97/task ARC-AGI-2 cost appears only in Pang's X post, not on the blog page.
- 10 LLM calls per task. Seed library: 538 programs from 1,000 ARC-AGI-2 training tasks.
- **No with/without-library ablation** (blog, and none in the repository).

**REI applicability [inference].** Relevant to P1 as a retrieval rule: rank library items by executing them on the
task's inputs (exact pairs plus partial-credit similarity), then expose only the top few to the generator. For REI
that would mean running each library program on the task's inputs, scoring the outputs against the targets, and
seeding or biasing enumeration with the top-k. Two caveats:
- the cost is linear in library size (here O(538+) executions per task);
- the library's value is unmeasured.

## 6. Latent program search by gradient ascent (LPN, Bonnet & Macfarlane 2024): code read, low relevance

**What it does.** An encoder maps each I/O pair to a latent "program" vector. A decoder generates outputs
conditioned on the latent. At test time the latent is optimized by gradient ascent on the decoder log-likelihood of
the demo pairs. The best two latents over the whole trajectory are used.

**Code.** https://github.com/clement-bonnet/lpn @ `0adfe56b86d2cba5ae5794edb02da6399a96d98a`, `src/models/lpn.py`
`_get_gradient_ascent_context` L553-755:
- Starts from the mean encoder latent (L786-790).
- SGD or Adam with gradient-norm clip 1.0 (L711-719).
- Scans `num_steps` updates (L724-740).
- Keeps every intermediate latent and picks the best and second-best by log-prob (L742-753).
- `src/configs/arc_train.yaml` sets `latent_dim: 128`, `total_num_steps: 500000`, and eval with 20 steps at
  lr 0.1. The paper reports a 256-dim latent, 100k steps and 178M parameters for its ARC model, so the shipped
  config is not the paper's ARC configuration.
- Pang's repository bundles a copy (its `submission.py` loads with `num_steps 200, lr 1.0, adam`).

**Ablation [paper]** (https://arxiv.org/html/2411.08706, Table 11, ARC eval):
- Encoder init + gradient search: 9.10% at 10 steps, 15.50% at 200 steps.
- Encoder sampling only: 10.62% at 400.
- Gaussian init + gradient search: 10.75% at 400.
- Trained on re-arc only, about 2 days on a TPU v4-32.

**REI applicability [inference].** Low. It is transduction in a learned continuous space, not symbolic search, and
it needs a trained neural decoder at inference. The one transferable idea is "keep the best of the whole search
trajectory, not the endpoint".

---

## 7. Paper-only items (no code found or no code read)

- **Berman 2024, evolutionary test-time compute** (blog https://jeremyberman.substack.com/p/how-i-got-a-record-536-on-arc-agi;
  code link is on params.com, not GitHub, and I did not read it).
  - Equal-budget test on 60 training tasks at 200 calls: one generation of 200 solved 42/60, four generations of 50
    solved 45/60. A small sample, no variance reported.
  - 53.6% on ARC-AGI-Pub. The ARC 2024 report lists 53.6% semi-private and 58.5% public.
  - 2025 natural-language version: 79.6% ARC-AGI-1 at $8.42/task, 29.4% ARC-AGI-2 at $30.40/task (ARC Prize
    announcement as quoted in search results; not verified on the arcprize.org page).
- **LLM-guided enumerative SyGuS** (Li, Parsert, Polgreen, CAV 2024; https://arxiv.org/html/2403.03997v2; no code
  link in the paper). An LLM proposes a pCFG, or is called every n-th iteration, to reweight a top-down/A*
  enumerator. 609 SyGuS benchmarks (BV/LIA/INV, no strings), 600 s:

  | method | solved of 609 |
  |---|---|
  | GPT-3.5 alone | 303 |
  | A* enumerator, uniform weights | 309 |
  | A* with LLM pCFG | 322 |
  | A* with iterative LLM calls | 408 |
  | cvc5 | 415 |
  | portfolio LLM ∪ A*-pCFG | 488 |

  The "beats the SyGuS winner" claim rests on the portfolio. [inference] For REI: a one-shot LLM prior on the grammar
  adds only +13 tasks over uniform A*. The gain comes from the union with the LLM's own direct answers.
- **"Is Programming by Example solved by LLMs?"** (Li & Ellis 2024, https://arxiv.org/html/2406.08316; the
  checklist says no code release).
  - Fine-tuned DeepSeekCoder 7B/33B on 10k synthetic problems per domain, generated by prompting a 33B model with
    seed problems and labelling by execution.
  - Text editing (100 PROSE problems): 82% generalization vs. FlashFill's 33% (Table 1).
  - Out-of-distribution drop: PROSE accuracy falls from 76% to 59% when seeded with SyGuS instead of PROSE.
  - Relevant to P2/text [inference]: strings and many-example tasks remain the domain where a small fine-tuned model
    clearly beats classic synthesizers.
- **Scaling of solve rate with samples.**
  - Large Language Monkeys (Brown et al. 2024, https://arxiv.org/abs/2407.21787): coverage grows roughly
    log-linearly over four orders of magnitude (SWE-bench Lite 15.9% → 56% at 250 samples). Majority vote and
    reward models plateau after several hundred samples when no verifier exists.
  - Greenblatt: about +3 points per doubling.
  - SOAR: the 7B model plateaus after about 5.2k attempts.
  - LPN: saturates at about 200 gradient steps.
- **AlphaEvolve / FunSearch**: not reviewed in depth. Their reported gains are on open math and algorithm problems
  with a scalar evaluator, not program-by-example solve rates, so there is no comparable equal-budget number.

## 8. Cross-cutting conclusions for REI [inference]

1. **Learning from one's own search traces is the mechanism with the strongest equal-budget evidence.** CodeIt's
   relabelling (24 → 49 policy-only solves), SOAR's fine-tuning (for example 7B: 14.25 → 36.25 at 6k) and BARC's
   synthetic data all use it. All three need a neural guide. A small CPU guide trained offline on REI's relabelled
   enumerations is the transferable form. It is untested at REI's scale.
2. **Budget allocation beats uniform sampling.** Two examples: REx Thompson sampling (Beta(1 + 20h, 1 + 20(1−h) +
   N)) and Greenblatt's 0.75 geometric concentration on the nearest misses. Both are a few lines on top of any
   generator with a graded score.
3. **Library retrieval by execution** (Pang) is the only 2025 library mechanism at the top of ARC, and it is
   unablated. It adds every task's best program, even wrong ones, with no compression. That is the opposite of
   REI's abstraction-learning goal, and it says nothing about P1 at large library sizes.
4. **Selection matters.** Output-vote over train-consistent programs (Greenblatt), output dedup (SOAR), and
   anti-hardcoding filters (SOAR `rm_transduction`) are cheap and directly portable.
5. **Generators with execution filters** (BARC: determinism, color equivariance, non-identity) are a model-free way
   to build curricula and test sets from REI's own library.

## Completeness status (2026-12-22)

- **Code-checked at a pinned commit with file:line:** sections 1 (Greenblatt), 2 (SOAR), 3 (CodeIt), 4 (BARC),
  5 (Pang) and 6 (LPN).
- **Paper only:** section 7 (Berman 2024/2025, Li-Parsert-Polgreen, Li & Ellis, Large Language Monkeys) and section 0
  (ARC Prize reports).
- **Unchecked:**
  - Berman's code (hosted on params.com, not read).
  - Pang's $3.97/task ARC-AGI-2 cost (X post only).
  - SOAR GPU-hours (paper appendix not read).
  - AlphaEvolve / FunSearch (not reviewed).
- **Out of scope:** HySynth, which another agent covers.

## Three main caveats

1. Almost every headline gain above uses a 220M-123B neural model at inference. Only the bookkeeping parts
   (relabelling, bandit parent choice, vote, filters, execution-based retrieval) carry over to a CPU-only symbolic
   REI, and none has been shown at REI's scale or on list/text DSLs.
2. Several flagship comparisons are not at equal compute:
   - SOAR's column includes training generations;
   - Greenblatt's revision comparison is about 8k vs. about 4k samples;
   - Pang's library has no ablation at all;
   - CodeIt learns on the evaluation tasks themselves across 100 meta-iterations.
3. Code differs from papers in defaults: BARC samples 64 vs. 2,048-20k, SOAR's script uses a 3B model, LPN's config
   is not the paper's ARC model, and Pang's library adds wrong programs. Each repository was read at a single commit,
   and line numbers refer to that commit.
