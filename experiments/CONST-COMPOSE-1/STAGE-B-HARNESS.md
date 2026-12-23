# CONST-1 Stage B harness (2026-12-20)

Stage A passed for A, B, C and the combination (`RESULT-CONST-1.md`). Per const-1-proposal §6.III, the passing
mechanisms go to Stage B: CTX trajectories judged by LANG-2b §5.2's rules. The main session decided the arms: FIXED,
B1, K-A, K-SB, K-SC, K-SABC, plus B1+K-SABC as a reported interaction. K-SB is kept, with its wrong-fit caveat
(Stage A) reported in the write-up.

## What changed (branch merged with MBX's `claude/mbx-ii-proposal` at 17ad059, and main at v7)

- **`experiments/MBX-A0-S0-diagnostics/cascade.py`** (MBX's runner), additive only:
  - A `KARMS` table (K-A, K-SB, K-SC, K-SABC, B1+K-SABC) added to `ARMS` and `WHOLE`.
  - For a K arm, `const1.installed(...)` is entered for the whole trajectory, and B1+K-SABC also patches the DECOMPOSE
    schedule on every solve.
  - Per-solve provenance: `const1`, `const_found`, `const_params`, `const_sizes`, and `reuse_const` (later reuse of
    memories or library entries derived from CONST-stage programs).
  - Per-session provenance: `const_learn` (expanded / skipped), `library_rejects` (MBX's recorded-only
    `LIBRARY_REJECT_HOOK`, K arms only) and `lib_const_new`.
  - No existing arm's code path changes.
- **`experiments/MBX-A0-S0-diagnostics/run.py`:** a `python` backend in `setup`, matching CTX-1b's Python branch.
  `native` and `native2` are unchanged.
- **`experiments/CONST-COMPOSE-1/stage_b_gate_const.py`:** LANG-2b's own `stage_b_gate.gate` (unchanged), with CONST
  provenance mapped onto its "induced" fields, plus CONST counts.
- **`experiments/CONST-COMPOSE-1/verda_const1_stageB.sh`** (LF): modes smoke | dev | F | gate.

## Proof that FIXED is unchanged by the edit

FIXED ran on the same dev stream (S0-S3:XYZW, dev9 io) with the Python backend, before and after the `cascade.py`
edit. Every field was compared except real time (`wall_s`, `cpu_s`, consolidation seconds): routes, fits, hidden
validity, program hashes, units, allowances, overshoot, reuse, library, memories, session records and key order.

| run | rows | solves | differing rows |
|---|---|---|---|
| smoke (`--smoke`, 3 sessions, 0.3 s) | 33 | 30 | **0** |
| 2 full sessions (74 tasks each), 1 s | 150 | 148 | **0** |

## K-arm smoke (same stream, `--smoke`, 3 sessions, Python)

- K-SABC and B1+K-SABC: 30 solves each, 7 const1-route solves, all 7 hidden-valid. B1+K-SABC's solves carry the
  DECOMPOSE schedule.
- 4 programs stored in expanded form, 0 skipped; 4 library entries derived from CONST programs; library rejections
  recorded.
- `stage_b_gate_const.py` and `cascade.py analyze` run on these outputs. The gate wiring was tested with FIXED standing
  in for B1.

## Backend

The CONST-1 preregistration fixes no backend for Stage B: Stage A used the Python reference, and §6.III says only "CTX
trajectories, LANG-2b §5.2's rules". Per the main session:
- use native2 (as LANG-2b Stage B) once the native session confirms that zero-arity literal operators `c_<n>` take the
  Python fallback cleanly under native2;
- otherwise use python for all arms.

The script takes the backend as an explicit argument and always builds the native module, because `tests.test_v7`
needs it.
