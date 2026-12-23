# LANG-2b Stage A: concept presentation (2026-12-20; LABELLED DIAGNOSTIC; spent F and development)

**Rule:** `docs/research/lang-2b-prereg.md` (frozen 08db703), §3.1, §4 and §5.1.
**Run:**
- custodian (main session), Verda, from 3e57158 with one harness deviation (below);
- tasks: the CPS-FULL concept-presentation tasks, at 1× (and 4×, diagnostic), from same-family captured states;
- arms: B0 (incumbent), B1 (DECOMPOSE), I1 (body induction, `rei/induce.py`);
- 0 errors and 0 contaminated branches in all 6 arm × material runs;
- accounting v6 in every arm (v7 was not yet merged at the time).

**Gate:** `stage_a_gate.py` (from 1eab9ee) on the custodian's frozen T: |T| = 13 (F 9, development 4; hashes in main
03abc72, `experiments/LANG-2b-custodian/STAGE-A-RUN-NOTES.md`). Output `D:\Repos\rei-build\lang2bA\gate_I1.json`
(counts and digests only), verified here.

## Result: PASSED (accounting v6), by a margin of one concept at 1×; determinism replicate identical

| §5.1 check (I1 at 1×) | value | threshold | result |
|---|---|---|---|
| 1. recovery of T | **4 / 13 = 30.8 %** | ≥ 30 % (and \|T\| ≥ 10) | pass, **by one concept: 3 / 13 would fail** |
| 2. spread | 4 families (1 category) | ≥ 3 families or categories | pass |
| 3. net gain at equal work | +4 vs B0, +4 vs B1 | > 0 against both | pass |
| 4a. losses on the control set C (\|C\| = 21) | 0 | ≤ max(1, 5 %) | pass |
| 4b. wrong visible fits | 3 → 3 | rise ≤ 2 | pass |

- The 4× diagnostic is identical (\|C\| = 25).
- **Per material** (descriptive, not a gate): F 3 / 9, development 1 / 4.
- **All recovered targets fall in one CLASSIFY category:** the spread comes from families, not from construct
  diversity.

**All never-held concepts** (descriptive, from the arm summaries; hidden-valid at 1× / 4×):

| material | B0 | B1 | I1 |
|---|---|---|---|
| F (36) | 1 / 2 | 0 / 2 | **5 / 6** |
| development (19) | 7 / 9 | 8 / 9 | **11 / 11** |

I1 at 1× beats B0 at 4× on both materials. Construction, not compute, recovers these concepts.

## Integrity (§6): status

| check | status |
|---|---|
| switch-off identity | **passed** (development FIXED smoke, pre-hook vs hook-off: 33 rows identical; 5789b3c) |
| determinism replicate (I1, fresh processes) | **passed: IDENTICAL.** F 48 concepts and development 24, 0 differ in any deterministic field (fit, hidden validity, charged units, contamination, route, per allowance). Identical archive (3e57158 + the unittest line), different Verda machine (Turin), I1 only, 1× and 4×. Re-checked here with `compare_runs.py` on the copied outputs. A first replicate attempt did not start (shell-quoting error in the launch command, no arm ran); relaunched via a script file |
| checkpoint restore | Stage A branches start from restored captured states by construction. The trajectory-level restore check comes with Stage B (the cascade restores each session from the previous checkpoint and records `restore_ok`) |
| accounting | all arms v6, charged; I1's synthesis charged as an enumerator |
| contamination | 0 in every run |

**Stage A is PASSED** (prereg §5.1 gate, with §6 integrity: switch-off identity, determinism replicate, accounting,
contamination). It ran under accounting v6, the version current then. Stage B runs under v7 (§6: "v7 when landed").

## Deviations (recorded)

1. **Harness (Stage A run).** The first launch stopped at the check gate: `python3 -I -m unittest` cannot import `tests` on Linux,
   because `-I` drops the working directory from the path. The relaunch changed that one line (no `-I`); the branch
   script matches (1eab9ee). No arm ran in the first attempt.
2. **T_DEV classification.** One classifier run on the development concepts, not two plus a tiebreak. T depends only
   on CLASSIFY-V verification; the labels feed only the optional category file.
3. **Replicate launch.** The first replicate attempt failed to start (a shell-quoting error); it was relaunched
   unchanged via a script file.

## Reading

- **I1 constructs concepts that neither the incumbent nor the strongest fixed schedule reaches at equal work, without
  losing any concept they reach.** The margin on the preregistered recovery threshold is a single concept, and the
  recovered targets share one category. This is a narrow pass. It does not establish a general construction ability.
- **The preregistered main question is still open:** does better construction produce reusable knowledge that
  improves later solving? Stage B (trajectories) answers it.
