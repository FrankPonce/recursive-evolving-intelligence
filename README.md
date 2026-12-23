<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <img src="assets/banner-light.svg" width="100%" alt="REI, Recursive Evolving Intelligence: a program-synthesis learner that keeps what it learns, measured with pre-registered experiments and published negatives. On the right, a real program REI found, filter(x greater than 6) over d_l9238e22e of the input, where d_l9238e22e is a library entry it had learned earlier: map(x times 3) over the input.">
</picture>

# REI: Recursive Evolving Intelligence

**A research system that learns small programs from examples and keeps what it learns.**

[What it is](#what-rei-is) · [How it works](#how-it-works) · [What works, what does not](#what-works-and-what-does-not) ·
[Results](#results) · [Quickstart](#quickstart) · [Method](#how-the-research-is-done) · [Goals](#where-it-is-going) ·
[For researchers and agents](#for-researchers-and-agents)

</div>

---

## What REI is

Give REI a few input-output examples, such as `[1, 2, 3, 4] -> [6, 12]` and `[8] -> [24]`, and it searches for a small
program that produces every output from its input. It runs on one CPU core, uses no language model, and checks every
answer exactly against the examples before returning it.

What makes it a learner rather than only a solver: the programs it finds can become **named pieces** in a library, and
later searches can call those pieces as if they were built in. The research question is when that kind of
accumulated knowledge **compounds**, making later problems cheaper or solvable at all, and when it gets in the way.

The long-term aim is a system that gets better at learning itself. **That has not been demonstrated.** What exists is a
fast, carefully measured synthesizer, a library that grows from its own solutions, and a pre-registered record of what
its learning does and does not do.

| | |
|---|---|
| **Scoreboard** <!-- the one place to update; see assets/SOURCES.md --> | **300 right, 10 wrong** of 724 development tasks at a work budget of 10 reference seconds (2026-12-23, accounting `v8+graph0`). The 41 more than on 2026-12-22 came mainly from a textbook of ready-made functions, not from learning. On 275 general coding problems (115 public, 160 written blind) it has 44 right and 63 wrong ([`docs/build-log.md`](docs/build-log.md)). Development tasks the system was tuned on, written by language models of the implementer's vendor |
| **Strongest learning result** | On four sealed task families written blind, a library grown level by level solved 31 more of 160 harder tasks than a library learned once (31 wins, 0 losses). One run of an older configuration; one family gives 17 of the 31; not yet repeated |
| **Biggest limit** | Most solves come from search stages a developer wrote, not from knowledge REI acquired. On a public benchmark of string tasks an earlier version of REI was clearly behind CrossBeam, an outside system (61 against 93 of 127) |
| **Evidence** | Development evidence unless stated. No independent replication and no material written by anyone other than same-vendor models |

## How it works

"Brain" is the owner's word for this picture; it is an analogy. Every node and connection exists in the code and is
listed with its file in [`assets/SOURCES.md`](assets/SOURCES.md). Follow the two routes: **solving** (orange) from the
examples through the search to the check, and **learning** (teal) from a checked program into the library and back
into every search stage.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/brain-dark.svg">
  <img src="assets/brain-light.svg" width="100%" alt="How REI thinks: a network of REI's components, drawn from the code. Perception: examples come in and are typed and routed. Search: six stages run in plan order (composition, deduction including relative comparisons, bidirectional search with acquired witnesses, recall, concept graph, decomposition), and routed tasks go to a state-machine specialist. If nothing fits, a textbook of ready-made functions is tried last. Learned helpers (operand scorer, scheduling policy, verifier) only propose or rerank. Every candidate passes the check, which runs it on every example, before it becomes the answer. The solving route runs from the examples through the six stages and the check to the program. The learning route runs from the checked program to consolidation, the library of named entries and back into the search; solved programs are also remembered for recall. Context memory and the lineage, which saves the library and memories, are opt-in. A work meter, a Rust core and the kernel underlie everything.">
</picture>

<details>
<summary>The same components as a detailed block diagram</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/components-dark.svg">
  <img src="assets/components-light.svg" width="100%" alt="Detailed block diagram of REI's components: examples, types and routing, the search plan with its stages, the learned helpers, the check and the program, the learning band (consolidation, library, solution memory, context memory, taught store, lineage) and the base layer (work meter, Rust core, kernel). Boxes that are not always on carry a mark.">
</picture>

</details>

The same as a short flow, for one task:

```mermaid
flowchart LR
    E["Examples<br/>inputs and outputs"] --> T{"Which types?"}
    T -->|"state machine"| SM["State-machine<br/>specialist"]
    T --> S["Six search stages<br/>composition, deduction,<br/>bidirectional, recall,<br/>concept graph, decomposition"]
    S -->|"a program fits"| C{"Exact check<br/>on every example"}
    SM --> C
    S -->|"nothing fits"| B["Textbook<br/>at most 8 ready-made<br/>functions, tried last"]
    B --> C
    C -->|"passes"| P(["Program"])
    C -->|"no fit in the budget"| N(["No answer"])
    H["Three small learned models<br/>propose, rank, schedule"] -.-> S
    classDef search fill:#f59e0b22,stroke:#d97706
    classDef check fill:#22c55e22,stroke:#16a34a
    classDef helper fill:#8b5cf622,stroke:#7c3aed
    class S,SM,B search
    class C,P check
    class H helper
```

In words:
1. **Examples in.** A task is only its examples; there is no description.
2. **A search plan.** Stages run in a fixed order, each with a share of the budget: deduction works backward from the
   outputs; composition and decomposition build from parts; bidirectional search meets forward enumeration with
   witness functions that work backward; recall and a concept graph reuse past solutions. The first program that fits
   every example wins, and unused budget passes on. In single-shot mode, if nothing fits, a textbook of ready-made
   functions, written for REI and not learned by it, is tried last.
3. **Learned helpers that only propose.** Three small models, trained offline on generated tasks, rank operands, rerank
   candidates and decide when extra hypotheses are worth their cost. None of them can accept an answer; the kernel's
   exact check does that.
4. **Learning.** In lifelong mode, solved programs are remembered for recall, and recurring parts of them become named
   library entries that later searches can call.
5. **Measurement underneath.** A work meter charges every stage in calibrated reference seconds, identically in Python
   and in the Rust core, so results do not depend on machine speed.

### One task, start to finish

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/worked-example-dark.svg">
  <img src="assets/worked-example-light.svg" width="100%" alt="Worked example, run for real: a made-up task, keep the even numbers and triple them, given as four input-output pairs. In the single-shot profile, deduction, the first stage, found map(x times 3) over filter(even); the other stages were not needed. The kernel checked it on all four examples and on an unseen input, 10, 3, 12, giving 30, 36.">
</picture>

### The learning loop

In lifelong mode, a solved task can change how the next one is searched:

```mermaid
flowchart LR
    A["Solve a task"] --> K{"Exact check"}
    K -->|"passes"| M["Remember the<br/>whole solution"]
    K -->|"passes"| R["Consolidate<br/>recurring parts"]
    R --> L["Library<br/>named pieces that can<br/>call earlier pieces"]
    M -->|"recall"| X["Next task"]
    L -->|"offered to the search"| X
    X --> A
    classDef learn fill:#14b8a622,stroke:#0d9488
    class M,R,L learn
```

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/learning-loop-dark.svg">
  <img src="assets/learning-loop-light.svg" width="100%" alt="Learning loop, run for real in the lifelong profile without taught knowledge: REI solved triple each, and triple each after the first. Consolidation stored them as named entries, one of them d_l9238e22e, triple each. A later task, keep the tripled values above 6, was solved by decomposition as filter(x greater than 6) over d_l9238e22e of the input. A fresh REI without the library found no answer within the same work budget.">
</picture>

Both examples are made-up tasks run for real by the scripts in [`assets/scripts/`](assets/scripts/). They illustrate
the mechanism; they are not evidence.

## What works and what does not

**What works**
- **Fast, exact search on one core.** REI solves over a third of its development tasks within a few seconds each, on
  one CPU core, and the kernel checks every answer exactly.
- **Learning that compounds, once.** On sealed families, a recursively grown library opened harder tasks that neither
  plain search nor a library learned once could solve (34 against 3 of 160). It has not been repeated.
- **Measurement that holds up.** Work budgets are deterministic: rows are identical across runs, worker counts and the
  Python and Rust backends, which let the project catch and correct several of its own measurement faults.

**What does not, so far**
- **Most of the score is developer-written search.** Of 183 development solves examined by a full audit, 164 came from
  three hand-written stages and 11 from memory and recall.
- **Knowledge accumulated across curricula made later curricula worse**, and three remedies failed.
- **REI's own learning loop on today's search** added 7 solves on harder tasks where 20 were required, and lessons with
  worked steps fell short of their bar.
- **Teaching hard concepts through small steps opened 1 of 23 that REI could not already solve**; the test needed 5, so
  the approach was stopped ([record](experiments/SMALLER-LESSONS/RESULT.md)).
- **On an outside benchmark REI is behind.** An earlier version of REI (before the last two scoreboard gains) solved 61
  of CrossBeam's 127 published string tasks against CrossBeam's 93, and more time did not help after 10 seconds.
- **The missing piece is usually a concept.** Given a failed task's own concepts, REI would solve most of its
  development failures; more search, examples alone and its own failure signals supplied few of them.

## Results

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/results-dark.svg">
  <img src="assets/results-light.svg" width="100%" alt="Results. Left: right and wrong answers on 724 development tasks at a work budget of 10 reference seconds, from 190 right and 11 wrong for an earlier default to 300 right and 10 wrong today. Middle: on sealed task families, a library grown recursively solved 34 of 160 harder tasks, against 3 for a library learned once and 3 with no library, in one run. Right: on 127 published string tasks, REI solved 61 and CrossBeam 93. Below: what did not work, including smaller lessons, which opened 1 of 23 hard concepts where 5 were required.">
</picture>

Every number in the chart is checked against its committed record when the chart is built
([`assets/make_graphics.py`](assets/make_graphics.py)). The authoritative list of results, negative ones included, is
[`docs/results-ledger.md`](docs/results-ledger.md); the full audit of 2026-12-22 is
[`docs/audit/2026-12-22-full-audit.md`](docs/audit/2026-12-22-full-audit.md).

### What is distinctive

These are properties of this system, stated without a claim of priority over related work.
- **Exact work accounting, identical in Python and Rust.** Budgets are counted in calibrated units, and the native core
  charges exactly what the Python reference charges (zero mismatches in differential tests).
- **Learned parts that only propose.** The three trained models rank, rerank or schedule; acceptance is always the
  kernel's exact check against the examples.
- **A library that calls itself.** Entries are content-addressed names, and later entries call earlier ones.
- **Dependency-complete memories (opt-in).** A stored program carries everything it needs to run.
- **A write-once, hash-verified lineage (opt-in)** for REI's persistent state.
- **Pre-registered experiments with published negatives.** Plans and runners are committed before the run, each is run
  once, and every verdict is recorded, including the ones above.

## Quickstart

Python 3.10 or later (developed on 3.12). The core has no dependencies; the Rust core is optional and much faster
([`native/README.md`](native/README.md)).

Windows (PowerShell):

```powershell
py -3.12 assets/scripts/worked_example.py
```

```powershell
py -3.12 assets/scripts/learning_loop.py
```

macOS or Linux:

```bash
python3 assets/scripts/worked_example.py
python3 assets/scripts/learning_loop.py
```

Solving your own task (save the script in the repository root; scripts that use REI need a `__main__` guard on Windows):

```python
from rei import solver
from rei.solver import Rei

if __name__ == '__main__':
    rei = Rei(mode='single-shot')             # construct before entering solver.language()
    task = {'cases': [{'input': [1, 2, 3], 'output': 6}, {'input': [4, 5], 'output': 9}]}
    with solver.language():
        r = rei.solve(task, 3.0)              # {'program', 'via', 'ok'}; seconds of wall time
        print(r['program'], r['via'])
```

Tests (Windows, then macOS or Linux). The core needs nothing beyond Python, but the tests for the EDEN world and the
learned guides need numpy (`pip install numpy`); without it those test files fail.

```powershell
py -3.12 -m unittest discover -s tests
```

```bash
python3 -m unittest discover -s tests
```

## How the research is done

- **Pre-register, freeze, run once.** Each experiment commits its plan, decision rule and runner before the reporting
  run, which is run once. Corrections go in a new file next to the original.
- **Keep negatives.** Every verdict goes into [`docs/results-ledger.md`](docs/results-ledger.md), whatever it says.
- **Sealed material.** Confirmatory task sets are written blind by separate authors and kept outside the repository,
  referenced only by hash. So far those authors were language models of the implementer's vendor.
- **Compute honesty.** Comparisons use deterministic work budgets; anything timed follows a fixed benchmarking standard.
- **One adoption score.** A change to REI is judged by extra right answers minus twice the extra wrong ones, with the
  bar fixed in advance ([`docs/methodology.md`](docs/methodology.md)).

## Where it is going

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/roadmap-dark.svg">
  <img src="assets/roadmap-light.svg" width="100%" alt="Roadmap in three columns. Built and measured: example-driven synthesis on one core, exact work accounting, a recursive named library, memory of solved programs, pre-registered experiments. In progress: procedural memory inside the learning loop, choosing which learned pieces to offer, text tasks. Planned: repeating the compounding result on fresh sealed tasks with today's system. Goals, not built: a generalist learner, learning that makes later learning cheaper, and a body in the EDEN world.">
</picture>

The right-hand column is a set of goals. REI is not a general intelligence, has not been shown to improve its own
learning machinery, and nothing here concerns consciousness. The long-term vision is in
[`docs/VISION.md`](docs/VISION.md) and [`docs/research-questions.md`](docs/research-questions.md).

## For researchers and agents

| if you want | read |
|---|---|
| the research summary | [`docs/OVERVIEW.md`](docs/OVERVIEW.md) |
| every experiment with its verdict | [`docs/experiments-index.md`](docs/experiments-index.md) |
| every result (authoritative) | [`docs/results-ledger.md`](docs/results-ledger.md) |
| the rules for experiments | [`docs/methodology.md`](docs/methodology.md) |
| design proposals and research notes | [`docs/research/`](docs/research/) |
| what exists, with provenance | [`docs/STATE-OF-REI.md`](docs/STATE-OF-REI.md), [`PROVENANCE.md`](PROVENANCE.md) |

### Repository layout

```
rei/            REI's code: solver.py (start here), defaults.py (what each profile turns on), work.py, context.py,
                the search stages, the learned helpers and their models, the adapters to the Rust core
engine/         the imported EX NIHILO engine: kernel, search, Genesis, lineage (changes recorded in docs/engine-changes.md)
native/         Rust (PyO3) kernel and enumerators with differential-test harnesses
experiments/    one folder per experiment: plan, frozen runner, results, RESULT.md
eden/           EDEN, a separate world for experiments with world models (nothing learned there reaches the solver)
assets/         README graphics, their generator and sources, the example scripts
docs/           overview, methodology, results ledger, experiments index, audits, research proposals
lineage/rei/    REI's living lineage (opt-in persistence)
imported/, docs/imported/   verbatim imports from earlier projects, checked by SHA-256
tests/, tools/  tests, provenance and data-manifest tools
```

### Where REI comes from

REI grew out of EX NIHILO's research engine (`engine/`) and continues REI II
([github.com/FrankPonce/rei-ii](https://github.com/FrankPonce/rei-ii), a frozen public snapshot). Imported files are
recorded with source commit and SHA-256 in [`PROVENANCE.md`](PROVENANCE.md).

### Who did what

Frank Ponce directs the research, chooses hypotheses, makes acceptance decisions and holds the sealed material.
Claude (Anthropic, via Claude Code) is the implementer: code, experiments and write-ups. Astra, an AI advisor, reviews
designs and audits results. Sealed task families are written by separate blind subagents.

## License

Apache License 2.0; see [`LICENSE`](LICENSE).
