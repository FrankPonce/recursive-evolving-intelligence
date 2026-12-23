# ARENA-1, first comparison: REI and CrossBeam on CrossBeam's string benchmark

**Status: FROZEN, 2026-12-22,** by the commit that adds `FREEZE.sha256`. That file lists the SHA-256 of every tracked file in
`rei/`, `engine/` and `native/` and of the code and smoke tasks in this folder; the full run stops if one differs. No
system has been run on a benchmark task by us before this commit. Survey and sources: `docs/research/arena-1-survey.md`.

## 1. Question and expectation

On CrossBeam's 127 published string tasks, does REI solve more, fewer, or about as many as CrossBeam's released model in
30 seconds per task on the same machine?

**We expect REI to lose, probably clearly.** CrossBeam was trained for this domain and its operations were chosen for
it. REI's string support is recent, has little development evidence, and lacks single operations for finding a position,
title case, and replacing the nth occurrence. The value is in learning **where** she loses.

## 2. Material

- **127 tasks** from CrossBeam's repository at `c43cb52`: 89 from SyGuS, 38 written by the BUSTLE authors ("new"). All
  inputs and outputs are strings; one to three inputs. REI can represent all of them.
- **Unseen cases exist only for the 38 new tasks.** The SyGuS file repeats its visible examples as test examples, so the
  runner finds no new case there and makes no generalization statement about them.
- `prepare_tasks.py` drops names, descriptions and reference programs before any system sees a task.
- **Not included:** CrossBeam's relational-logic tasks (703 generated and a hand-written set). REI cannot represent them.
  Any summary of "CrossBeam's benchmark" must say so: she would score 0 there.
- **Smoke tasks:** five made-up string tasks and five made-up list tasks (`make_smoke.py`), from no benchmark.

## 3. Systems

| | REI | CrossBeam |
|---|---|---|
| version | main at `ee8d0e9` (`rei/`, `engine/`, `native/` unchanged since) | `c43cb52`, source unmodified |
| configuration | single-shot profile, all defaults, string support included | settings of its published string script |
| hardware | one CPU core, no GPU | one CPU core and one GPU; also once on one CPU core only |
| processes | 1 (`REI_PORTFOLIO=0`) | 1 |
| trained for these tasks | no | yes, on generated tasks of this domain |
| randomness | none intended; clock-dependent | sampled; seeds 1, 2, 3 |
| between tasks | new REI, nothing carried over | nothing carried over except the random stream |

- **Checkpoint:** only `vw-bustle_sig-vsize/model-best-valid.ckpt` (86.8 MB). Download on Verda was approved by the main
  session and by the owner on 2026-12-22.
- **Outside the clock for both:** starting the process, loading the model or memory, and one unscored warm-up.
- **One process is a restriction on REI.** Her default would spread one solve over every free core. It is set so that
  both systems have one search process and one core. Confirmed from the smoke run's record: portfolio `0`, process pinned to one
  core, CPU time equal to wall time.
- **Baseline of REI as she is.** Nothing in REI was changed because of the smoke run, whose speed gap was known before this
  freeze. The owner wants ideas from CrossBeam's text operations adopted later, as separate work. At this freeze that
  work had not started, and no such change is in REI. Any later run on these 127 tasks must be labeled "after adopting CrossBeam's
  operations" and is not this comparison.
- **Vocabularies differ and stay different.** Each system uses its own operations and its own way of taking constants
  from the visible examples. So this compares whole systems, not search methods.
- **PyTorch:** the published version (1.10.2) if it runs on the machine's GPU, otherwise 2.1.2. The smoke run used the
  published version on the A100. The result states which one the full run used.

## 4. Runs

The script runs these in order, and a failed stage ends the job.

0. **Checks:** the files match `FREEZE.sha256`; the native build matches its sources; the made-up tasks pass again. This is
   the first run of the merged REI on the target machine, because the smoke run came before the audit fixes.
1. **Reproduction.** CrossBeam with its published settings (50,000 candidates, 600 s cap), seeds 1 to 5. The mean must
   be within 3 of the published 95.4, that is **92.4 to 98.4**. Otherwise the job stops before REI runs
   on any benchmark task. It also stops if a reproduction run takes more than 2 hours for the SyGuS tasks or 1 hour for the new ones.
   The five runs share the GPU, because candidates, not time, end them. Our seeds do not replay the published random
   stream, so single totals may differ.
2. **Three timed rounds.** In each, REI at 30 s and CrossBeam on the GPU run side by side, each on its own physical core. Each
   round starts new processes and begins a third of the way further into the task list.
3. **Curves at 1, 3, 10, 30 and 60 s.**
   - CrossBeam's search does not depend on its limit, so its 60 s runs are read at every limit, including 30 s.
   - REI plans her time from the limit, so she gets a separate run for 1, 3, 10 and 60 s.
4. **CrossBeam on one CPU core,** one run at 60 s, read the same way: the equal-hardware comparison, descriptive.

**Counted as solved at limit L:** a program came back within L plus 5 % of L (at most 1 s), measured by the runner for both
systems, and running that program reproduces every visible output exactly. Later answers do not count. The number
without the tolerance is reported too.

**Machine:** the smoke run's type: one NVIDIA A100-SXM4 40 GB, AMD EPYC 7642, 22 logical CPUs (11 physical cores), 117 GB RAM.

**Cost at $1.73 per hour (estimate):**

| stage | expected | at most |
|---|---|---|
| setup, checks, made-up tasks | 0.1 to 0.2 h | 0.3 h |
| reproduction | 0.6 to 1.0 h | 3.0 h |
| three timed rounds | 3 to 4 h | 6.6 h |
| other limits and CPU run | 2 to 3 h | 3.2 h |
| **total** | **6 to 8 h, $10 to $14** | **13.1 h, $23** |
| **stopped by the reproduction gate** | **about 1 h, $2** | **3.3 h, $6** |

## 5. Verdict rule

One primary test: **127 tasks, 30 s, visible examples, REI against CrossBeam on the GPU.**

- Per system and task, the task is solved if at least 2 of the 3 runs solved it (the median of the three).
- Exact two-sided McNemar test on the tasks only one system solved, at 0.05.

| verdict | condition |
|---|---|
| **REI ahead** | p < 0.05, more tasks solved only by REI, and a higher median total |
| **REI behind** | p < 0.05, more tasks solved only by CrossBeam, and a higher median total for CrossBeam |
| **No clear difference** | anything else; this does not mean the systems are equal |
| **Withheld** | reproduction failed, or more than 3 tasks were lost to adapter failures in any primary run |

The smallest result that can reach a verdict is 6 tasks to 0. Everything else is descriptive and cannot change the verdict:
the 38 new tasks with unseen cases, wrong fits, the curves, the CPU run, memory and GPU use.

A run is not repeated to get a different answer. If the machine fails, the whole round is repeated and both records stay.

## 6. What will be reported

- The verdict first, then totals of 127, 89 and 38 for every run.
- **New set:** tasks whose program also passes every unseen case, and **wrong fits** (fits the visible examples, fails an
  unseen one).
- No answer, late answers, lost tasks, solve time, CPU time, peak memory, peak GPU memory.
- **Where REI loses, in categories set now:** solved by neither; only by CrossBeam; only by REI; by number of inputs; by
  set; REI gave no program or a late one. Task content is not read to write the result. Any later reading of
  individual tasks is logged, and those tasks then count as seen.
- Verdicts of REI's own kernel and her compiled program on the same cases; they must agree.

## 7. Integrity and disclosures

- **REI is not changed for this.** No test task is used to develop or tune her. The adapter was built on made-up tasks only.
- **Development evidence, not independent.** The tasks are public, and the language models that helped write REI may
  have seen them. REI's profile also contains a component inspired by CrossBeam (`rei/neuro_c2.py`), trained on REI's
  own material.
- **Seen before the freeze:** one task description and one solution line from the BUSTLE paper's appendix (survey, section 8).
- **Hidden cases** stay in the runner. An adapter gets hidden inputs only after its solve has returned.
- **Outside code** runs as its own user, without network, credentials or access to REI's files. The checkpoint is checked
  against its git hash and scanned for unexpected imports before it is loaded.

## 8. Smoke run: passed

Commit `c925ed2`, 2026-12-22, 4 minutes, made-up tasks only. Aggregates: `results/smoke-2026-12-22/`. Isolation held, the checkpoint
matched its git hash (SHA-256 `e3be9653...`), and the published PyTorch ran on the GPU. No task was lost and no program
failed its examples.

| run | solved | median time of solved tasks |
|---|---|---|
| REI, strings, 30 s | 4 of 5 | 13.3 s |
| CrossBeam, strings, GPU | 4 of 5 | 0.16 s |
| CrossBeam, strings, one CPU core | 4 of 5 | 0.30 s |
| REI, lists, 10 s | 3 of 5 | 1.2 s |

One string task and one list task have no rule to find. Five tasks say nothing about the benchmark; the speed gap supports
the expectation in section 1.

**Changed after the smoke run:** the audit fixes on main were merged into REI (exam tasks no longer influence each other, native
source check, worker pool start-up). The script gained the freeze check, the build record, the repeated made-up tasks and
the time caps. The adapters, runner, task converter and verdict code are the ones that passed.

## 9. Afterward: LambdaBeam

The runner, `prepare_tasks.py lambdabeam` and `adapter_beam.py --system lambdabeam` already cover its 200 list tasks. The task
conversion is tested. The LambdaBeam part of the adapter is written but untested. It needs its own plan, its own rule
and approval for its 40.8 MB checkpoint.
