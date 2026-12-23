# ARENA-1 step 1: survey of outside program-synthesis systems

2026-12-22. Secondary track (owner). This is reading only: no outside code was run, no checkpoint or pickle was
opened, nothing was trained, and no comparison result exists yet. "Not stated" means the system's own sources do not
say.

## 1. Summary

1. **CrossBeam is ready for a first comparison.** License Apache-2.0, trained models and test tasks in its repository,
   per-task published results for five runs. Its benchmark is **strings** (127 tasks) and **relational logic** (703
   generated tasks plus a hand-written set), not integer lists.
2. **REI can represent all 127 string tasks and none of the logic tasks.** Strings are a recent, lightly tested REI
   domain. Representable does not mean solvable.
3. **CrossBeam's published score counts programs that fit the visible examples.** For all 89 SyGuS tasks the file's
   "test" examples are the same as the visible ones. Only the 38 "new" tasks have unseen cases (each has at least one),
   so only they can show wrong fits.
4. **LambdaBeam is the better match for REI's strengths:** 200 integer and list tasks, all representable, three
   held-out cases per task, trained model in the repository. It should be the second comparison.
5. **DreamCoder has no trained recognition model that we found**, so it needs training. Its official settings imply
   large CPU machines for a long time; that needs a cost estimate and the owner's approval.

**Recommendation:** run REI on CrossBeam's 127 string tasks first, with CrossBeam's released model re-run beside it on
the same machine (section 6).

## 2. Systems, licenses and pinned commits

| system | repository, pinned commit | license | trained model |
|---|---|---|---|
| CrossBeam (ICLR 2022) | [google-research/crossbeam](https://github.com/google-research/crossbeam/tree/c43cb523fa9887513fb18bf088eb588f3fec5835) `c43cb52`, archived | Apache-2.0 | yes, 4 files |
| DreamCoder | [ellisk42/ec](https://github.com/ellisk42/ec/tree/cb0e63f5c33cd2de360b791038b0f5272750270e) `cb0e63f` | MIT | none found |
| PCCoder (2018) | [amitz25/PCCoder](https://github.com/amitz25/PCCoder/tree/82bfc5a2c58e4d2f276a3ce2be3718ec19083142) `82bfc5a` | MIT | none; must be trained |
| LambdaBeam (NeurIPS 2023) | [ellisk42/LambdaBeam](https://github.com/ellisk42/LambdaBeam/tree/61986dc1a6d8cc9521fb17e3152f7f085b5d7c95) `61986dc` | Apache-2.0 | yes |
| AbstractBeam (2024) | [jzenkner/AbstractBeam](https://github.com/jzenkner/AbstractBeam/tree/133a63b17abd677e21d8fad527594d6b371bf68c) `133a63b` | Apache-2.0 | yes, 6 files; which one the paper used is not stated |
| BUSTLE (ICLR 2021) | no official release found | n/a | n/a |
| BUSTLE, third-party re-creation | [zaxtax/bustle](https://github.com/zaxtax/bustle/tree/d591a72424b97fb7ef00f56c5ccfe18ee7116d61) `d591a72` | BSD-3-Clause | small, unvalidated |
| ExeDec (ICLR 2024) | [google-deepmind/exedec](https://github.com/google-deepmind/exedec/tree/ef046ce2cc3fcd024e32f5dfe00e69700dac82ed) `ef046ce` | Apache-2.0 | yes, in a Google Cloud bucket; size not stated |
| DeepSynth (maintained; includes EcoSearch, AAAI 2025) | [SynthesisLab/DeepSynth](https://github.com/SynthesisLab/DeepSynth/tree/ca8451e78255d09b74c549be3ea1df56bdad5da2) `ca8451e` | MIT | none found |
| Stitch (POPL 2023) | [mlb2251/stitch](https://github.com/mlb2251/stitch/tree/350804b7b35807c78bd21c313785ae5152ae2985) `350804b` | MIT | not applicable (library compression only) |
| Probe (OOPSLA 2020) | [shraddhabarke/Probe](https://github.com/shraddhabarke/Probe/tree/4d1d43d2c78046272bced6e3a254abae1c3b342f) `4d1d43d` | CRAPL, by its README; no license file | not applicable (learns during search) |
| HySynth (NeurIPS) | [shraddhabarke/hysynth](https://github.com/shraddhabarke/hysynth/tree/f839739d435880fcd4ee4bdf134cee3e7fd2bd9d) `f839739` | **none found** | needs LLM output |
| LILO | [gabegrand/lilo](https://github.com/gabegrand/lilo/tree/7812c49bc2ef660cab2c57631b816658011b60bb) `7812c49` | **none found** | needs an LLM |
| TIIPS (2025, [arXiv 2505.14744](https://arxiv.org/abs/2505.14744)) | [jzenkner/CooperativeReasoning](https://github.com/jzenkner/CooperativeReasoning/tree/cb9e7204ba54afe544cb80735986f3f531db1e6d) `cb9e720`, metadata only, not cloned | Apache-2.0 | no file over 3 MB in the repository |

- **Permitted use.** Apache-2.0, MIT and BSD-3-Clause allow running, modifying and publishing results, with notices kept.
- **HySynth and LILO:** with no license we do not modify or redistribute them. Neither is needed for the first
  comparisons. If one is wanted later, the owner should ask its authors.
- **Probe:** CRAPL is an academic license with its own conditions; read it in full before any use.
- Searches for a 2025 or 2026 system with released code, a checkpoint and these benchmarks found only TIIPS, whose
  contents have not been checked. The search was short and does not show that no others exist.

### Trained models: source and size

Sizes are from the GitHub API or git. All are PyTorch or pickle files, so they can execute code when loaded: load them
only on Verda, in an isolated environment.

| file | MB | needed for the first comparison |
|---|---|---|
| CrossBeam `trained_models/bustle/vw-bustle_sig-vsize/model-best-valid.ckpt` | 86.8 | **yes** |
| CrossBeam `trained_models/bustle/randbeam/model-best-valid.ckpt` (their ablation) | 86.8 | no |
| CrossBeam `trained_models/logic/sat-new-transformer/model-best-valid.ckpt` | 87.3 | no |
| CrossBeam `trained_models/logic/sat-new-mlp/model-best-valid.ckpt` | 32.2 | no |
| LambdaBeam `lambdabeam-model.ckpt` | 40.8 | second comparison |
| AbstractBeam, six checkpoints under `neurips/` | 37 to 40 each | no |

## 3. CrossBeam

Sources: the repository above and the [paper](https://arxiv.org/abs/2203.10452).

- **Installation.** The README's example is `torch==1.10.2+cu113` with `torch-scatter`, then `pip install -e .` (absl-py, matplotlib, numpy,
  pickle5, pytest, seaborn, tqdm). PyTorch still lists that Linux build for Python 3.6 to 3.9, and the matching
  `torch-scatter` 2.0.9 exists for the same versions. Python version: not stated. **Python 3.8** is our choice, as
  LambdaBeam, its fork, uses it. Whether `pickle5` installs cleanly is unverified.
- **Data.** Test tasks are in the repository. Training data is not; scripts generate it (90 processes in the string
  script).
- **Evaluation scripts.** `iclr2022/bustle_experiments.sh` and `iclr2022/logic_experiments.sh`: beam size 10, at most
  50,000 candidate programs, a 600 s limit, five seeds, one GPU. The code can also run on CPU.
- **Training.** 8 V100 GPUs for at most 500,000 steps or 5 days, by the paper (the released string script allows
  1,000,000 steps). We do not need to retrain.
- **Types.** Strings, integers and booleans inside programs; inputs and outputs in the test tasks are all strings.
- **String operations.** Concatenate, Left, Right, Mid, Replace, Substitute, Trim, Lower, Upper, Proper, Rept, To_Text,
  Find, Len, Add, Minus, If, Exact, Gt, Gte (positions count from 1, as in spreadsheets).
- **Constants.** A fixed list of common characters and digits, plus the longest common substrings (two characters or
  more) of the visible inputs and outputs.
- **Logic operations.** Four clause builders (recursive, transpose, disjunction, chain) over boolean matrices.
- **Success rule.** A task counts as solved when a program reproduces every visible example. Its task converter keeps
  only the visible examples.

### Published results on the 127 string tasks

| system and limit | new (38) | SyGuS (89) | total (127) |
|---|---|---|---|
| CrossBeam, 50,000 candidates (mean of 5) | 28.8 | 66.6 | 95.4 |
| BUSTLE, 50,000 candidates | 15 | 44 | 59 |
| CrossBeam, 1 million candidates (mean of 5) | 31.6 | 73.0 | 104.6 |
| BUSTLE, 1 million candidates | 24 | 70 | 94 |
| CrossBeam (Python), 30 s | 26.6 | 65.2 | 91.8 |
| plain enumeration (Python), 30 s | 20 | 54 | 74 |
| BUSTLE (Java), 30 s | 32 | 80 | 112 |

The first row can be recomputed from the result files in the repository, and I did so. The others are from the paper.
Two readings matter for us:

- **CrossBeam wins per candidate, not per second.** On the clock, the authors' own table has BUSTLE ahead.
- **The 600 s limit is never reached.** The longest task in the five published runs took 57 s; the 50,000-candidate cap
  ends the search first. Solved tasks by time in those files (mean of 5): 48.2 at 1 s, 69.8 at 3 s, 82.8 at 10 s,
  93.4 at 30 s, 95.4 at 60 s. (The paper's 30 s figure is 91.8; the reason for the difference is not stated.)

## 4. The other systems

### DreamCoder ([paper](https://arxiv.org/abs/2006.08381))
- **Installation.** Python 3.7, PyTorch 1.2 (CPU) in its container recipe, OCaml 4.06.1, and PyPy 3.6. The recipe
  installs old packages from the network, and three submodules are separate repositories. Expect effort to build it.
- **List domain.** 217 tasks in `data/list_tasks.json`, 15 examples each; the script adds sorting and filter tasks and
  removes identity tasks. The paper reports 218 tasks, split evenly into training and test.
- **Text domain.** Trains on generated tasks; tests on 108 SyGuS text tasks. The paper reports 3.7 % solved before
  learning within 10 minutes, and 84.3 % under competition conditions (1 hour and 8 CPUs per problem).
- **Operations.** By default: map, unfold, range, index, fold, length, if, +, -, *, mod, comparisons, cons, car, cdr,
  empty, is-prime, is-square, and small integers. It learns new ones.
- **Training.** Official list command: 20 iterations, 720 s search per task, up to 3600 s of recognition training per
  iteration, on a 64-CPU machine, five seeds. The paper says 20 to 100 CPUs in general.

### PCCoder ([paper](https://arxiv.org/abs/1809.04682))
- Python 3.6, PyTorch 0.4 or later, pathos, tqdm. Solving runs on CPU.
- **No model and no test set are released:** generate a dataset (the README's example has 100,000 training and 500 test
  programs), train, then solve with a 60 s limit. Training time: not stated in the README.
- DeepCoder operations on integers from -256 to 255 and lists up to 20 items, up to 3 inputs, 5 examples.

### LambdaBeam ([paper](https://arxiv.org/abs/2306.02049))
- Python 3.8, `torch==1.10.2+cu113`, `torch-scatter`: **the same environment as CrossBeam**, plus a few packages.
- 100 hand-written and 100 generated tasks; up to 3 inputs, 2 to 5 visible examples.
- Integer arithmetic, comparisons, head, last, take, drop, access, min, max, reverse, sort, sum, map, filter, count,
  zip-with and scan, with learned lambda functions; constants -1 to 4.
- 600 s per task on one V100, restarting every 6 s (hand-written) or 30 s (generated).
- **Published, visible examples only (mean of 5):** 67.2 of 100 hand-written, 88.6 of 100 generated. By time on the
  hand-written set: 34.2 at 10 s, 42.4 at 30 s, 54 at 100 s. The repository also has a checker for the held-out cases.
- Training took about a week on 8 V100 GPUs. We do not need to retrain.

### BUSTLE ([paper](https://arxiv.org/abs/2007.14381))
- The authors' system is in Java. I found no official release under Google's GitHub organizations or by search.
- Its two test sets are the ones CrossBeam ships, so its published numbers above can be quoted.
- The zaxtax re-creation lists unfinished items, including model validation. **It should not stand in for BUSTLE.**

### AbstractBeam ([paper](https://arxiv.org/abs/2405.17514))
- LambdaBeam plus library learning. Python 3.8.19, `torch==2.2.1`, `torch-scatter==2.1.2`.
- Same 200 tasks as LambdaBeam, with half of the hand-written tasks used to learn the library. 100 s per task, restarts
  every 10 s, four RTX 2080 Ti GPUs; total training time not stated.
- Reported gain over LambdaBeam on hand-written tasks: 53.6 % against 50.2 %, and 39.6 % against 36.0 % (two folds). No
  significant difference on generated tasks.

### Newer or related systems, briefly
- **ExeDec:** 12,000 released test problems (6 splits of 1,000 each in DeepCoder lists and RobustFill strings), JAX
  0.3.25. Useful later as a large generalization benchmark.
- **DeepSynth:** Python 3.8 or later, maintained, with DeepCoder, DreamCoder and string domains. A model must be trained;
  its search algorithms can be compared without one.
- **Stitch:** a library-compression tool, not a solver; relevant to REI's library learning, not to a solve-rate contest.
- **Probe:** a solver that needs no training, on SyGuS string tasks. A candidate baseline if its license is acceptable.
- **LILO and HySynth:** depend on large language models; out of scope here.

## 5. What REI can represent today

Measured by script from the task files, printing counts, types and sizes only. "Representable" means the types and sizes
fit REI's bounds: up to 8,192 items or characters, integers up to 10^12, string support on, several inputs packed into one.
It does **not** mean that REI's operators can express a solution, or that she would find it.

| benchmark | tasks | representable | notes |
|---|---|---|---|
| CrossBeam SyGuS strings | 89 | **89 (100 %)** | 66 with one input, 18 with two, 5 with three; longest string 79 |
| CrossBeam new strings | 38 | **38 (100 %)** | 22, 15 and 1; longest string 55 |
| CrossBeam logic, generated | 703 | **0 (0 %)** | boolean matrices are not a developed REI domain |
| CrossBeam logic, hand-written | not counted | **0** | stored as a pickle, which was not opened |
| LambdaBeam hand-written | 100 | **100 (100 %)** | same files in AbstractBeam |
| LambdaBeam generated | 100 | **100 (100 %)** | same files in AbstractBeam |
| DreamCoder lists (`list_tasks.json`) | 217 | **199 (91.7 %)** | the other 18 return lists of booleans |
| DreamCoder larger list file | 174,258 | **174,232 (99.99 %)** | 26 exceed 10^12 |
| DreamCoder text | 108 (paper) | not measured | SyGuS strings; needs a small parser |
| PCCoder | none released | expected 100 % | from its stated limits; no test set to measure |
| ExeDec | 12,000 | not measured | same two families; needs a small parser |

Unrepresentable tasks count as unsolved in every headline number and are also reported apart.

**REI's string state.** String support exists (`rei/seqtypes.py`, `rei/seqops.py`, `rei/lang_str.py`). It is on in the
single-shot profile and off in the lifelong default, runs only on the Python reference path (not the native core), and its only evidence is a development screen: 24 of 30
development tasks, and 8 of 52 on the EXT-3 subset (`experiments/LANG-STR/RESULT.md`). A low score on CrossBeam's
benchmark is a real possibility and would be reported as such.

## 6. Recommended first comparison: REI on CrossBeam's string benchmark

**Question.** On the 127 string tasks, how many does REI solve, against CrossBeam's released model, under the same time
limit on the same machine?

### Scores
1. **Headline, comparable with the paper:** tasks of 127 whose returned program fits all visible examples, reported
   also as 38 and 89.
2. **Generalization, 38 new tasks only:** tasks whose program also passes every held-out case, and wrong fits (fits the
   visible, fails a held-out case). The 89 SyGuS tasks have no unseen cases, so no generalization claim is made there.
3. **Abstentions, time, CPU, GPU and peak memory** for both systems.
4. The 703 generated logic tasks and the hand-written ones are stated as **not attempted, 0 solved**, so that "CrossBeam's
   benchmark" is never quoted as if strings were all of it.

### Time limits
- **Primary: 30 s of wall time per task**, one task at a time. It is a limit the authors report, and it is where their
  own runs have solved nearly all they will.
- **Curves** at 1, 3, 10, 30 and 60 s for both systems. Each stops at 60 s; no further run is needed.
- **CrossBeam also runs once under its published settings** (50,000 candidates, 600 s cap, five seeds). This checks our
  installation: its total should be near 95.4. If it is not, the comparison stops until we know why.
- **Candidate counts are not compared.** REI's work units and CrossBeam's candidates measure different things. REI's
  internal work budget must be set high enough that the clock is what stops her.
- Three wall-clock runs per system at the primary limit, judged on the median, as the owner has ruled.
- **Hardware differs by design:** CrossBeam uses a GPU and REI does not. Same machine, both disclosed, plus a CrossBeam
  run on CPU so that there is one comparison with equal hardware. REI gets one process, as CrossBeam does.

### Different vocabularies
- **Each system keeps its own operations.** Giving REI CrossBeam's operations would tune her to this benchmark; forcing
  CrossBeam onto REI's would invalidate its trained model.
- CrossBeam's operations were chosen for spreadsheet-style string tasks. REI works on strings as lists of character
  codes with general list operations plus a few string ones (split, join, words, case of one character, number to text).
  By reading, REI has **no single operation** for Find, Proper, or Substitute at the nth occurrence; some of these can be
  composed. This favors CrossBeam and will be stated next to the result.
- **Constants:** CrossBeam extracts its own from the visible examples, and REI derives string literals from them too.
  Neither sees held-out cases. Both methods are disclosed; neither is changed.
- So the result compares **whole systems, vocabulary included**. It cannot say whose search is better. A shared
  vocabulary would be a separate experiment.

### Honesty limits
- **The tasks are public** and may be in the training data of the language models that helped write REI's code. The
  result is labeled *development* evidence, not independent.
- **REI is not changed for it.** Her version is frozen before any test task is run. The adapter is built on made-up string
  tasks of our own, because CrossBeam ships no training tasks.
- CrossBeam's model was trained for this domain on generated data. REI had no comparable training. Both are stated.

### What a Verda smoke run needs
| item | need |
|---|---|
| machine | one GPU; RTX 6000 Ada (used in the EXT-3 pilot) is the first choice, at the current on-demand price |
| main risk | that GPU is newer than PyTorch 1.10.2. If it fails, use a V100 or A100, or a newer PyTorch, disclosed |
| environments | two, separate: Python 3.8 with CrossBeam's pinned packages; REI's own Python 3.12 |
| download | **one file, 86.8 MB** (the first row of the model table), from Google's repository at the pinned commit, with its hash recorded |
| isolation | CrossBeam in its own container or user, no credentials, **no network after installation** |
| tasks | 5 made-up string tasks through both systems; no benchmark tasks |
| checks | model loads; GPU is used; 30 s limit holds in both; output reaches the shared checker; memory and time are logged |
| stop rule | stop if it does not work within one hour of machine time |

**Size of the later full run.** The five published CrossBeam runs took about 0.55 hours each. Five seeds is therefore
about 2.7 GPU hours, and three runs at 60 s are at most 6.4 hours per system if every task used its full time, before the
CPU run. The machine price must be confirmed at launch, so no dollar figure is given here.

### Afterward
1. **LambdaBeam's 200 tasks**, reusing the environment. This is the fairer test of REI's strongest domain, and each task
   has three held-out cases. The published setup is slow: about 6.8 GPU hours per run on hand-written tasks and 2.8 on
   generated ones.
2. **DreamCoder's list domain**, for continual learning, only after a cost estimate the owner approves.

## 7. Needed before step 2

1. Approval to download the 86.8 MB CrossBeam checkpoint on Verda.
2. Agreement on the 30 s primary limit, and on the generalization score covering the 38 new tasks only.
3. A decision on REI's configuration: the integrated single-shot profile, which includes string support, is what I
   propose.

**Corrected later on 2026-12-22**, while building the adapter: the first version said string support was off in every
default (it is on in the single-shot profile) and used REI's former 256-item limit (it is now 8,192). Only the last
DreamCoder row of section 5 changed.

## 8. Record of access and one mistake

**Checkpoints were downloaded to the laptop by mistake.** The instruction was to announce source and size first. The
clones were made without file contents, but two of my listing commands made git fetch the missing files to report their
sizes. All trained models in the CrossBeam, LambdaBeam, AbstractBeam and zaxtax/bustle repositories came down this way,
along with several pickled data files there and in DreamCoder and HySynth. The affected git stores totaled about 580 MB,
other files included. They sat compressed inside git's storage; none was written out as a file, opened or run. I
replaced those six git stores with fresh ones and confirmed they hold no file contents. For future listings: get sizes
from the GitHub API, not from `git ls-tree -l` or `git cat-file -s` in such a clone.

**Test material seen.** Anyone building the adapter should know that these were displayed to this session:
- the names (not the content) of 11 LambdaBeam hand-written tasks, all in its "filter" group;
- one task description and one solution line from the appendix of the BUSTLE paper, which lists the 38 new tasks;
- DreamCoder's filter tasks, defined in the source file that loads the list domain, and the example tasks in its README.

Scripts also read the CrossBeam string tasks, the LambdaBeam tasks and the DreamCoder list files, and printed only
counts, types and sizes. Published result files, which contain solutions, were read by script for solve counts and times
only. REI was not run on any of these tasks, and nothing in REI was changed.

The clones are in `D:/Repos/arena/<system>/` and the counting script is `D:/Repos/arena/_survey/shapes.py`; neither is
part of this repository.
