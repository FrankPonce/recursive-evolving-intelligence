# CASCADE-1: how much does one acquired concept unlock? (draft plan, not frozen)

Drafted 2026-12-19 at the advisor's suggestion, after CARRY-1.
- **Status:** proposal.
- **Material:** tuned-on development material only (the CTX-1 stream).
- **Prerequisites:** none for local runs. Wall-clock budgets need BENCH-CAL conditions; deterministic budgets
  (REI-NATIVE / PULSAR-II, phase B) make it exact.

## Why

In CARRY-1, one elementary solve decided whether three later solves happened. When S1-B-L0-09 was solved (only in fast
sessions), what REI learned from it unlocked S1-B-L1-02, L2-04 and L3-04, and S1B scored 4 instead of 1.

That is both a strength and a hazard of recursive learning:
- small differences in early acquisition grow into large capability differences;
- so small hardware differences can pass for architectural ones.

CARRY-1 observed the cascade only alongside a speed difference. CASCADE-1 isolates it as a learning effect, with machine
speed removed.

## Design: counterfactual forks

1. **Branch point.** Run a LOCAL REI through the CTX-1 stream to the moment just before a pivotal acquisition: for S1B,
   just before S1-B-L0-09. Snapshot it. REI snapshots are already persisted per task.
2. **Two branches from the identical snapshot:**
   - **GIVE:** REI learns the elementary solution, using the exact program a fast CARRY-1 run found (recorded in
     `results/carry1.json`), through the normal `learn()` and consolidation path;
   - **WITHHOLD:** the task is recorded as unsolved, exactly as in a slow run.
3. **Continue** both branches through the rest of the session, and optionally the rest of the stream. Use identical
   budgets and process conditions, and replicate (3 per branch).
4. **Measure:**
   - downstream solves (L1-L3, cold starts in later returning sessions, controls);
   - which later solutions call the acquired entry, directly or through dependencies. This traces the program
     dependency graph, not just outcomes;
   - realized compute.

## Generalization: knockout scan

Over a reference lifelong run, for each library entry acquired, fork just before its acquisition and withhold it. The
downstream loss measures that concept's **causal leverage**.

The distribution matters:
- if a few concepts carry most of the downstream capability, curriculum and studying should target them;
- concepts with no leverage are candidates for forgetting.

This links to STUDY-1 and ADMIT-1's open questions about which knowledge is worth keeping.

## Validity

- Both branches start from a byte-identical snapshot (hash recorded).
- Strict per-task exams.
- Budgets:
  - under deterministic work budgets, the comparison is exact (no replicate noise from speed);
  - under wall-clock budgets, it runs under BENCH-CAL conditions with the speed probe, and flagged sessions are rerun.
- Units: forks (branch pairs), not tasks. Tasks within a cascade are not independent observations.

## Cost

- Local, or a small Verda job.
- One branch pair of the S1B remainder is about 1-2 CPU-hours at 10 s per task.
- The knockout scan scales with the number of acquired entries: about 70 in a 7-session LOCAL run. That is a Verda
  job, run only after the single-branch version shows the method works.
