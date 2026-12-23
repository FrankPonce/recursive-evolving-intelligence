# Deterministic work budgets: design (phase B of REI-NATIVE / PULSAR-II)

> **Revision 2026-12-19 (after Astra's review; implemented in `rei/work.py`).** This supersedes the unit table and the
> `Work` object below where they differ.
>
> **Mechanism: a deterministic virtual clock.**
> - In work mode, each stage module's `time` is replaced by a shim whose `perf_counter()` returns virtual seconds:
>   the sum over budget counters of counter × rate.
> - Every existing deadline, share, carry-over and conversion runs unchanged on that clock. Engine files stay
>   byte-identical.
>
> **Budget counters.** All are implementation-independent: any native component must charge them identically.
> - `generated`: every enumerator candidate, including those rejected by size, novelty or type, so rejected
>   candidates are never free;
> - `executed`: observational-equivalence evaluations;
> - `visits_logical`: PULSAR M1's charged visits (cached children charged their visits), plus size(program) for
>   reference `execute` calls outside the enumerator;
> - `executions`: reference `execute` calls outside the enumerator;
> - `witness_ops`: backward search operations;
> - `structural`: REI-reference semantic checkpoints, meaning clock reads in deduce, decompose, reasoning, genesis
>   and the solver;
> - `retrieval`: CTX recall and activation checkpoints.
>
> **Recorded, never budgeted:** `visits_actual` (node visits really evaluated after caching, so the computation that
> caching saves is visible), consolidation, real wall and CPU time.
>
> **Exhaustion and overshoot:** a stage stops at its next clock check after its virtual deadline. Work between checks
> completes, so overshoot is deterministic and bounded by one check interval. The enumerator's own clock reads are
> free; it pays through `generated`, `executed` and visits.
>
> **Conversion and transfer:** the existing rules (shares, `left()`, REI-best's carry-over, 12,000 candidates per
> second) evaluated on virtual seconds.
>
> **Safety fuel:** each `execute` keeps 256 node visits, independent of the budget.
>
> **Process-history independence:** element-function pool builds are never charged. Otherwise a fresh process, a warm
> one and a checkpoint-restored one would spend different budgets on the same task.
>
> **Rates:** provisional (`RATES_VERSION = 'provisional-1'`), to be calibrated by regression on the BENCH-CAL standard
> machine. Determinism does not depend on them.
>
> **Validation so far:** 16 tasks solved in 3 processes (different hash seeds, warm and cold, concurrent load) give
> identical stage, program and counters. Full learning trajectories are tested next. Learned abstractions: named
> entries are charged through their nested `execute` calls (executions plus size); dependency-complete charging of
> their inner visits comes with native integration.

Drafted 2026-12-19 after the advisor approved designing work budgets together with the native core.
- **Status:** design. Implementation follows in stages, each gated by tests.

## Why

REI's budgets are wall-clock. CARRY-1 and BENCH-CAL showed this turns machine speed (SMT sharing, instance type,
throttling) into different results. It also means a faster kernel changes what REI finds, which would invalidate
comparisons across the migration.

**With work budgets:**
- the same budget gives the same search on any machine, under any load, in Python or in Rust;
- faster code finishes sooner;
- separately, a fixed-wall-time mode shows what extra speed buys REI's reasoning.

The advisor's two questions then become two clean measurements:
1. **Same work, less time:** computational efficiency.
2. **Same time, more work:** improved reasoning.

## Principles

1. **Every stage has a counted unit, and the counts are identical across implementations.** The native enumerator
   already reproduces Python's generated and executed counts exactly (search-level differential test), so a budget in
   those units means the same search in both.
2. **A candidate is not a unit of cost.** Budgets are charged in **node visits**, the kernel's own fuel unit: a
   candidate built from cached children is charged the children's visits (PULSAR M1 rule, reproduced natively), and
   higher-order bodies are charged per element. Candidate counts are recorded next to visits.
3. **Execution fuel and the reasoning budget are separate.** Each program evaluation keeps its own fuel limit (256 node
   visits, the kernel's safety limit). The reasoning budget is REI's total allowance for a task, summed over
   evaluations.
4. **Unused budget flows forward, as unused time does today.** It is deterministic: a stage that stops early hands its
   remaining units to the next stage, converted at fixed rates.
5. **Everything else is recorded, not budgeted:** CPU time, wall time, cache builds and serialization. These are
   reported per stage so efficiency claims can be checked.

## Units per stage

| stage | budget unit | recorded alongside | current support | work needed |
|---|---|---|---|---|
| deduce | node visits of candidate bodies and predicates (one `execute` each, metered) | bodies tried | none (REI-owned code, clock per candidate) | small: meter `execute` calls in `rei/deduce.py` |
| bidir forward | node visits of evaluated candidates | generated, executed candidates | `ResumableEnumerator.slice(cands=…)` exact; native `Enumerator.slice` exact | add a visits budget to both; native records visits per evaluation |
| bidir backward | witness operations (`Backward.ops`) | applications, accepted, rejected | `ops_budget` exists; REI passes `ops=None` | trivial: pass `ops=` |
| macfac, conceptgraph | candidates (their existing unit), plus visits | executions | already counted, but converted from wall seconds × 12,000 | pass counts directly; remove the fixed 20,000 floors that exceed small budgets, or charge them |
| decompose v1/v2 | node visits of bodies tried | bodies, generated | counters exist, unused as budgets | moderate: a subclass in `rei/` (engine files stay pinned), plus a work version of the "compete" rule |
| recall / activation (CTX) | memory executions and their visits | executions | `macfac.activate` counts executions | small |
| consolidation | none (deterministic, outside the solve budget) | candidates scored, CPU | — | record only |

**Learned abstractions:**
- Named library entries currently run as Python closures that call `execute` with fresh fuel. Their inner node visits
  are therefore invisible to the outer count: a call is charged as 1 node.
- A work budget must charge the inner visits. Otherwise learned abstractions would get free computation, and
  comparisons between learning arms would be biased.
- The native kernel's dependency-complete execution of library entries (entries executed as program bodies) gives this
  directly. The Python path needs a metered wrapper for named entries.
- This is a requirement, tested by a program that calls an abstraction: its charged visits must equal those of its
  inlined expansion plus the call nodes.

## Budget object

```python
Work(visits=V, ops=B, shares=None)      # V: total node visits for the task; B: backward witness ops
rei.solve(task, seconds=None, work=Work(...))
```

**Shares,** as in the wall-clock plan:
- deduce 20 %, bidir 30 % (forward 20 % of that slice, then backward, then forward);
- REI-best the rest: macfac 25 %, conceptgraph 15 %, decompose 60 %.

Each share is in visits. Unused visits carry forward.

**Calibration:**
- On the BENCH-CAL standard (CPU.16V.64G, 8 pinned workers, Python reference path), measure visits per second per stage
  on tuned-on material.
- `Work.reference(seconds=10)` is the budget whose expected Python wall time on the standard machine is 10 s.
- The constants are recorded in the code and in every result file, and recalibrated only by an explicit, recorded
  migration.

**Reporting per task:** budget, units spent per stage, candidates, visits, witness ops, retrieval executions, CPU and
wall per stage, and which implementation ran it (Python or native).

## Validation

1. **Determinism:** the same task and budget twice, under different machine load (pinned and loaded), must give
   identical per-task rows: solution, via, units spent.
2. **Implementation independence:** Python reference vs PULSAR vs native, under the same work budget, must give
   identical rows. The native enumerator's search-level differential test already covers the forward stage.
3. **Equivalence with today's behavior at the calibration point:** a development experiment on tuned-on material
   compares wall-clock REI (BENCH-CAL standard) with work-budget REI at the calibrated budget. Differences are reported
   as the behavior change of the budget type, not hidden.
4. **Learned-abstraction charging:** the test in "Learned abstractions" above.

## Order of implementation

1. Visits accounting in the native enumerator and in a Python `ResumableEnumerator` subclass (via PULSAR M1's `visits`).
   Differential test: identical visits.
2. Backward `ops=`; macfac and conceptgraph count pass-through.
3. Deduce metering (REI-owned).
4. Decompose subclass with counted budgets.
5. `Work` object, shares, carry-over, calibration on the BENCH-CAL standard (a short Verda job).
6. The determinism and implementation-independence tests, then the development experiment (item 3 of Validation).

Experiments keep running on calibrated wall-clock budgets until step 6 passes. CTX-1b does not wait for this. If work
budgets are ready first, CTX-1b reports both budget types.
