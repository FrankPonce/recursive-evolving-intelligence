# OB2 × PULSAR factorial: protocol (frozen 2026-12-02, committed before any result was seen)

**Question (Astra).** Do Cosmos-mined computational laws (OB2) become useful once execution is fast (PULSAR)? Or
does PULSAR make the executions they avoid so cheap that the laws matter less? Either result is informative.

**Families.** CA2 generator seeds **44–53**, `ca2_diag.generate(sd, 8, 12)`, related + unrelated = 24 tasks per
family, 240 in total. Freshness was checked before the run: no file in `examples/`, `results/` or `docs/` contains
task ids `s44:`–`s53:`, a `family` field 44–53, or `generate(44..53, …)`.

**Laws.** Mined once before the run with `examples/ob2_laws.py:mine(3)`: unary chains, Ruler-style, certified on
the bounded domain stated in RESULTS OB2-0. Only **certified** laws are used. They are saved to
`results/ob2-factorial-2026-12-02/laws.json` with their mining CPU time.

**Arms.** All arms use the count-built pool (`search.make_pools_count(1500)`):

| arm | profile | engine | laws |
|---|---|---|---|
| A, A2 | reference | `ob1_engine.Guided` (plain) | no |
| B | accelerated | `pulsar_ob1.FastGuided` (plain) | no |
| C | reference | `Guided` (hard pre-execution skip) | yes |
| D | accelerated | `FastGuided` (hard pre-execution skip) | yes |

A2 repeats A to measure noise.

**Budget.** 10 s wall per task; a run stops at the first program reproducing the visible cases. One shuffled job
list (seed 44) holds all arms, run on 18 worker processes, so every arm shares machine load.

**Endpoints.**
1. **Primary:** valid hidden-case solves. This is checked as the paired per-family difference over the 10
   families, with bootstrap 95 % CI, for:
   - B − A (PULSAR)
   - C − A (laws)
   - D − B (laws given PULSAR)
   - the interaction, (D − B) − (C − A)
2. **Secondary:**
   - completed level of unsolved tasks (depth reached)
   - unique behaviours admitted
   - executed and skipped candidates
   - law-matching seconds
   - CPU and wall time
   - visible-only fits (solutions that fail the hidden cases)

**Costs reported separately:** law acquisition (mining CPU), pool construction, per-candidate law matching.

**Interpretation fixed in advance.**
- **Development evidence.** No re-runs or arm changes after seeing results.
- **An interaction counts as supported** only if its CI excludes 0.
- **Fixed wall time is not equal total compute.** Mining cost is amortized over the 240 tasks and reported.
