# PULSAR fixed-time comparison: protocol (frozen 2026-12-02, committed before any result was seen)

**Question (Astra, via OB2-0).** OB2-0 skipped about 11 % of executions without changing valid solves at 10 s,
because each search level is many times larger than the last. Does a 5–6× faster *execution profile* reach the next
level, and solve more, at the same wall budget?

**Families.** CA2 generator seeds **34–43**, `ca2_diag.generate(sd, 8, 12)`, related + unrelated = 24 tasks per
family, 240 tasks in total.

Freshness check, done before the run:
- OB1 used families 14–23 and OB2-0 used 24–33.
- The lifelong pilot used other generators.
- No other script in `examples/`, line in `docs/RESULTS.md` or file in `results/` references families 34–43 (grep
  plus a parse of every `family`/`families` field in `results/`).
- A smoke test used family 90 only.

**Arms.** Both run plain typed bottom-up enumeration with OE (`search.Enumerator`, A3 + higher-order substrate):
- `reference`: count-built pool (1,500 candidates per element type), trusted evaluator;
- `accelerated`: the same pool, plus the adopted fast paths M1 + M3 + M3b.

The two profiles make identical decisions at equal candidate counts; only speed differs.

**Budget.** 10 s wall per task, the full budget always used (no early stop). The pool is built once per worker
process, outside the clock.

**Execution.** One shuffled job list (seed 34) containing both arms, 10 worker processes on a 14-core / 20-thread
machine, so both arms share any load. Runner: `examples/pulsar_fixed_time.py`; raw output
`results/pulsar-2026-12-02/fixed_time_34-43.jsonl`, one stamped row per job.

**Endpoints.**
1. **Primary:** valid hidden-case solves. The solution is the first admitted program that reproduces the visible
   cases (as `ca2_diag.solve`), and the hidden check is always re-run. The comparison is accelerated − reference per
   family (10 paired families), with mean and bootstrap 95 % CI over families (10,000 resamples, seed 0).
2. **Secondary:** mean completed level (`levels_done`), the per-task level histogram, and tasks that went deeper or
   shallower.
3. **Descriptive:** executed candidates, CPU seconds, tasks gained and lost.

**Interpretation, fixed in advance.**
- **Development measurement, not a confirmation of any hypothesis.** It answers whether speed converts to
  depth and solves on unseen families.
- **A null result on solves is reported as such.** That would mean the speedup is below the level growth factor at
  10 s.
- **No re-runs or arm changes after seeing results.** Any later variation is a separate, labelled run.
