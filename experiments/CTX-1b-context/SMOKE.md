# CTX-1b runner: local smoke (2026-12-19)

- **Material:** development material only: the tuned-on CTX-1 sessions S0A-S3B (`D:\automata-eval\ab1\dev9\io`).
  The sealed CTX-1b material was not opened, listed or read.
- **Machine:** the owner's laptop (Windows, no CPU affinity, so workers ran unpinned). This is a smoke of the code
  paths only. Per the methodology, timings and flags from this laptop mean nothing.
- **Outputs:** written to the temp directory, outside the repository. This file reports counts only, no task content.

## What was run

| # | command (from `experiments/CTX-1b-context`, Python 3.12, `-I`) | purpose |
|---|---|---|
| 1 | `test_run.py units` | pure logic: streams, shard partition, wave order, flags, rerun planning, forced flags, block SE |
| 2 | `test_run.py ckpt D:\automata-eval\ab1\dev9\io` | checkpoint round trip across processes |
| 3 | `run.py OUT --dev-streams D:\automata-eval\ab1\dev9\io --smoke --reps 2 --workers 4` | full smoke: 5 arms × 2 dev streams × 2 replicates × 8 sessions |
| 4 | `test_run.py check OUT` | integrity checks on the merged run |
| 5 | `run.py OUT2 ... --max-sessions 2 --shard 0/2` and `--shard 1/2` (concurrently, 2 workers each), then `run.py OUT2 --merge`, then `test_run.py check OUT2` | sharding and merge |
| 6 | `run.py OUT --rerun-flagged --extra-flags F.json --only-forced`, then `test_run.py rerun OUT` | rerun logic with two simulated flags |
| 7 | same command as 5 again; `run.py OUT2 --merge --exclude-ids X.json` (3 synthetic dev task ids) | resume, and the sensitivity path |

The `--smoke` setting is 2 tasks per level, 1 s per task and a 3,000-candidate probe. The two dev streams follow the
CTX-1b pattern over {S0-S3} in orders XYZW and WZYX.

## Outcomes

1. **Units:** all passed.
   - Every stream has 4 returning sessions, 3 new sessions and a first session.
   - Every family appears in 2 streams.
   - For n = 1, 2, 4 and 8, every shard holds every arm equally. For n = 2 and 4, the two replicates of a stream go
     to different shards.
2. **Checkpoint round trip:** passed. One process ran a dev session in LOCAL+MEM+ACT and saved the checkpoint. A
   fresh process restored it.
   - Fingerprint equal to the saved one, and to the original process: yes / yes.
   - Recall, ranking, activation set and working vocabulary for every task of the next (returning) session: identical.
   - The original's learning was replayed on the restored REI (same programs, same order, same consolidations).
     Procedural store, vocabulary/library, other solver state and other engine state were equal. Witness statistics
     differed, which is expected: learning-phase solves update them and a replay does not solve. After installing the
     original's end-of-session witness statistics, the full fingerprint was equal.
   - The same session rerun from the checkpoint gave 16 of 16 rows identical. This is informational only: budgets are
     wall-clock, so exact row equality is not guaranteed in general.
3. **Full smoke:** 160 of 160 sessions, 0 missing, in about 22 min (1,338 s of waves).
   - Exam tasks: 1,120, with **0 state changes** in each of the 5 fingerprint components.
   - **0 restore fingerprint mismatches.**
   - Trajectories consistent: every chain session restored the current previous session.
   - **0 lockstep violations:** no wave started before the previous one ended.
   - 0 task errors and 0 soft errors.
   - Every wave queue was blocked by (stream, rep) unit, with all 5 arms in each block.
   - Worker utilization under lockstep: 90 % with 4 workers and 20 sessions per wave. Restore, probes and checkpoints
     took 4 % of the task time.
   - Checkpoints total 34 MB.
   - ACT vs RAND activated sets differed on 348 of 412 tasks.
   - Flags: 129 of 160 sessions (probe deviation from the run's own median, and some CPU/wall < 0.9). This is expected
     on this laptop with a 3,000-candidate probe and no calibration threshold. It is not a result.
4. **Shards and merge:** 2 shards of 10 jobs each, with every arm twice per shard, run concurrently.
   - The merge found 40 of 40 sessions, 0 missing.
   - All integrity checks passed. Utilization was 98-99 % (10 sessions per wave on 2 workers).
5. **Rerun with simulated flags:**
   - Flag at LOCAL+MEM+ACT, stream XYZW, rep 0, session 3: sessions 3-7 were rerun. The first restored the session-2
     checkpoint of run 0; each later one restored the rerun's own previous session.
   - Flag at FRESH, stream WZYX, rep 1, session 2: only session 2 was rerun, from a new REI.
   - The 6 original records were kept (superseded) and earlier sessions were untouched.
   - The merged trajectory is consistent and every check still passes.
6. **Resume and sensitivity:**
   - Re-invoking a finished shard skipped all 20 recorded sessions.
   - The exclusion list (3 ids) matched 3 distinct (session, task) pairs, which is 30 rows across arms and phases.
   - The sensitivity block appears for every contrast.

## Observation for the plan (not a runner issue)

At 1 s per task, unsolved tasks used a median of about 3.7 s of wall time in FRESH, LOCAL and LOCAL+MEM, but about
1.7 s in LOCAL+MEM+ACT and LOCAL+MEM+RAND. Task CPU over the run was about 1,000 s per arm against about 650 s.

A stage-timing diagnostic on two smoke checkpoints showed the cause:
- In the non-activation arms, REI-best overshoots the small remainder it is given.
- With activated memories, bidir takes more of the budget and REI-best gets almost none.

CARRY-1 shows the same kind of overshoot: median 2.3 s at 1 s per task, 11.3 s at 10 s. Realized compute therefore
differs between arms. The runner records it per task (CPU, wall, candidates, backward operations), and the summary
reports it per arm. Check it in the Verda smoke at 10 s before the freeze.
