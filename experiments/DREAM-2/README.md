# DREAM-2 (COMPASS-1 D): targeted autonomous study (2026-12-21)

**Status:** built and smoked locally; preregistered (`PREREG.md`, e0c3a05, frozen before any number). The Verda run
(`verda_dream2.sh`) is ready; the main session launches it.

## Pipeline

| step | file | what |
|---|---|---|
| skills | `rei/dream2.py: skills`, `pipeline.py skills` | REI's own: TEACH v1's 64 entries and 621 memories; 584 memories are underused (no entry reproduces them) |
| exercises | `rei/dream2.py: exercises`, `pipeline.py exercises` | L1 replay (entries + underused, fresh inputs); L2 q o p and splices; L3 NEURO-C2 operators over skills. Later levels add what earlier levels acquired (verified reconstructions, MH2 alternatives). Executed for labels (8 visible + 12 hidden, generated). DREAM-1 rejection rules; dedup by behavior across levels; TEACH's dev-visible exclusion |
| study | `study.py` | the current main default (single-shot, TEACH v1, MH2V) reconstructs each exercise at work 10 s in its own exam(); outcome fast / slow / failed (hidden cases are the exercise's own); MH2 alternatives (`rei._multihyp_last`) kept when valid in the base language; time-boxed per level; resumable |
| traces | `rei/dream2.py: trace_of, nc2_task`, `pipeline.py traces`, `nc2_source.py` | slow and failed exercises -> NEURO-C2 `(task, trace)` (operator applications bottom-up, argument kinds checked); `nc2_source.collect_from` runs NEURO-C2's on-policy beam collection over them (missed actions = ground-truth tuples absent from the beam) |
| distill | `rei/dream2.py: distill_v2`, `pipeline.py distill` | teach_store_v2: v1's 64 entries kept, plus at most 32 new (recurrence-ranked subtrees of reconstructions, missed exercises' generating programs and MH2 alternatives; behaviorally distinct from v1; at most 8 per top-level operator), with provenance (parent v1 sha) |
| eval | `bench_mode.py` (BASE = default arm; D2 = `-noTEACH` + `--taught v2`), `experiments/TEACH/lifelong.py --default` | single-shot work 10 s dev592 / dev83 / SM55 + wall 10 s dev83; lifelong 8 dev592 streams |
| verdict | `verdict.py` | PREREG section 5, applied mechanically |

## Local smoke (laptop, one worker; plumbing only, selects nothing)

- **Exercises:** about 1 s per level for 30 exercises; 1 L3 candidate excluded for matching a dev visible output. Every
  L2 / L3 exercise has a NEURO-C2 trace.
- **Study:** 6 exercises per level at 2 s: L1 1 fast, 3 slow, 2 failed; L2 0 / 1 / 5; L3 1 / 0 / 5.
- **Traces:** 12 NEURO-C2 tasks. With NEURO-C2 mounted read-only from claude/neuro-c2: the operator tables agree, and
  on-policy collection gives 64 decisions, 46 of them missed actions.
- **Distill:** v2 = 64 v1 + 32 new entries, 634 memories.
- **Evaluation and verdict** on 6 tasks per set: BASE and D2 complete. D2 offers v2 entries (96 entries; the gate costs
  about 1.5 times v1's executions, charged). The verdict is "not met" on a tie, as written.
- **Unit gate** (test_dream2, test_teach, test_replay, test_profiles, test_import_order): 34 OK (1 skipped: the
  NEURO-C2 table check, which needs that branch) on Windows and on Linux (WSL).

## Verda

- Run `SMOKE=1 bash experiments/DREAM-2/verda_dream2.sh` first (about 10-15 min), then the full run.
- Machine: CPU-TURIN.32V.128G, 16 workers.
- Full run: about 1 h 45 min, at most about 2 h 15 min:
  - the study is boxed at 15 + 25 + 25 min (400 / 1,500 / 1,500 exercises; about 35 min if the levels finish early);
  - the evaluation takes about 30-40 min.
- Launcher deadline: at least 2 h 30 min.
- `RESUME=1` reuses the levels already studied and reruns traces, distillation, evaluation and the verdict.
- `rei.neuro_c2` is not on main, so the run exports `nc2_tasks.jsonl`. NEURO-C2 collects the samples with
  `nc2_source.collect_from` (or its trainer reads `nc2_source.tasks`).
