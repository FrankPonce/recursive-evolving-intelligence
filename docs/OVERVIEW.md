# REI: research overview

**REI (Recursive Evolving Intelligence)** is a research project on a persistent program-synthesis system that learns
reusable libraries and contextual procedural memories across sessions. Its core contains no language model: it searches a
bounded functional program language, verifies candidates on input-output examples, and keeps what it acquires under
provenance. Since 2026-12-21 the single-shot default also uses three small learned components trained offline on
generated tasks: an MLP verifier, a linear operand scorer and a logistic policy that decides when to run an expensive
hypothesis stage (META1V2).

> **Current state (2026-12-22):** scoreboard of record, single shot at work 10 s, **259 / 10** (246 / 9 before RELATIVE-1) under accounting
> `v8+graph0` (PEER-METER arm B, itself a gain of +3 on development material, partly from computation the budget no longer charges: the concept graph is built uncharged). In the lifelong profile PEER-METER's frozen rule failed (wrong fits
> +12, 3 allowed) and B was switched on by a decision made after the result. RELATIVE-1 passed its rule and
> is on by default since 2026-12-22; ARENA-1 found REI behind CrossBeam on its published string tasks (61 against 93). Before it: 243 / 9 under `v8` (dev592 182/2,
> dev83 25/6 on 77 tasks of which 72 have hidden cases, SM55 36/1), set by the audit-fix gate (`experiments/AUDIT-FIXES/`);
> 244 / 9 with META1V2 before exam tasks stopped sharing saved work; 243 / 9 on main `a8bc482` before META1V2.
> Development material only. See [`RESEARCH-RECORD-2026-12-21.md`](RESEARCH-RECORD-2026-12-21.md) (its 2026-12-22
> status, corrections in section 7, results of 2026-12-22 in section 8) and the full audit
> [`audit/2026-12-22-full-audit.md`](audit/2026-12-22-full-audit.md) for defaults, adopted and rejected mechanisms,
> methodology changes and open caveats. The sections below describe the
> earlier record and are not updated result by result.

This page is the research summary: the question, what has been shown and what has not, how results are produced, and
where each record lives. The canonical vision is [`VISION.md`](VISION.md); the current state by function is
[`STATE-OF-REI.md`](STATE-OF-REI.md); every result, negative ones included, is in
[`results-ledger.md`](results-ledger.md); the index of experiments is [`experiments-index.md`](experiments-index.md).

> **Read this first.** Almost every number here is *development* evidence: the material was written, generated or
> tuned on by the same agent that built the system. The sealed, blind-authored sets (AB-1, AB-2 and CTX-1b) and the
> machine-authored request sets of A1-1 to A1-3 were written by language models of the same vendor as the implementer. Nothing here shows
> general intelligence or recursive self-improvement, and several earlier headlines are provisional because REI's
> budgets were wall-clock budgets (see [Limits](#limits-of-the-evidence)).

## Research question

| level | question | status |
|---|---|---|
| Program | Can an artificial cognitive system acquire knowledge, invent computational mechanisms, and incorporate them into its own architecture to achieve sustained development? | in progress; invention not shown |
| First paper (testable) | Can a persistent system autonomously acquire improvements to its own learning machinery that progressively reduce the cost of reaching a capability on unfamiliar problems, against fixed-machinery and conventional-optimization controls? | **untested** |
| Current line | Does what REI learns in one session make later sessions cheaper or more capable, without damaging learning on new material? | partly answered; see results |

Source: [`research-questions.md`](research-questions.md), including the six-part publication threshold for a positive
answer to the first-paper question.

## What REI is, in one paragraph

REI solves list-and-number tasks given as input-output examples by searching for a program in a typed, bounded JSON
program language run by a trusted kernel with fuel limits. One solver (`rei.solver.Rei`) runs a fixed plan in which
the first fitting program wins and unused allowance passes on: a structural **deduce** stage, a **bidirectional**
stage (forward enumeration with library macros, plus backward search through witness functions that REI acquired
earlier), and **REI-best** (semantic-memory recall by MAC/FAC and a concept graph, then decomposition). After each
learning phase, **consolidation** extracts recurring subtrees of REI's own solutions into a **library of named
abstractions** that later search can call by name and that later abstractions can build on. A **contextual procedural
memory** stores each solved experience with all of its dependencies and can activate a few recalled memories as
searchable operators in a new context. REI's state persists as a write-once, hash-verified **lineage** of checkpoints.
Sources: [`rei/solver.py`](../rei/solver.py) (module docstring), [`rei/context.py`](../rei/context.py),
[`PROVENANCE.md`](../PROVENANCE.md).

```mermaid
flowchart LR
    T([task: input-output examples]) --> D
    subgraph Solve["solve: first fitting program wins, unused allowance passes on"]
        D[deduce<br/>structural chain to map/filter core]
        B[bidir<br/>forward enumeration + backward witnesses]
        R[REI-best<br/>MAC/FAC recall, concept graph, decompose]
        D --> B --> R
    end
    R --> V{fits visible cases?}
    V -- yes --> L[learn: record solution]
    L --> C[consolidate:<br/>named abstractions]
    C --> LIB[(library of named<br/>abstractions)]
    L --> PM[(dependency-complete<br/>procedural memory)]
    LIB -. searchable operators .-> D
    LIB -. macros .-> B
    PM -. recall / activate .-> B
    L --> LN[(write-once lineage<br/>checkpoints)]
    K[[trusted kernel: types, fuel 256 visits, depth 24]] --- Solve
    W[[work meter: deterministic budget in reference seconds]] --- Solve
```

## How results are produced

The rules ([`methodology.md`](methodology.md)):

- **Pre-register, freeze, run once, keep negatives.** Each experiment states its question, material, arms, budgets
  and decision rule in `PREREG.md` or `PLAN.md` before the reporting run. The plan and runner are committed together;
  the run records the commit and input hashes. Every reading goes into the ledger.
- **Independent material.** Claims beyond development need tasks written by an author who never saw development data.
  Here those authors are blind subagents; the tasks are sealed outside the repository with SHA-256 hashes recorded, and
  the implementer never reads them.
- **Controls before comparisons.** Ablations, size-matched random controls, oracle ceilings and headroom checks.
- **Audit.** An AI advisor (Astra) reviews designs and results. Its findings have changed designs and corrected results
  (for example DEV-1's erratum and the work-budget accounting revisions).
- **Compute honesty.** After CARRY-1 showed that machine speed decided every contrast under wall-clock budgets, the
  project adopted a benchmarking standard (BENCH-CAL: one CPU model, one pinned worker per physical core, speed probes,
  outcome-blind reruns) and then deterministic work budgets (WORK-1). A native Rust core is admitted only after
  differential tests show it identical to the Python reference.

## Results

| finding | evidence | source |
|---|---|---|
| **Recursive library learning compounds once search is strong enough.** Recursive minus one-step library on levels 2-3: +31 of 160 (31 wins, 0 losses, interval [21, 41]), all 4 sealed families positive. The earlier attempt with weaker search missed its threshold (+7 of 158, +8 required) | sealed, blind-authored | [AB-2](../experiments/AB-2-search-reach/RESULT.md), [AB-1](../experiments/AB-1-recursive-abstraction/RESULT.md) |
| **Named abstractions make deeper tasks reachable.** Level 3 named minus inline +4 (4 wins, 0 losses, [1, 8]); adopted as REI's default | development | [DEV-3](../experiments/DEV-3-named-abstractions/RESULT.md) |
| **The level-3 bottleneck is knowledge access.** Given only the task's true concepts, REI solves 142 of 198 level-3 tasks (72 %); her own library holds every needed concept for only 55 of 198 | development (diagnostic) | [ORACLE-1](../experiments/ORACLE-1-factorial/RESULT.md) |
| **Machine speed, not knowledge, decided the carry-over contrasts.** Under wall-clock budgets sessions ran either fast or about 1.7× slower; no beneficial carry-over was detected | diagnostic | [CARRY-1](../experiments/CARRY-1-carryover/RESULT.md) |
| **A calibrated benchmarking configuration.** SMT sibling sharing costs 1.65× (Genoa); 8 workers pinned one per physical core give 0 of 148 differing attempts across 8 replicates | engineering | [BENCH-CAL](../experiments/BENCH-CAL/RESULT.md) |
| **A native core identical to the reference.** About 11.4 M differential kernel evaluations with 0 mismatches; enumerator identical on every tested task; ×18.1-21.6 over the accelerated Python enumerator on a pinned core | engineering | [native/README](../native/README.md) |
| **Deterministic work budgets.** Full learning trajectories identical across processes, hash seeds, load and backends in WORK-1; reference-second rates fitted with R² 0.973. CTX-1b's determinism replicate then exposed charged work depending on the worker process's history (not the machine); fixed in accounting v6, which then passed an all-arm gate on development material (Gate 0: 20 cross-condition groups, 0 differing; overshoot at most 0.003 reference s). Exact candidate-level stopping is not yet established | engineering | [WORK-1 NOTES](../experiments/WORK-1-budgets/NOTES.md), [CTX-1b diagnosis](../experiments/CTX-1b-context/DIAGNOSIS.md), [Gate 0](../experiments/GATE-0-determinism/RESULT.md) |
| **Faster search changed what REI learned** on one tuned-on stream: native +4 level 1-3 solves over sessions 2-7 (31 vs 27) at matched nominal wall-clock allowances, replicates identical, libraries diverging (26 native-only entries). The native arm did about 2.5× the reasoning per unit time, measured in calibrated reference-work units | development (diagnostic) | [C1](../experiments/C1-native-capacity/RESULT.md) |
| **Contextual procedural memory under deterministic budgets (CTX-1b): not adopted.** On 8 sealed families, relevance-based activation was the only arm that changed the aggregate outcome (13.25 vs 9.25 level 1-3 solves per stream; returning contexts +13, 7 wins, 0 losses; new contexts +3), but the gain sat in 4 of 8 families (5 required), relevance was not separated from random activation under the frozen criteria, and 2 of 9 integrity counts were nonzero (4 of 40 determinism pairs differed in budget counters only; 90 small allowance overshoots). Promising but uneven; not validated lifelong transfer. An erratum corrected two descriptive statements; a later diagnosis found the counter cause and fixed it in accounting v6 | sealed, blind-authored | [CTX-1b](../experiments/CTX-1b-context/RESULT.md), [diagnosis](../experiments/CTX-1b-context/DIAGNOSIS.md) |

## Four dimensions of capability

The advisor asked that REI be evaluated "along four dimensions rather than merely one solve-rate benchmark" (advisor
review, 2026-12-20). Each dimension is defined by the advisor's question; the operationalization is this project's.
They are complementary objectives, but **hidden-valid solve rate is the primary outcome every dimension is ultimately
judged against** (the owner, 2026-12-20): solve rate stays central, and REI must eventually be compared directly with
language models on logic tasks. The stated goal: "REI becoming progressively more intelligent without becoming
progressively more computationally expensive."

| dimension (advisor's question) | operationalized as | evidence so far | next measurement |
|---|---|---|---|
| **Computational capacity**: "How much reasoning can she perform per second?" | reference seconds of work per wall second on fixed hardware, judged by solve rate at a fixed wall-clock allowance | Capacity grew: C1's native arm did about 2.5× the Python path's reasoning per unit time; `native2` did Gate 0's identical work in 47 instead of 111 min; native enumerator ×18.1-21.6. In solves, thinner and mixed: C1 +4 level 1-3 on one tuned-on stream; SCREEN-1 deduce 26 → 35 of 60 from 10 to 120 s; STUDY-1 more inline time −5 | SCALE-1 Track A ([draft](research/scaling-curve-prereg.md)) |
| **Strategic intelligence**: "How effectively does she allocate her resources?" | which stage gets the allowance, which memories are activated, which fitting candidate is returned | Mostly negative: learned time shares lost to fixed ones (DEV-2); procedure search found nothing beyond a hand baseline (ISO-2); selection mattered little with REI's own library (ORACLE-1, −2). Relevance-based activation gave the one positive descriptive signal (CTX-1b), not separated from random activation under its rule | CTX-2 ([draft](research/ctx-2-proposal.md)); wrong-generalization counts in SCALE-1 |
| **Acquired intelligence**: "How much persistent capability emerges from experience?" | later solve rate attributable to what was learned, on new problems, against a fresh start at the same allowance | Within a family, yes: recursive library +31 of 160 on sealed families (AB-2). Across curricula, no: negative transfer (LIFE-1, LIFE-2). Largest gap is acquisition: true concepts lift level 3 from 39 to 142 of 198 (ORACLE-1) | SCALE-1 Track B: does learning-time compute become capability usable at low compute? |
| **Resource efficiency**: "How little RAM, energy and computation does she require?" | reference seconds, real CPU time, peak memory and energy per solve | Only computation is measured: exact reference seconds per solve under work budgets, plus real CPU and wall time. Uncharged cache builds are still real computation (Gate 0: about 982 s of pool and 194 s of row-pool builds). Memory and energy never measured | SCALE-1 memory instrumentation and mobile-memory track |

The advisor's longer-term aim is "a factorial evaluation establishing whether they reinforce one another"; none has
been run. The record already shows interactions: capacity can become acquired knowledge when an early solve unlocks
later ones (the cascade in CARRY-1 and C1), and strategy decides whether acquired knowledge helps or interferes
(LIFE-1, CTX-1b). Judging all four by solve rate keeps a speed gain from being read as an intelligence gain. The
direct comparison with language models is proposed in [`research/external-benchmark-proposal.md`](research/external-benchmark-proposal.md).

## Where REI is limited: a diagnosis (plans and diagnostics, not results)

The advisor's reading of the diagnostics on spent CTX-1b material (advisor review, 2026-12-20, LANG-2 decision) rates
each kind of limitation by the strength of its evidence. All of it is diagnostic; the records are on branch
`claude/mbx-ii-proposal` (`experiments/MBX-A0-S0-diagnostics/`).

| limitation | rating | evidence |
|---|---|---|
| **Selection** of knowledge REI holds | low | better activation sets recovered 8 of 235 binding opportunities, mostly controls (MBX-A0) |
| **Allocation** of the allowance among stages | medium | more budget for decomposition recovered 4 tasks with no losses, as many as 4× the incumbent's allowance, against 7 for the best fixed schedule per task (MBX-S0) |
| **Construction** of new knowledge | very high | 96 of 99 failures recoverable with the task's own concepts lacked a concept (ACQUIRE-1 evidence) |
| **Expressibility** | high | blind classifiers judged 9 of the 29 never-reached concepts to need constructs outside REI's language (CLASSIFY) |
| **Composition** | high | 24 zip-shaped tasks combine two concepts' outputs; REI's REI-best stage can express this (a map over zipped pairs; equivalence argued, construction kernel-verified) but REI does not find it, and could not store such a program today. The earlier "language gap" reading was retracted |
| **Resource restrictions** | newly identified | CLASSIFY-V (final): verified witnesses for at least 9 of the 29 concepts (6-11 nodes), 8 probe-equivalent on 300 probes; of all 37 programs submitted (incl. 12 calibration concepts), 24 verified, and 5 failed on the kernel's caps of 48 nodes, depth 9 and 256 evaluation steps |
| **Construction-consolidation gap** | newly identified | programs using any of the 10 operators that exist only in REI-best's stage (folds, scans, row operators, `d_div`) are rejected by procedural memory and silently dropped from the library (CAPABILITY-0); 2 verified witnesses use one |

Interpretation rule (advisor): a verified witness establishes finite-example realizability; probe-equivalence is
additional evidence, not proof; failures are unresolved, not inexpressible.

**Approved next, as plans:** LANG-2b, inducing bodies for REI's existing higher-order operators from smaller derived
synthesis problems (for example window rows: left and right neighbors to a target), with no language change; and CAP-1,
varying program size, depth and execution fuel independently with stage-specific policies. The advisor's guiding
distinction is between three budgets (discovery, representation and execution), with the aim to "increase the
complexity of what REI can understand without proportionally increasing the complexity of what she has to search". The
same review separates declarative, procedural and strategic knowledge, with MBX as a possible future home for
strategic knowledge.

## What did not work

Published with the same weight as the wins (detail in the ledger and each `RESULT.md`):

- **Procedure search.** Searching over REI's own acquisition procedures found nothing beyond a hand baseline (ISO-2),
  and the only headroom ISO-1 found came from dropping one step, not from composition. Imported pilot 1 had the same
  shape: optimizers won by searching less.
- **Lifelong transfer was negative.** A lifelong REI scored −21 against fresh starts across 7 curricula (LIFE-1).
  Relevance selection and forgetting did not fix it (LIFE-2, −8 against a threshold of −3), and knowledge tiers with
  probation were not adopted (ADMIT-1).
- **Studying mode** (revisiting unresolved experiences with larger budgets) was −3 at level 3 (STUDY-1).
- **Decompose-v2** produced 0 solves in all 12 streams in the position it was given (DEV-4).
- **Adaptive time shares** learned from solve counts lost to fixed shares (DEV-2).
- **Language grounding on fresh wording** failed its safety thresholds in A1-1 and A1-3.
- **CTX-1's passing rule** rests on an anomalous baseline and does not stand as evidence of transfer.
- **CTX-1b** did not adopt contextual memory with activation: its gain was concentrated in too few families, and
  exact determinism of budget counters failed in 4 of 40 pairs.

## Limits of the evidence

1. **Same-vendor authorship.** Every sealed, blind-authored set was written by language-model subagents of the implementer's
   vendor. A1-1 found its fresh set easier than an earlier set for every arm, a likely same-vendor bias.
2. **Generator-shaped families.** Tasks come in families with graded levels (L0-L3 plus controls) built around hidden
   concepts; results may not transfer to tasks without that structure.
3. **Wall-clock exposure.** Before WORK-1, budgets were wall-clock. The exposure audit rates DEV-1, LIFE-1, LIFE-2's
   decisive −8, ADMIT-1 part 1 and CTX-1 as HIGH, so those headlines are provisional
   ([`audit/wallclock-exposure.md`](audit/wallclock-exposure.md)).
4. **Single runs.** Most experiments before CARRY-1 ran one replicate.
5. **Narrow domain.** All tasks are list-and-number functions in one program language. No external benchmark result
   has been produced in this repository.
6. **Taught versus acquired.** REI's operators, witness forms, search plan and consolidation rule were written by
   people or by the implementer. What REI acquires is programs, abstractions and memories inside that frame.

## Repository map

| path | what |
|---|---|
| [`rei/`](../rei) | new research code: the solver, contextual memory, work budgets, benchmarking, native adapters |
| [`engine/`](../engine) | verbatim snapshot of the EX NIHILO engine and REI's lineage (do not edit; [`PROVENANCE.md`](../PROVENANCE.md)) |
| [`native/`](../native) | Rust (PyO3) kernel and enumerator with differential-test harnesses |
| [`experiments/`](../experiments) | one folder per experiment: plan, frozen runner, results, write-up |
| [`docs/`](.) | vision, state, methodology, ledger, research notes, audits, ADRs |
| [`docs/paper/`](paper) | arXiv LaTeX draft, sourced only from committed records |
| [`paper/`](../paper) | claims registry and generated tables (`paper/build.py`) |
| [`lineages/`](../lineages), [`imported/`](../imported), [`docs/imported/`](imported) | verbatim imports from the source projects |
| [`benchmarks/`](../benchmarks) | re-runs of imported benchmarks |
| [`tests/`](../tests) | tests for new code, provenance integrity and paper tables |

## How this work was done

REI is AI-assisted research, and the roles are explicit:
- **Frank Ponce**: author and principal investigator. Research direction, hypotheses, acceptance decisions, custody
  of held-out material.
- **Claude** (Anthropic, via Claude Code): the implementer. Wrote most of the code, ran the experiments and drafted
  the write-ups under written integrity rules.
- **Astra**: an AI advisor used for design reviews and result audits.
- **Blind subagents** (Sonnet) wrote the sealed task families from briefs; they never saw development data, and the
  implementer never reads their tasks.

## Paper

A LaTeX draft for arXiv is in [`docs/paper/`](paper/README.md). Every number in it carries a comment with the file it
came from, and `docs/paper/check_sources.py` fails if a cited file is missing.
