# How the best systems scale program search, and what REI has not really tried (2026-12-22)

Owner request, via the main session. REI's three problems:
- **P1:** a growing vocabulary makes search explode.
- **P2:** representing a task does not mean solving it (multi-input tasks 0 of 12, text 4 of 14; figures from the main
  session's capability matrix, not in a committed record).
- **P3:** long programs built from known pieces are not reached (ASK-1 pre-test: 12 hard concepts, all operators
  offered, 4 acquired; 0 / 3 / 3 / 4 at 10 / 60 / 180 / 600 s).

**Method.** On the owner's instruction, each mechanism was read in the systems' **actual code** at pinned commits, with
papers and READMEs treated as claims to check against it.
- The clones are under `D:/Repos/arena/` (commits in `docs/research/arena-1-survey.md` on `claude/arena-1`). They were
  read as files only: nothing was run, no checkpoint or pickle was opened, and no benchmark test task or solution was
  read. HySynth and LILO have no license, so they are described here, never copied.
- Four research subagents wrote code-level notes, in [`how-others-scale-search/`](how-others-scale-search/) (A guidance,
  B libraries, C search and pruning, D 2024-2026). I checked their load-bearing claims in the source myself; each is
  marked "(checked)" below with its file and line. Everything else is cited from the notes.
- Labels: **[paper]** = the authors' claim, with a link; **[code]** = read in the repository; **[inference]** = my
  reading. "Paper only" = no code read.

Existing notes are built on, not repeated: `efficient-program-search.md`, `lit-review-development.md`,
`library-relevance-and-forgetting.md`, `neuro-c-proposal.md`, `arena-1-survey.md`.

---

## 0. Summary (blunt)

1. **Our neural negatives rule out only small versions.**
   - NEURO-C2 is a linear pointer scorer trained on 1,500 generated tasks of depth 1 to 2 (16,160 samples). NEURO-A is a
     192-128-64 MLP trained on 29,202 examples.
   - CrossBeam trained on up to 10 million tasks and LambdaBeam on about 6.5 million, each for about a week on 8 V100s;
     their training targets reach weight 10 to 15.
   - That is 3 to 4 orders of magnitude more data, on targets several steps deeper. Learned guidance has not been
     tested at a scale where it worked for anyone.
2. **What carries most of the measured gains elsewhere is cheap and symbolic, not the neural part.**
   - ExeDec's no-subgoal ablation keeps step-by-step execution and gets most of the gain (generalization average 80.2
     vs 87.0 with subgoals, 42.4 for the whole-program baseline; RobustFill).
   - Probe learns a per-task grammar from partial solutions with no training at all: 116 vs 93 of 210 at 10 minutes,
     and 25 vs 9 on the larger string grammar, exactly the P1 regime.
   - Eco Search's authors say their learned priors are close to uniform; the gain is enumeration engineering.
   - HySynth's LLM signal is flattened to at most about 2:1 by its own ARC smoothing code and still helps. That
     suggests the gain comes from dropping operators the samples never use.
3. **REI has never tried a per-task learned or adapted grammar over its own vocabulary.** It has tried:
   - fixed op-cost tiers from a classifier (NEURO-A: +5 on dev592 at work 10 s, parked for one extra wrong fit and a
     wall-clock loss);
   - relevance offers and caps (LIB-BOUND, One REI's 8 groups).
   
   It has never tried a Probe-style update inside one search, or a DreamCoder-style recognition model that prices
   library entries per task. DreamCoder's recognition model is small: a bidirectional GRU with hidden size 64, an MLP
   with one hidden layer of 64, 5,000 steps per iteration.
4. **Several outside "same budget" ablations are not.**
   - DreamCoder's full model searches each training task twice per iteration; each ablation searches once.
   - DreamCoder's "no library" arm is a different intervention in lists than in the other domains.
   - CrossBeam's 50k-candidate baselines are borrowed from the BUSTLE paper, and its own enumeration script uses 30 s.
   - LambdaBeam's paper reports widths and depths that no shipped config uses.
   
   The outside effect sizes are upper bounds.
5. **Today's profile of REI (FAILURE-PROFILER, `claude/failure-profiler-freeze` 74fa69d) points at our own waste first.**
   - 74.9 % of generated candidates repeat a known behaviour.
   - conceptgraph-v1 and macfac-v1 spent 2.8 and 1.9 times their allotment.
   - conceptgraph spent 763 of about 4,330 reference seconds for 3 finds, and decompose 516 s for 5 finds.
   - The best partial match on a failed task is 0 visible cases at the median, so Probe's signal (whole-example partial
     fits) will be weak on most of REI's failures.

---

## 1. REI's search today, in code (the reference point)

| part | where | what it does |
|---|---|---|
| bottom-up enumerator | `engine/exnihilo/search.py:59` `_gen`; `:145` `_try` | Builds level `lvl` from programs at `lvl - op_cost(op)` (unary, binary, ternary operators, then macros and higher-order `[op, F, p]`). Every candidate runs on the visible inputs; a repeated output vector is dropped (`seen`); a lighter duplicate relocates the behaviour to the cheaper level. Exhaustive within a level: no learned order, no sampling. |
| higher-order bodies | `search.py:216` `make_pools_count` | Element functions come from a fixed per-process pool (count-built, cap 1,500), not from the task. |
| native counterpart | `rei/native_enum.py:28` `NativeEnumerator` | Exact native version of the same order and charges. |
| several inputs | `rei/lang_str.py:88` `selectors_for` | A task's arguments arrive packed in one input; typed selectors `d_a<i><k>` are installed per task as unary operators (on in the single-shot profile). An argument is reached at level 1, the same cost as an input leaf at weight 1 in CrossBeam or LambdaBeam **[inference from code]**. |
| constants | `rei/const1.py:578` `stage` | No literals in the kernel. The CONST stage instantiates skeletons with data-derived and constraint-solved constants. String literals are data-derived only in LANG-STR's backward step (`lang_str.py:61` `lit_name`). |
| deduction | `rei/deduce.py:225` `deduce` | Execution-guided chains: apply structural library steps to the visible inputs, keep new intermediate values (dedup by value), up to 3 steps, and look for a core that maps them to the outputs. This is ExeDec's "execute each step and carry the value forward", without a learned model. |
| composition | `rei/compose1.py:145` `stage` | `y = COMBINE(A(x), B(x))`: index a forward pool by output lengths and look up the complement branch in the behaviour table. |
| learned operand selection | `rei/neuro_c2.py:336` `propose`, `:283` `UniqueRandomizer`, `:540` `generate_task` | A CrossBeam re-implementation: K = 10 tuples per operator, at most 100 draws, sampling without replacement. Linear scorer per (operator, position) on property bits. Trained on tasks of depth 1 to 2 over a 150-value pool, with 0.05 s of enumeration per task. Runs after the ordinary solve fails. |
| library growth | `rei/solver.py:698` `consolidate` | Recursive subtree library (count x (size - 1)). LIB-BOUND caps eligible entries; One REI offers at most 8 behaviour groups. |

---

## 2. Mechanisms

Each row of the "REI" part says what REI did, with its record, at what scale compared with theirs, and whether our
result rules the mechanism out.

### 2.1 Trained guidance inside bottom-up search: BUSTLE, CrossBeam, LambdaBeam

**How it works in code** (notes A, sections 1-3):
- **LambdaBeam** (`61986dc`):
  - **Table and loop.** The table starts with constants -1 to 4, one row per input and two free variables. For each of
    28 operations in turn, the model reads an I/O embedding and every table value's embedding plus its weight. It
    emits pointer sequences: arguments, then variable tokens for lambda arguments.
  - **Sampling.** UniqueRandomizer draws distinct argument lists until there are 10 new kept values or 100 draws
    (checked: `lambdabeam/algorithm/synthesis.py:384-386`).
  - **Duplicates.** A concrete value is a duplicate if its outputs on the examples repeat. A lambda is a duplicate only
    if its *expression* repeats (checked: `dsl/value.py:38-75`), so behaviourally equal lambdas are both kept.
  - **Restarts.** A fresh search every 6 s (handwritten) or 30 s (synthetic) within 600 s (`run_lambdabeam.sh`).
  - **Training.** On-policy: when the ground-truth argument list is not in the beam it is forced into the table
    (`synthesis.py:432-462`). The loss is NLL over the whole table, with no type mask in training.
  - **Data.** Exhaustive enumeration on random inputs, 1 hour per search, 10,000 searches, 200 tasks per weight, and
    only expressions that use every input (`datasets/bottom_up_data_generation.py:38-137`).
- **CrossBeam** (`c43cb52`):
  - Same skeleton without lambdas, with one shared argument LSTM.
  - Constants: `['', 0, 1, 2, 3, 99]` plus longest common substrings and delimiters found in the examples
    (`datasets/bustle_data.py:104-139`).
  - Budget: checked once per operation.
- **BUSTLE**: the model can only *delay* a value (`w' = w + 5 - delta`), so the search stays complete [paper; the
  third-party re-creation follows it].

**Authors' ablations [paper].** LambdaBeam has no ablation that removes the learned policy; it shows with vs without
restarts, in figures only, with "67.2 out of 100" handwritten tasks with restarts at 600 s
([arXiv 2306.02049](https://arxiv.org/abs/2306.02049), Section 4.3). CrossBeam's random-training, beam and sampling
ablations are figure-only ("worse than normal CrossBeam but better than all prior approaches",
[arXiv 2203.10452](https://arxiv.org/abs/2203.10452), Section 4.1). At 50,000 candidates on 127 string tasks: CrossBeam
95.4 vs BUSTLE 59; at 30 s wall: CrossBeam (Python) 91.8, plain enumeration (Python) 74, BUSTLE (Java) 112.

**Training scale [paper, data volumes checked in scripts].**
- CrossBeam: up to 10M tasks, 8 V100, up to 5 days.
- LambdaBeam: about 6.5M tasks, about a week on 8 V100. The paper says about 13M parameters; the code's widths do not
  match the paper's description, and the released checkpoint's size is unverified.
- BUSTLE: 200k examples, a few hours on CPU.

**Code vs paper.**
- LambdaBeam: the LSTM is 1 layer (paper: 3), the widths follow `embed_dim`, and the head is `[256, 1]` (checked:
  `model/deepcoder_model.py:30-62`). Two training configs use a weight curriculum the paper does not mention.
- CrossBeam's pointer score is an MLP, not the dot product in the paper.
- CrossBeam's own enumeration baseline script runs 30 s, not 50k candidates.

**REI.**
- **NEURO-C2** ([RESULT4](../../experiments/NEURO-C2/RESULT4.md)): in the default, 243/9 vs 241/9.
  - Scale: a linear scorer, 1,500 tasks of depth 1 to 2, 16,160 samples, a 150-value pool.
  - Against CrossBeam: about 6,000 times fewer tasks, targets 1 to 2 operations deep instead of weight 3 to 10, and no
    hidden layer.
- **NEURO-A** ([RESULT2](../../experiments/NEURO-A/RESULT2.md)): learned operator-cost tiers, 29,202 examples from 3,234
  programs, MLP 192-128-64.
  - dev592 175 -> 180 at work 10 s; parked for one extra wrong fit and a wall loss.
- **GUIDE-1 / NEURO-B** ([RESULT-P3](../../experiments/GUIDE-1/RESULT-P3.md)): logistic property guidance, 265/19 vs
  266/20.

**Does it rule the mechanism out?** **No.** It rules out a linear or small-MLP guide trained on shallow generated tasks.
The mechanism's evidence is at 10^6 to 10^7 training tasks with deep targets. One positive sign: NEURO-A's +5 at work
says even a crude prior helps when not undone by wall time.

### 2.2 Execution-state policies and step-by-step execution: PCCoder, ExeDec

**How it works in code** (notes A section 4; C section 1):
- **PCCoder** (`82bfc5a`): beam search over straight-line statements, with the full execution state of every variable
  as model input. There is no observational-equivalence pruning across beams, and beams restart with widening.
- **ExeDec** (`ef046ce`):
  - **Models.** A SpecDecomposer Transformer predicts the next subgoal (per-example intermediate outputs); a
    Synthesizer predicts one step; the step is executed and the state extended.
  - **Search.** One global beam of 10 over the whole process (`spec_decomposition/end_to_end_predict.py`, main loop
    l.1061-1368). Duplicates in the beam are removed by execution trace (l.1268-1276).
  - **Checks.** In the DeepCoder domain the executed result is never checked against the predicted subgoal
    (l.729-735, 1252-1257). Success means matching the given examples (l.1372-1389).

**Authors' ablations [paper].**
- PCCoder without execution state: 4 % vs 83 % (1,000 programs of length 8,
  [arXiv 1809.04682](https://arxiv.org/abs/1809.04682), Tables 5-6).
- ExeDec ([ar5iv 2307.13883](https://ar5iv.labs.arxiv.org/html/2307.13883), Table 2, beam 10, generalization average):

  | | RobustFill | DeepCoder |
  |---|---|---|
  | ExeDec | 87.0 | 23.1 |
  | no subgoals (joint) | 80.2 | 18.1 |
  | whole-program Transformer | 42.4 | 5.7 |

  In distribution, the no-subgoal arm beats ExeDec on DeepCoder: 64.7 vs 61.2.

**Training scale.** ExeDec: about 64M programs, 500K steps, 8 TPU v2, about 1 day (RobustFill) or 5 h (DeepCoder) per
model [paper and scripts]. PCCoder: 79k to 143k programs.

**REI.**
- REI's `deduce` is execution-guided chaining over structural steps (`rei/deduce.py:225`), symbolic and exact.
- decompose-v1 is in the plan.
- DEV-4's decompose-v2 produced 0 solves because it ran last with about 3 s ([RESULT](../../experiments/DEV-4-decompose2/RESULT.md)).
- The profiler shows decompose spending 516 reference s for 5 finds over 592 tasks.

**Does it rule the mechanism out?** **The cheap half REI has.** In ExeDec, step execution carries most of the gain
(42.4 -> 80.2); the learned subgoals add about 5 to 7 points out of distribution and lose 3.5 in distribution
[inference from Table 2]. REI never tried *learned* subgoal prediction. Its decomposition stages are not tests of it: a
fixed decomposer starved of time is not evidence about a trained one.

### 2.3 Recognition model plus library learning: DreamCoder

**How it works in code** (notes B section 1; `dreamcoder-ec` `cb0e63f`):
- **Search.** Top-down, typed enumeration in 1.5-nat bands. Each band is a fresh OCaml solver process. It keeps going
  until 5 solutions per task.
- **No symmetry pruning.** The symmetry rules are stubbed to `false` (checked: `solvers/enumeration.ml:40-79`).
- **No dedup during wake search.** Wake search never merges programs by output; output deduplication is used only when
  generating dreams.
- **Recognition model.** A bidirectional GRU, H = 64, averaged over examples; the paper says max-pool. It outputs a
  full-rank *bigram* grammar over the current library (`dreamcoder/recognition.py:134-157`, `:1165-1317`). Training:
  5,000 steps or 1 h, half replays and half dreams.
- **Compression** (OCaml):
  - Keep the top 2 programs per task and refactor by up to 3 inverse-beta rounds.
  - Candidates must occur in 2 or more tasks (checked: `solvers/compression.ml:493`).
  - Score = log-likelihood - 1.0 x |library| - 1.5 x total size. Up to 99 inventions per sleep; nothing is ever pruned.
  - The compressor runs on 2 CPUs, hard-coded (checked: `dreamcoder/compression.py:117`). `aic > 500` turns library
    learning off (checked: `compression.ml:840`).
- **Unequal training search.** With recognition on, each training task is searched twice per iteration, once from the
  library grammar and once from the recognition grammar; each ablation searches once (`dreamcoder.py:405-455`).

**Authors' ablations [paper; read off PLDI Fig. 7A, about ±5 points,
[PDF](https://www.neurosymbolic.org/papers/EllisWNSMHCST21.pdf)].** Held-out solve %:

| domain | full | no abstraction | no recognition | EC |
|---|---|---|---|---|
| lists | 92 | 78 | 42 | 42 |
| text | 74 | 62 | 40 | 32 |
| LOGO | 92 | 57 | 40 | 6 |
| towers | 97 | 62 | 60 | 10 |

The "no abstraction" arm is different by domain: lists only freeze the library; the other domains also remove the
library-grammar search (`official_figures`).

**Training scale.** About a day on 20 to 100 CPUs per run [paper]; 20 iterations of 720 s wake search in batches of 10
(lists). The recognition network is small.

**REI.**
- Library learning works on its own here:
  - AB-2: recursive library +31 of 160 ([RESULT](../../experiments/AB-2-search-reach/RESULT.md));
  - DEV-3: named abstractions, +4 at L3;
  - LIB-1: LIB-BOUND, lifelong default by owner decision.
- VOCAB-P7 adapted DreamCoder's compression *score* alone and was negative twice, then closed
  ([RESULT](../../experiments/VOCAB-P7/RESULT.md)).
- REI has **no recognition model**: nothing prices library entries per task except relevance offers and caps.

**Does it rule the mechanism out?** **No, and VOCAB-P7 is what DreamCoder's own curves predict.** In DreamCoder,
abstraction without recognition is the weak arm: lists 42, EC level. A library whose entries are all equally cheap
grows the branching factor (P1). DreamCoder's answer is per-task weights from a small learned model, and REI has never
built that half. The recognition model is cheap enough to train on a CPU at REI's scale [inference from its size].

### 2.4 Library compression: Stitch, LILO, AbstractBeam

**How it works in code** (notes B sections 2-4):
- **Stitch** (`350804b`): top-down synthesis of one abstraction at a time, branch-and-bound on a compression bound
  (`compression.rs:944-1155`). Defaults: 3 iterations, arity 2.
- **LILO** (`7812c49`, described only): every iteration *deletes* all abstractions and re-runs Stitch (10 iterations,
  arity 3, structure penalty off), so the library never exceeds 10 (`stitch_proposer.py:77-80, 216-223`).
- **AbstractBeam** (`133a63b`): Stitch on LambdaBeam's solutions. Inventions are never removed, and the cap resets on
  every call.

**Authors' ablations [paper].**
- Stitch reports speed and memory only (1,000 to 10,000 times faster than DreamCoder's compressor), with no end-to-end
  solve rates.
- LILO ([arXiv 2310.19791](https://arxiv.org/abs/2310.19791), Table 1): LOGO 48.95 vs 21.02 without search. Plain
  enumeration with LILO's library reaches LOGO 41.14 vs 0.90 with the base DSL.
- AbstractBeam ([arXiv 2405.17514](https://arxiv.org/abs/2405.17514)): handwritten 53.6 vs 50.2 and 39.6 vs 36.0; no
  difference on synthetic tasks. Its two arms differ in several training settings besides the library (two configs
  in the repo).

**REI.**
- LIB-BOUND (cap 4 eligible entries; demotion after unused offers) and One REI's 8 behaviour groups are REI's growth
  brakes, closer to LILO's rebuild-and-cap than to DreamCoder's MDL.
- VOCAB-P7 is REI's compression test.

**Does it rule the mechanism out?** **Mostly settled, and not a lever for P1 by itself.** Nobody shows a large solve gain
from compression alone. The one large number (LILO's 41 vs 1) compares a learned library with none, which REI already
has. Bounding the library matters more than how it is compressed [inference].

### 2.5 Probabilistic and cost-guided search: Probe, HySynth, DeepSynth / Eco Search

**How it works in code** (notes C sections 2-4):
- **Probe** (`4d1d43d`):
  - Bottom-up in integer cost order, cost = round(-log2 p).
  - Each new set of passed examples marks a partial solution, and every rule in it gets `p := p^(1 - fit)` (checked:
    `src/main/scala/enumeration/ProbUpdate.scala:98-124`). This compounds across restarts, and the guard compares a
    stored probability with `1 - fit`, which differs from the paper's formula.
  - Restart every 6 x C cost levels, only if a new partial solution appeared. A restart discards the bank.
  - Each input variable and each literal has its own weight.
  - The ablation is the same code path with `probBased` off.
- **HySynth** (`f839739`, described only):
  - It counts DSL rule uses in about 100 GPT-4o samples per task and turns the counts into costs.
  - In the ARC path, smoothing adds 1 to already-normalized frequencies (`compute_pcfg.py:172-215`), flattening the
    signal to at most about 2:1.
  - The ARC runner's cost call is commented out (checked: `run_synthesize.py:154`).
  - Its ARC synthesizer is divide-and-conquer: transforms credited per pixel, greedy set cover, then a filter per
    transform.
- **DeepSynth2 / Eco Search** (`ca8451e`):
  - An LSTM + MLP outputs a bigram PCFG; Eco Search enumerates in cost order with constant delay.
  - All input variables share a fixed 0.2 probability mass (`det_grammar_predictor.py:166-190`).
  - Observational-equivalence pruning is off unless asked (`examples/pbe/solve.py:70, 112-118`).

**Authors' ablations [paper].**
- Probe ([ar5iv 2010.08663](https://ar5iv.labs.arxiv.org/html/2010.08663), Fig. 13, 10 min): 116 vs 93 of 210
  (size-based). Extended string grammar: 25 vs 9. Circuit: tie.
- HySynth ([arXiv 2405.15880](https://arxiv.org/abs/2405.15880)): 58 % guided vs 40 % unguided vs 6 % LLM alone, on 299
  tasks.
- Eco Search ([arXiv 2412.17330](https://arxiv.org/html/2412.17330), Table 3, 300 s): FlashFill 129.6 vs Heap 76.4;
  DeepCoder 633.4 vs 563.8. The learned priors are near uniform (Section 5.3).

**Training scale.** Probe: none. HySynth: 100 LLM samples per task. Eco Search: model trained on 1,000 synthetic
programs for 10 epochs.

**REI.**
- NEURO-A's cost tiers are the only learned order REI tried (see 2.1).
- The native enumerator accepts per-operator costs: `NativeEnumerator.OP_COST`, merged for NEURO-A run 2.
- **Probe's per-task update was never tried.**

**Does it rule the mechanism out?** **Untested.** Probe's gain grows with grammar size, which is REI's P1. Its signal
needs programs that fit some examples, and the profiler says REI's failures rarely have them: the best partial match
is 0 cases at the median, 40 of 410 tasks with a useful partial. Part of the gain should be cheap to get; the rest
needs a finer partial signal, such as per-element or per-property matches (NC2's target-relative features already
compute some).

### 2.6 Learned decomposition into subgoals: ExeDec, TIIPS, HySynth's set cover

**ExeDec**: see 2.2; its subgoals add 5 to 7 points out of distribution. **TIIPS** ([arXiv 2505.14744](https://arxiv.org/abs/2505.14744)):
paper only; no numbers extracted. **HySynth's ARC synthesizer** (code, described only) is a symbolic decomposition:
- enumerate transforms;
- credit each with the output pixels it gets right;
- greedy set cover;
- synthesize a selecting filter per chosen transform.

**REI.**
- decompose-v1 (in the plan), decompose-v2 (DEV-4, starved), SM-1 state machines.
- COMPOSE-1b's partial lookup (+6, [RESULT](../../experiments/CONST-COMPOSE-1/RESULT-COMPOSE-1b.md)).
- REI has no learned subgoal model and no cover-then-select decomposition over output parts.

**Does it rule the mechanism out?** No: decomposition was only tried in fixed forms and with little time.

### 2.7 Version-space, type and abstraction pruning: FlashMeta, Blaze, Synquid (paper only)

- **Blaze** ([ar5iv 1710.07740](https://ar5iv.labs.arxiv.org/html/1710.07740)): abstraction-refinement tree automata.
  Strings 90 vs 56 for the same automaton without abstraction, 10 min. Matrix 39 vs 27.
- **Synquid** ([ar5iv 1510.08419](https://ar5iv.labs.arxiv.org/html/1510.08419)): refinement types. It needs logical
  specifications REI does not have.
- **FlashMeta**: hand-written witness functions; no same-budget numbers found.

**REI.**
- Certified inverse witnesses (`exnihilo/backward.py`) and COMPOSE-1's complement lookup are REI's deductive pruning.
- Types restrict operators (`rei/seqtypes.py`).
- Abstraction refinement was never tried.

**Does it rule the mechanism out?** Untested. Blaze's 90 vs 56 is the largest symbolic pruning gain in this review, but
it needs a hand-designed abstract domain per DSL [inference]: high design cost, unclear fit with a growing library.

### 2.8 Learned value functions on partial programs (paper only)

**Ellis et al. 2019** ([arXiv 1906.04604](https://arxiv.org/abs/1906.04604)): policy plus value plus SMC. Value vs no
value appears only in figures.

**REI.**
- The VERIFIER ranks *finished* hypotheses, not partial ones: run 1 dev592 175 -> 166, run 2 175 -> 173, parked
  ([RESULT2](../../experiments/VERIFIER/RESULT2.md)).
- No value function guides REI's search.

**Does it rule the mechanism out?** No. Untested, and outside evidence is weak (figures only).

### 2.9 Several inputs

| system | how inputs enter (code) |
|---|---|
| LambdaBeam | one table row per input at weight 1; encoder pads or truncates to 3 inputs; training keeps only expressions that use every input |
| CrossBeam | one table row per input; no "uses every input" filter |
| Probe | one leaf per parameter, each with its own learnable weight |
| DeepSynth | all inputs share a fixed 0.2 probability mass, uniformly |
| ExeDec (DeepCoder) | inputs are state variables; 1 to 2 per task in the data |
| REI | packed input plus typed selectors as unary operators (`lang_str.py:88`): argument access costs one level, like a leaf |

No paper in this review reports solve rate as a function of the number of inputs.

**[inference]** Representation cost alone does not explain REI's 0 of 12. The other stages are built around one
list input: deduce's structural chains, compose1's forward pool and NC2's operator set. Two training-data choices are
worth copying: LambdaBeam's "every input used" filter, and Probe's per-input weights.

### 2.10 Loops and recursion

- DreamCoder builds recursion through a fix-point primitive (`solvers/enumeration.ml:451-493`).
- LambdaBeam builds lambdas by MERGE with at most 2 variables, over integers only (`dsl/operation_base.py:64-146`).
- DeepCoder-style DSLs (ExeDec, DeepSynth) offer a fixed menu of lambdas.
- Burst and Synquid (paper only) reach recursive programs from specifications.

**REI.** Fixed element pools for bodies (`search.py:216`); taught procedures (CS-1, ARGCOMP-1, gains established);
state machines (SM-1).

**Does it rule the mechanism out?** Not a focus here: REI's taught procedures already supply loops for P3; the gap is
search over bodies drawn from the task rather than a fixed pool.

### 2.11 Large-scale synthetic task generation and learning from one's own traces

**How it works in code** (notes A, B, D):
- CrossBeam and LambdaBeam train on tasks cut from exhaustive enumerations on random inputs (10,000 searches each).
- DreamCoder's dreams enumerate the current library grammar, deduplicate by output and keep at most 50,000.
- CodeIt (`641bb38`) relabels every sampled program as a task defined by its own outputs.
- SOAR (`8ed0890`) refines with a Beta bandit (`rex.py:109-111`) and fine-tunes on relabelled traces.
- BARC (`a7b51a6`) filters LLM-written generators by execution (`generate_problems.py:164-254`).

**Authors' ablations [paper].**
- CodeIt without relabelling: 24 vs 49 of 400 policy solves ([arXiv 2402.04858](https://arxiv.org/html/2402.04858),
  Table 2). It learns on the evaluation tasks themselves.
- SOAR 7B at 6k candidates: sampling 5.63 %, with refinement 14.25 %, after self-training 36.25 %; the last uses extra
  compute ([arXiv 2507.14172](https://arxiv.org/html/2507.14172), Table 1).
- BARC induction: 18.8 % with 100k vs 38 % with 400k generated problems ([arXiv 2411.02272](https://arxiv.org/html/2411.02272)).

**REI.**
- TEACH: 55 generated families, in the default ([RESULT](../../experiments/TEACH/RESULT.md)).
- DREAM-2: targeted self-study, negative ([RESULT2](../../experiments/DREAM-2/RESULT2.md)).
- NC2's generator: depth 1 to 2 (`neuro_c2.py:540`).
- REI keeps on the order of 10^3 new behaviours per bidir run (2,000 to 3,600 in local planted runs), so relabelled training
  data is available for free and is unused [inference].

**Does it rule the mechanism out?** No. REI's generated sets are 10^2 to 10^3 tasks; the mechanism's evidence starts at
10^5.

### 2.12 2024-2026, field level (paper; notes D section 0)

- ARC Prize 2024: pure DSL brute force 20 %; LLM-guided synthesis about level with DSL search near 40 %; every top
  score ensembles induction with transduction ([arXiv 2412.04604](https://arxiv.org/html/2412.04604v2)).
- ARC Prize 2025 calls per-task refinement loops the theme of the year; the ARC-AGI-2 Kaggle leader scored 24.03 %
  ([arXiv 2601.10904](https://arxiv.org/html/2601.10904)).
- What transfers to a CPU-only REI is bookkeeping, not models [inference, notes D section 8]: relabelling, bandit
  choice of what to refine, output voting among fitting programs, anti-hard-coding filters, and ranking library items
  by running them.

---

## 3. What our negatives rule out

| mechanism | REI's test | their scale | ruled out? |
|---|---|---|---|
| learned argument selection (CrossBeam) | NC2: linear, 1,500 tasks of depth 1-2; +2 in default | 10M tasks, deep targets, 8 GPU-weeks | only the small version |
| learned operator prior (DeepCoder / Eco) | NEURO-A: MLP, 29k examples; +5 at work, parked on wrong fits and wall | 1k-10k tasks (Eco), priors near uniform | no; it was positive on the work budget |
| property-guided search | GUIDE-1: logistic | BUSTLE: 200k examples | weakly |
| recognition-priced library (DreamCoder) | never | GRU-64, 5k steps per iteration | untested |
| compression scoring | VOCAB-P7: closed | DreamCoder MDL, Stitch | consistent with DreamCoder: compression without recognition is weak |
| per-task grammar from partial fits (Probe) | never | no training | untested |
| learned subgoals (ExeDec) | never; fixed decomposers starved of time | 64M programs | untested |
| value function on partial programs | never (the verifier is post-hoc) | figures only | untested |
| relabelled self-training (CodeIt, SOAR) | never at scale | 10^5 to 10^6 relabelled tasks | untested |

---

## 4. What to build: ranked, at most five

Costs are Verda estimates. Profiler-sized CPU runs cost about $0.15 (FAILURE-PROFILER: 6.7 min, 407.92 -> 407.77 USD);
a dev592 + dev83 + SM55 work-10-s comparison is under $1. GPU prices on Verda were not checked; GPU costs below assume
$2 to $3 per GPU-hour and are labelled estimates. The standing cap is $50 per day.

**1. Meter the memory peers by work, and give their overrun back to the search (P1, P3). No training.**
- **Why.** conceptgraph-v1 and macfac-v1 turn seconds into a candidate count at a fixed rate and read no meter
  ([ASK-1 pre-test RESULT](../../experiments/ASK1-PRETEST/RESULT.md)). On dev592 they spent 2.8 and 1.9 times their allotment, about 1,300 of 4,330 reference
  seconds, for 70 finds (3 of them by conceptgraph); decompose spent 516 s for 5.
- **Outside support.** SOAR's bandit and Greenblatt's geometric allocation both put budget where it pays (notes D).
- **Composes with One REI and ASK-1.** Every lifelong solve gets the same reallocation, and lesson solves in ASK-1 get
  more depth.
- **First test.** Charge the peers by work at their allotment and pass the remainder on, on the single-shot default,
  work 10 s, dev592 + dev83 + SM55. **Go** if hidden-valid rises by at least 5 in total, with wrong fits up by at most
  1 and no set down.
- **Cost.** Under $1. Expected effect is modest (EFFORT-1: more budget recovers little) [inference].

**2. Per-task adaptive costs inside the search (Probe, adapted) (P1, P3). No training.**
- **Mechanism.** During one solve, behaviours that match part of the target make the operators and library entries they
  use cheaper, and the search continues at the new costs. REI's native enumerator already takes per-operator costs.
  The partial signal must be finer than Probe's whole-example fit (median 0 on REI's failures): use per-element and
  per-property matches.
- **Why.** Probe's gain is largest on the larger grammar (25 vs 9), which is P1. Nothing in REI adapts costs within a
  task.
- **Composes with One REI and ASK-1.** One REI's growing library gets per-task prices instead of all costing 1. An
  ASK-1 lesson's new concept enters cheap only where it fits.
- **First test.** dev592 single shot and One REI's L2 + L3 ON arm at work 10 s. **Go** if dev592 rises by at least 5
  and One REI ON by at least 5, with wrong fits up by at most 1 in each. A Probe-faithful arm (whole-example fit only)
  runs beside it to measure the value of the finer signal.
- **Cost.** About $1 to $3 (two CPU runs plus a smoke).

**3. A small recognition model that prices library entries per task (DreamCoder's missing half) (P1). Small training,
CPU.**
- **Mechanism.** It reads the visible examples and outputs weights over One REI's library (and base operators), which
  become per-task costs for the enumerator. It is trained on One REI's own solved tasks plus dreams enumerated from the
  current library (DreamCoder's recipe: output-deduplicated, at most 50k).
- **Why.** In DreamCoder, abstraction without recognition is the weak arm (lists 42 vs 92). VOCAB-P7's negative fits
  that picture. The model is small (GRU-64, 5,000 steps per iteration).
- **Composes with One REI and ASK-1.** It is the pricing layer One REI needs as its library grows. Its confidence (how
  flat the predicted weights are) is a candidate visible signal for ASK-1's "when to ask", which the profiler just
  showed stop reasons cannot provide. That is untested.
- **First test.** An offline gate first, then a run. Offline: on held-out One REI tasks, does the true solution's entry
  rank in the model's top 8 more often than under One REI's current relevance order? **Go** if top-8 recall improves by
  at least 15 points. Then ON + recognition vs ON on L2 + L3: **go** if at least +5 with wrong fits up by at most 1.
- **Cost.** CPU training, minutes to hours per iteration; under $5 total. Needs training: about 10^4 to 10^5 dreams and
  replays per iteration.

**4. A real-scale learned guide trained on REI's own relabelled enumerations (P1, P3). Needs real training.**
- **Mechanism.** A CrossBeam / LambdaBeam-style argument policy for compose and bidir. Training data is cut from REI's
  own enumerations on generated inputs: every kept behaviour becomes a task, LambdaBeam keeps only expressions that use
  every input, and targets reach REI's level 6 to 10.
- **Why.** This is the only mechanism whose evidence requires scale. Our small screens (NC2, NEURO-A) do not test it,
  and the evidence says it needs 10^6 to 10^7 tasks.
- **Composes with One REI and ASK-1.** Retrain from the current DSL after library changes, as AbstractBeam does;
  lessons add training targets.
- **First test.** An offline gate before any search run. On 10k held-out relabelled tasks of depth 3 to 5, the
  ground-truth argument tuple must be in the top 10 proposals at least 80 % of the time (NC2 missed about 60 % of
  actions on generated tasks). Then dev592 work 10 s: **go** if at least +10 hidden-valid with wrong fits up by at most 2.
- **Cost estimate.**
  - Data: 1M tasks from about 100 to 300 CPU-hours of enumeration on Verda, about $10 to $30 [inference].
  - Training: a scaled-down model (1 to 3M parameters) on 1 GPU for 1 to 2 days, about $50 to $150. That exceeds the
    daily cap and needs the owner's approval.
  - LambdaBeam's full scale (8 GPUs, a week, about $2,700 to $4,000) is not proposed.
- Neural guidance stays paused as small screens; this item says why the small screens were not informative.

**5. Multi-input and text: diagnose first, then argument-aware stages and data-derived constant leaves (P2). No training.**
- **Mechanism.** Every stage seeds its pools from each argument, not only from the packed input. Constants found in the
  examples become level-1 leaves for bidir and compose, as CrossBeam's string extractor does: common substrings,
  delimiters, and REI's CONST-1 data-derived numbers.
- **Why.** The code comparison shows argument access already costs the same as in CrossBeam and LambdaBeam (2.9), so the
  0 of 12 is probably in the stages, not in the representation.
- **First test.** Run the FAILURE-PROFILER on the 26 capability tasks (12 multi-input, 14 text) to see which stage gets
  closest. Build only if at least half the failures show a stage that reached the needed depth on one argument but not
  across arguments. Then **go** if at least +3 of 26 with no dev592 loss.
- **Cost.** Under $1 per run.

Not proposed:
- Blaze-style abstraction refinement: large design cost per DSL, poor fit with a growing library.
- Learned subgoals (ExeDec): its own ablation shows step execution, which REI has, carries most of the gain.
- More compression work: no outside evidence of large solve gains from compression alone.

---

## 5. Limits of this review

- **Code coverage.** Code was read at single commits; paper numbers may come from other branches (Eco Search cites
  `jair_rerun`). Line numbers hold only for the commits named.
- **Paper only.** FlashMeta, Neo, Blaze, Synquid, Burst, TIIPS, Ellis 2019, Babble and the ARC Prize reports.
- **Figures, not tables.** DreamCoder's, CrossBeam's and LambdaBeam's ablation numbers are read from figures or
  quoted text.
- **Unequal budgets.** Several outside comparisons are not equal-compute: DreamCoder's doubled training search, SOAR's
  training generations, and CodeIt learning on its evaluation tasks.
- **Unverified sources.** The multi-input and text counts (0 of 12, 4 of 14) come from the main session's capability
  matrix; I did not find a committed record of them.
- **Estimates.** GPU costs are estimates; Verda GPU prices were not checked.
- **Not reviewed.** AlphaEvolve and FunSearch.
