# BENCH-CAL: a reusable, calibrated benchmarking environment for REI (draft plan, not frozen)

Drafted 2026-12-19 at the advisor's request (Astra, after CARRY-1), before CTX-1b.
- **Status:** proposal. Nothing is implemented or run. It needs the owner's yes for the Verda run.
- **Material:** tuned-on development material only (the CTX-1 / `dev9` session files, already used many times) and
  synthetic workloads. No fresh or sealed material is consumed.

## Why

CARRY-1 found that REI's wall-clock budgets turn machine speed into results:
- sessions ran either fast or about 1.7× slower;
- fast sessions solved more;
- one race decided every contrast.

The cause is consistent with SMT core sharing, but unverified: the machine's topology was not recorded. The exposure
audit (`docs/audit/wallclock-exposure.md`) shows several earlier results with the same risk.

Pinning workers is necessary but not sufficient. Virtual machines can still vary: hypervisor steal time, turbo and
thermal limits, noisy neighbors, differences between instances of one type. BENCH-CAL measures what a configuration
actually delivers, chooses one, and fixes validity criteria **before** any CTX-1b result exists.

## What BENCH-CAL builds (reusable by every later runner)

A small module, `rei/bench.py`, with tests. It is infrastructure only and does not touch the reasoning code.

| function | records |
|---|---|
| `topology()` | CPU model, sockets, cores, threads, the SMT sibling map (`/sys/devices/system/cpu/cpu*/topology/thread_siblings_list`), `lscpu`, kernel, Python version, instance type and id, hypervisor flags |
| `plan_affinity(n, mode)` | the CPU set for each worker: `physical` (one logical CPU per physical core, never two siblings), `logical` (any logical CPU), `none` |
| `pin(cpus)` | `os.sched_setaffinity(0, cpus)` in the worker, verified by reading it back |
| `probe()` | a fixed, deterministic CPU workload: a fixed list of `cosmos.execute` calls on fixed programs and inputs, plus a fixed enumeration of N candidates on a fixed task. Returns wall seconds, process CPU seconds and a checksum (so the workload is provably identical) |
| `clock()` | per-task wall, `time.process_time()` CPU, timestamps, and `/proc/stat` steal and iowait deltas |
| `RunRecord` | all of the above, written into every result file next to the rows |

**Two probe workloads:**
- The **kernel probe** reflects REI's dominant costs: execution, serialization, enumeration.
- The **REI probe** is a fixed replay: a short fixed list of tuned-on tasks solved by a fresh REI with **counted**
  budgets wherever the engine already supports them (`ResumableEnumerator.slice(cands=…)`, backward `ops=`, macfac
  and conceptgraph candidate counts). Its wall time measures speed on REI's real code paths without depending on speed
  for its outcome.

## Calibration experiment

**Machines:** two on-demand instances of the type CTX-1b would use (CPU.16V.64G), plus one instance of a type with a
different CPU family (CPU-TURIN) for contrast. Same location where possible.

**Configurations** (each machine runs all of them, in randomized order, twice: early and late):

| factor | levels |
|---|---|
| concurrent workers | 1, 2, 4, 6, 8, 10, 12, 14, 16 |
| affinity | `physical`, `logical`, `none` (`physical` only up to the physical-core count) |
| workload | kernel probe; REI probe |

Each configuration runs about 60 s of probes per worker, repeated. Load is matched by construction: all workers start
together and run the same workload.

**Measured per configuration:**
- per-worker throughput (probe units per wall second) and its ratio to the single-worker baseline;
- coefficient of variation across workers and across repeats;
- CPU time / wall time per worker (time lost to scheduling);
- steal time;
- whether the bimodality seen in CARRY-1 reappears (a fast/slow split across workers).

**Follow-up stability check at the chosen configuration:**
- two tuned-on sessions (S0A, S1A) at 10 s per task, under CARRY-1's own runner, 3 replicates per machine;
- every task records the probe, timestamps and CPU time;
- this gives the flip rate and the session speed index under the chosen configuration. CARRY-1's figures are the
  baseline: 1.1% of attempts flip, 21 of 105 session-runs fast.

## Decision rules (fixed before the run)

1. **Topology:** it is recorded and reported whatever else happens. If the instance exposes no sibling information,
   `physical` mode is not available, and that is stated.
2. **Chosen configuration:** the largest worker count for which, under `physical` affinity (or the best mode if
   `physical` is unavailable):
   - median per-worker throughput is ≥ 90% of the single-worker baseline;
   - the coefficient of variation across workers and repeats is ≤ 5%;
   - CPU/wall is ≥ 0.95;
   - and no fast/slow split appears, defined as a per-worker throughput gap > 15% between the fastest and slowest
     quartiles.
3. **Instances:** if the two same-type instances differ in median throughput by > 5%, multi-machine experiments must
   counterbalance: every machine runs every arm equally and in randomized order, never one arm per machine.
4. **Pinning is shown to matter** if `physical` beats `none` on criterion 2. If not, pinning is still used (no cost),
   but the report says it made no difference.
5. If **no configuration** meets criterion 2 on this type, try another instance type before CTX-1b. Otherwise rule 3
   of the next section becomes a mandatory rerun-and-flag procedure.

## Validity criteria for every later experiment (adopted with this plan; outcome-blind)

**For every session or job:**
- the probe runs at start and end;
- per-task wall, CPU time and timestamps are recorded;
- steal is recorded.

**A session is flagged** if any of the following holds:
- its probe throughput deviates by > 10% from the calibration median for that configuration;
- its CPU/wall falls below 0.9;
- steal exceeds 5%.

**An experiment is valid** if ≤ 10% of sessions are flagged. **Flagged sessions are rerun**, decided by the flag alone,
before anyone looks at the results. Both the original and the rerun are kept and reported; the primary analysis uses
reruns.

**Randomization:**
- arms are assigned to workers and pinned cores in randomized, counterbalanced order (a Latin square over cores where
  feasible);
- execution order is randomized within blocks;
- no arm's jobs may be concentrated in a time window (CTX-1's FRESH problem): long and short jobs are interleaved, or
  run in session lockstep (all arms' session k together).

**Reporting:** realized computation (CPU seconds, candidates, backward operations) per arm, next to solves.

## Cost and time

- About 45-60 min per machine on three machines, running in parallel: roughly $0.60-$1.20 in total.
- The local smoke test comes first (topology and pinning on Linux are only simulated on Windows; the probe and the
  records are tested locally). Then a Verda smoke run of about 5 min.

## Deliverables

- `rei/bench.py` and its tests.
- The runner integration: a `--bench` option that records topology, pins workers and probes. It goes into a shared
  runner helper, so CTX-1b and later runners get it without copying code.
- `experiments/BENCH-CAL/RESULT.md` with the calibration curves, the chosen configuration and the topology of each
  instance.
- An update to `docs/methodology.md`: the benchmarking standard. Every later Verda experiment cites the BENCH-CAL
  configuration it uses.

## What BENCH-CAL does not do

- It does not make budgets deterministic. That is the REI-NATIVE / PULSAR-II proposal's work, and under deterministic
  budgets speed affects only turnaround, not results.
- It does not rerun earlier experiments. Their replication follows the advisor's order: PROP-1A, AB-2, CTX-1b.

## Implementation notes and deviations (2026-12-19, before any Verda run; owner's go-ahead given)

- **Probes:** `rei.bench.probe` enumerates exactly N = 20,000 candidates of a fixed, unsolvable task, and
  `exec_probe` makes K = 40,000 reference `cosmos.execute` calls. Both are deterministic: identical checksums on
  repeat runs (`tests/test_bench.py`).
- **Deviation:** the "REI probe", a fixed REI replay with counted budgets, is replaced by `exec_probe`. Deduce and
  decompose have no counted budgets yet (phase B of REI-NATIVE / PULSAR-II), so a fixed REI replay cannot yet be
  deterministic.
- **Deviation:** the affinity mode `logical` is implemented as **`siblings`**: workers are deliberately packed onto SMT
  sibling pairs. Compared with `physical` at the same worker count, it measures the cost of core sharing directly.
- **Configurations:** worker counts 1, 2, 4, 6, 8, 10, 12, 14, 16 × {none, physical (≤ physical cores),
  siblings (≥ 2)}. 20 s per configuration, two rounds in randomized order.
- **Stability phase:** at the chosen configuration (or 4 workers if none passes, marked as not chosen by rule), that
  many concurrent LOCAL lifelong REIs (CARRY-1's arm E, `run_session` unchanged) run S0A then S1A at 10 s per task,
  with a probe before and after every session.
- **Machines:** Verda lists CPU.16V.64G as "AMD EPYC Rome or Milan", so two instances of one type may differ in CPU
  generation. The full run uses 2 × CPU.16V.64G (FIN-02, the location of CTX-1 and CARRY-1) and 1 × CPU-TURIN.16V.64G
  (FIN-03, AMD EPYC Turin).
- **Local smoke (owner's laptop, Windows; affinity unavailable):**
  - the harness, decision rule and stability phase ran end to end;
  - the probe throughput of two concurrent workers moved in lockstep and sagged after a few seconds of load (CV about
    0.28 even with one worker). That is machine-wide throttling, not probe noise, and it is consistent with the
    laptop's 2.5× slowdown noted in `HANDOFF.md`.
- **Verda smoke (CPU.16V.64G, FIN-02, 2.4 min, about $0.07):**
  - **topology recorded:** AMD EPYC 9654 (Genoa, although the type is listed as Rome or Milan), 16 logical CPUs, 8
    physical cores, 2 threads per core (siblings 0-1, 2-3, …), hypervisor (QEMU);
  - **probes:** CV about 3 %, CPU/wall 1.00, steal 0, one checksum per probe size;
  - **two workers packed onto one core's sibling threads ran 1.65× slower** (23,250 vs 38,250 candidates/s), which
    reproduces CARRY-1's 1.7× split directly;
  - **harness fix:** the stability phase probed with 20,000 candidates while the smoke calibration used 3,000.
    Throughput depends on probe size (later enumeration levels cost more), so the stability probes now use the
    calibration's size.
