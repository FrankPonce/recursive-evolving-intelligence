# Gate 0 result (2026-12-19): all-arm full-budget determinism under accounting v6

Approved by the advisor after the CTX-1b diagnosis. Development material only: dev streams `S0-S3:XYZW` / `ZWXY`,
sessions 1-4.

## Backend `native` (commit `0834b1d`; native enumerator, native execution, concept memo): **PASSED**

- **Machine:** one Verda CPU.16V.64G (AMD EPYC 7B12); 8 spawned worker processes; 10 reference s per task.
- **Run:** 111 min, about $1.10. The Verda smoke (0.3 s, two arms) passed first.
- **Design:** 30 process specs, 70 sessions, all five arms (FRESH, LOCAL, LOCAL+MEM, LOCAL+MEM+ACT, LOCAL+MEM+RAND):
  - **SEQ:** one process runs an arm's chain s1-s4, so sessions 2-4 have an identical prior trajectory history; each
    session is restored from the previous checkpoint;
  - **FRESH:** a fresh process per session, restored from SEQ's checkpoint;
  - **UNREL:** a process that first ran another arm on the other stream (unrelated history);
  - **DIFF:** a process that first ran another arm on the same stream (different-arm history).
  - Activation arms carry their accumulated stores and dependency-complete activated memories: 2,482 tasks had a
    non-empty activation set.
- **Agreement:** 20 cross-condition groups (2-4 conditions each; every arm's session 4 in all four conditions); **0
  differing**. Each group was compared on:
  - every row: phase, task, route, fit, hidden validity, program hash;
  - activation sets;
  - logical counters;
  - per-solve records: integer units, allowance, accepted, exhausted, where, overshoot;
  - end-of-session state fingerprints with wall stamps removed.
- **Errors:** 0 spec errors, 0 session errors.
- **Allowance:**
  - 0 solutions returned past their allowance (6,220 solves);
  - overshoot of exhausted solves (4,299): median 0.00004, p99 0.0008, max 0.003 reference s. CTX-1b under v5 had up
    to 0.17. The uncharged row-pool builds were evidently the main source of large overshoot inside enumeration
    batches.
  - Exact candidate-level stopping is still not established: the v7 design is in `experiments/NATIVE-2-factorial/NOTES.md`.
- **Learn-phase state changes:** witness statistics only.

  | outcome | solves | changed witness statistics |
  |---|---|---|
  | exhausted | 574 | 574 |
  | unsolved, not exhausted | 11 | 11 |
  | solved | 295 | 45 |

  - This is designed witness learning: Genesis adds each completed backward search's per-witness counts.
  - An interrupted backward search changes nothing, because `WorkExhausted` propagates before the update.
  - No other component changed in any learn-phase solve.
- **Excluded cache builds** (uncharged under v6; real cost recorded for efficiency and fixed-wall-time analyses):

  | cache | calls | would-be reference s | real wall s |
  |---|---|---|---|
  | `search.make_pools_count` | 4,061 | 914.6 | 981.9 |
  | `typed.row_pools` | 911 | 216.3 | 194.4 |
  | `macfac.encode` | 4,958 | 0.0 | 17.1 |

  - In this design `macfac.encode` found its variants already encoded: CTX's learned memories live in `rei.ctx['store']`,
    not in the semantic memory that macfac encodes. The leak that mattered was `typed.row_pools`.

Files: `results/gate0-native-summary.json`, `results/gate0-native-full.log`, `results/gate0-native-smoke.log`.
Private: `D:\Repos\rei-build\gate0\out\`.

## Backend `native2` (native REI-best search plus extended kernel; merged NATIVE-2, commit `0bef416`): **PASSED**

- **Run:** same design, same machine type (EPYC 7B12), 8 workers; **47 min against 111** (×2.4 wall at identical
  work); about $0.50. The Verda smoke passed first.
  - The first launch failed within 30 s: `verda_gate0.sh` had CRLF line endings from a Windows text-mode edit. It was
    fixed and relaunched; the record is kept.
- **Agreement:** 20 groups, **0 differing**; 0 errors; 0 over-allowance accepts. Learn-phase state changes are
  identical to the native run.
- **Cross-backend equivalence at the full allowance:** all 70 sessions are identical between `native` and `native2` in
  rows (with program hashes), activation sets, logical counters, per-solve records and state fingerprints.
- **Execution split** (recorded-only): Python executions fall from 141.3 M to 16.3 M; native executions rise from
  245.7 M to 370.6 M.

**Conclusion:** both backends are deterministic across process histories and checkpoint restores for all five
contextual-memory arms at 10 reference s, and they are equivalent to each other. `native2` is ready to be frozen for
CTX-2, the C1 repeat and the scaling curve. Exact candidate-level stopping (v7) and the MBX counters (a separate
versioned migration) come next, each re-gated.

## Accounting v7, backend `native2` (branch `claude/native-factorial-fd3a1f` @ `7727ef9`): **PASSED** (2026-12-20)

v7 is an atomic Python/native change: the allowance is checked after every candidate inside enumeration, so a search
stops exactly at the crossing candidate.
- **Machine:** Verda CPU.16V.64G in FIN-02 (AMD EPYC 9654; FIN-01 was sold out of this type); 8 workers; 10
  reference s; dev material; the same design as above. The smoke passed first.
- **Run:** 33 min. A launch in FIN-01 failed earlier with HTTP 503 (no capacity); nothing was created or billed.
- **Agreement:** 30 specs, 70 sessions; 20 cross-condition groups, **0 differing**; 0 errors; 0 over-allowance
  accepts.
- **Overshoot of exhausted solves** (4,299 of 6,220): median 0.00004, p99 0.0008, max 0.003 reference s.
  - Stops are recorded at the crossing charge: `visits_logical` 3,134, `executed` 587, `executions` 547, `generated` 31.
  - None is recorded as `batch`.
- **Capture regression:** the 3 F captures that differed between trunk and a fresh branch by 2 logical visits under v6
  (F6-A-L3-20, F0-A-L2-19, F1-A-L1-08) are identical under v7. That covers program, route, per-solve record, logical
  deltas and contamination, across a fresh process, an other-history process and the same process twice
  (`v7_capture_verify.py`, native2, custodian run).
- **Status:** with the equivalence suites on Verda (Python = native at 0 mismatches under v7, at three commits), v7 is
  validated once those suites pass. It is merged into main only then.

## Accounting v7, backend `native3`, on main after the NATIVE-3 merge (faa9458): **PASSED** (2026-12-20)

`native3` = `native2` plus the NATIVE-3 ports (native fit scan, deduce, concept-graph reach and chain checks, backward
witness scans) and MEM-NATIVE-1 (lazy level views, compact search state). The switch set is identical to `ab.py` /
`profile_stages.py` (confirmed by the native session).
- **Machine:** Verda CPU-TURIN.16V.64G in FIN-03 (AMD EPYC 9655); 8 workers; 10 reference s; dev material; 4
  sessions; all five arms. The smoke passed first.
- **Run:** 15.6 min in total (the full gate's wall time was 784 s, against 33 min for the native2 v7 gate).
- **Agreement:** 20 cross-condition groups, **0 differing**; 0 spec errors, 0 session errors; 0 over-allowance accepts.
- **Results:** `results/gate0-v7n3/`.
- **Status:** v7 is merged into main (8cb096e). Python = native2 = native3 holds on every counter in the 8e1269c
  equivalence suite, and both native2 and native3 pass Gate 0 under v7.
