# MBX-A0 / MBX-S0 diagnostics: run plan (2026-12-20)

**These are labelled diagnostics, not confirmatory.** Material: spent CTX-1b F0-F7 and development S0-S3. Designs:
`docs/research/mbx-ii-proposal.md` §5 and §0, `docs/research/mbx-s0-strategy-headroom.md`,
`docs/research/mbx-harness-and-counter-requirements.md`. Harness: `rei/intervene.py`; every capture is verified
before use.

**Who runs what.** The main session is the custodian of the spent F material and runs the F jobs, and holds Verda.
The MBX session wrote `run.py` and `analyze.py` and smoke-tested them on development material only.

## Backend and provenance

- **Backend:** native2, the Gate 0 configuration:
  - `BIDIR_ENUMERATOR = NativeEnumerator`, `NATIVE_EXEC`, `MEMO_CONCEPTS`;
  - `REIBEST_NATIVE = True`, `native_exec.EXTENDED_HIGHER = True`;
  - all set after `import rei.native_exec` and before `warm_process`.

  Rebuild `rei_native` on the machine first.
- **Reconstruction:** *corrected*. The trunk is a fresh LOCAL+MEM+ACT trajectory from session 0 under accounting v6.
  CTX-1b's historical checkpoints are not used, so states from different accounting versions are never mixed.
- **Recorded per run** in `trunk_config.json`: accounting version, rates version, commit, tree-dirty flag, rates,
  streams.

## Steps

1. **Smoke in the target environment.** Minutes; check halfway.

   ```
   py -3.12 -I run.py OUT_SMOKE trunk --io <F io dir> --sets F --streams F0-F3:XYZW --smoke --backend native2
   py -3.12 -I run.py OUT_SMOKE select
   py -3.12 -I run.py OUT_SMOKE a0 --workers 8 --limit 4
   py -3.12 -I run.py OUT_SMOKE s0 --workers 8 --limit 4
   py -3.12 -I analyze.py OUT_SMOKE
   ```

   Pass: every capture verified, every S0 equivalence gate passed, 0 contaminated branches, 0 errors.
2. **F trunk:** `trunk --sets F --streams F0-F3:XYZW,F4-F7:XYZW --secs 10` (2 streams; each family appears once as A
   and once as B). Then `select`.
3. **A0:** `a0 --workers 8`. About 240 sampled F tasks: per family, cold 8, eval L3 12 (6 returning, 6 new),
   controls 4, learning L1-L2 6. Only binding tasks (shortlist > 4) run branches.
4. **S0 (static):** `s0 --workers 8`. About 240 tasks: per family, L0 6, L1 6, L2 6, cold 4, L3 5, controls 3.
5. **Development:** the same on `--sets DEV --streams S0-S3:XYZW`, in a separate OUT, with half the targets.
6. `analyze.py OUT > OUT/analysis.md`.

## Expected compute (estimates; the smoke measures the real numbers)

| step | allowance units | CPU hours (F) |
|---|---|---|
| trunk, 2 streams × 8 sessions | 1 per task | ≈ 2-3 |
| A0, ≈ 240 tasks | ≤ 41 per binding task + verify | ≤ 27 (typically less) |
| S0 static, ≈ 240 tasks | 12 per task (6 schedules, FIXED×4 = 4, equivalence 1, verify 1) | ≈ 8 |
| development | about half of the above | ≈ 18 |

At 8 workers on one CPU.16V.64G, that is about 7 h of wall time, or about 3.5 h on two machines of the same type and
CPU model. Roughly $1-2.

## Content rule

- Captures (`caps/*.pkl.gz`) contain the visible and hidden cases. They stay on custodian storage, never in git.
- `captures.jsonl`, `sample.json`, `a0.jsonl` and `s0.jsonl` hold ids, hashes, outcomes, work records and numeric
  feature vectors. `--keep-programs` adds REI's own programs; use it for development material only.
- Only `analysis.md` and aggregates are proposed for git.

## Not in this run

- **The S0 cascade** (FIXED / ORACLE ≤ 6× / FIXED-6× trajectories) needs a trunk-level orchestrator. It follows the
  static results.
- **Analyst-side acquisition and expressibility classification** of 'unknown' A0 tasks uses reference programs (spent
  and development material only) and is a separate analyst step.

## Local smoke (development, 0.3 s, 3 sessions; 2026-12-20)

12 captures. A0: 9 sampled, 9/9 verified, 5 binding, 0 contaminated. S0: 12 sampled, 12/12 verified, 12/12
equivalence gate, 0 contaminated. 0 errors.

## Additions after Astra's review of 7c16e43 (2026-12-20)

**Analysis refinements** (`analyze.py`; analysis only, the executed interventions are unchanged):
- sampling weights per trunk-solved / trunk-unsolved stratum;
- binding counts with exact-fit recall excluded;
- ACT's own fourth memory at delta 0 in feature ranking, with override costs;
- stream-held-out splits;
- the overlap between schedule-recovered and FIXED×4-recovered tasks;
- changed work, changed program, participation and hidden validity kept apart.

**S0 cascade** (`cascade.py`). Four arms, each a full LOCAL+MEM+ACT trajectory from session 0 on native2:

| arm | learning tasks |
|---|---|
| FIXED | ordinary learning |
| ORACLE | the frozen schedules tried as private branches in a warmed helper process, in the fixed order, until one is visibly fit; the chosen schedule is then re-run as the ordinary solve. Up to 6× the computation |
| FIXED6 | nominal 6× allowance |
| FIXEDM | per-task allowance equal to ORACLE's realized branch spend on the same task (at least 1×); needs ORACLE's log (`--match`) |

- Exams use the ordinary FIXED solver in every arm.
- Recorded per solve: learning-phase solves, wrong generalizations, acquired library entries and memories, recursive
  abstraction depth, exam solves reusing earlier-acquired concepts, realized units (ORACLE including branch spend),
  ORACLE's choices, contamination and rerun reproduction.
- Local development smoke (0.3 s, 3 sessions): all four arms ran; 0 contaminated; 0 rerun mismatches.
- **Fix during the smoke:** branching inside the trunk failed, because `intervene.branch` enters `language()` and the
  trunk is already inside it. Branches now run in a separate warmed process, the same isolation that A0 and Gate 0's
  fresh-process verification already use.
- **Commands:**

  ```
  py -3.12 -I cascade.py OUT run --arms FIXED,ORACLE,FIXED6 --io IO --sets DEV|F --streams S[,S] --secs 10
  py -3.12 -I cascade.py OUT run --arms FIXEDM --match OUT --io IO --sets DEV|F --streams S[,S] --secs 10
  py -3.12 -I cascade.py OUT analyze
  ```

- **Estimate:** about 15 trunk-equivalents per stream (FIXED 1, ORACLE ≈ 5, FIXED6 ≈ 4, FIXEDM ≈ 5). Development
  (1 stream) ≈ 10 CPU-h; F (2 streams) ≈ 20 CPU-h.

**Analyst-side unknown-failure diagnostic** (`analyst.py`). **Custodian only**: it reads the authors' concepts and task
code.
- **Interventions** on every binding A0 task that ACT left unsolved, at the captured state:
  - R16: ACT at 16×;
  - K_TASK: the task's own ground-truth concepts as extra activated operators;
  - K_ALL: all of the family's concepts;
  - K_TASK at 4× and at 16×.
- **Labels:** incorrect generalization; the A0 classes; insufficient search reach; missing acquired knowledge;
  insufficient compositional search; representational limitation (non-chain reference shape); inadequate abstraction
  or parameterization (non-unary concept use); genuinely unknown.
- **Hidden validity** for knowledge interventions is judged inside the operator scope.
- **Mechanics verified without reference material:**
  - a fake family ran end to end;
  - a positive control on a captured state, where a synthetic task is unsolved without knowledge, solved and
    hidden-valid with the right injected concept, and unsolved with a wrong one; 0 contaminated.
- **Command:** `py -3.12 -I analyst.py A0_OUT --families FAMILY_JSON_DIR --workers 8`.
- **Estimate:** about 38 allowance units per task. Development (≈ 50 tasks) ≈ 5 CPU-h; F scales with its unknown
  count.

## Corrections after Astra's review of 0d0f27d (2026-12-20)

**Cascade** (`cascade.py`)
- **Matching:** FIXEDM's per-task multiplier is ORACLE's COMPLETE expenditure (private branches + the selected
  schedule's rerun). ORACLE can spend up to 7 ordinary allowances per learning task, so the nominal arm is now FIXED7.
  FIXEDM is a matched-*allowance* control: its realized work is reported beside its allowance, and readings are
  qualified.
- **Recorded:**
  - private branch units, rerun units, total logical units;
  - effective allowance and effective overshoot (the runner's per-solve record keeps the nominal allowance for extended
    solves; this log is authoritative);
  - CPU and wall seconds of the solve, of the helper branches, and of capture/orchestration overhead;
  - per-session consolidation calls, CPU and wall.
- **Integrity:**
  - exact coverage of expected sessions and learning tasks;
  - solver log joined to runner rows by task id AND phase, aborting on any mismatch;
  - rerun compared with its branch on program, route and charged units;
  - the all-branches-fail case recorded.

  **Fix:** an exhausted rerun had dropped ORACLE's record (`WorkExhausted` propagated first). It is now written before
  the rerun and completed in a `finally`.
- **Reuse** of earlier-session knowledge, split into direct library calls, transitive library dependencies and
  procedural memories, and into successful (hidden-valid) vs unsuccessful (visible fit, hidden wrong). Tables per arm,
  per stream and per family.
- **Dev smoke** (0.3 s, 3 sessions):
  - coverage 18/18 learning solves in every arm;
  - ORACLE realized 23 (branch 20 + rerun 3); FIXEDM realized 23 within an allowance of 25;
  - 11 all-branches-fail recorded;
  - 0 contaminated; 0 rerun mismatches (7 chosen reruns reproduced program, route and units).

**Analyst** (`analyst.py`; custodian only)
- **Labels:** evidence-based, with every flag kept. Flags: knowledge access (K_TASK at 1×, or K_ALL only, flagged
  separately), search reach, combined, A0 selection, expressibility demonstrated, unresolved, wrong generalization.
  Primary labels: as Astra listed. Reference shape and non-unary use are explanatory features only. 'Expressibility
  limitation established' needs an analyst's proof and is never assigned automatically.
- **Coverage levels:** present, probe-supported (independent probes with reference outputs), executable, searchable,
  selected, used. All are finite behavioral matching, not semantic equivalence.
- **Operator identity:** injected operator names are a digest of (family, label, definition).
- **Hidden judging:** inside the operator scope, but uncharged (meter counters and limit restored around the check).
  When the main session moves hidden evaluation in `intervene.branch` outside the allowance but inside the patch
  scope, analyst.py will switch to it.

**Regression** (`analyst_check.py`; fake families only): PASSED.
- distinct identities for two families' `c1`;
- A, B, A in one warmed worker identical to isolated processes (fit, hidden, units, acceptance, program);
- at an allowance equal to the solve's own charged units, hidden judging changes neither acceptance, units nor
  program.
