# LIB-BOUND confirmation on the current main default

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Branch:** `claude/libbound-confirm`, from main b3c76dc.
**Script:** `verda_lbconfirm.sh`, with `verdict_confirm.py`.

## Why

In P6's Verda run (`experiments/VOCAB-P6/RESULT.md` on `claude/vocab-p6`), LIB-BOUND scored lifelong 1324 hidden-valid
/ 65 wrong fits, against BASE 1240 / 86, over 8 dev592 streams:
- every family is up;
- exams are +30 in total;
- one stream has exams −2.

That run used the e1d975a default. This confirms the result on the current default (b3c76dc: COVER-4, MH2V and TEACH's
taught store), with the determinism replicate LIB-1 requires, and checks single shot for interference.

## Arms

**Lifelong** (`cascade.py`): 8 dev592 streams (S0-S3 × 8 orders), 8 sessions, work 10 s, native3.

| arm | configuration |
|---|---|
| BASE | the default |
| LB | `--lib-bound`, `libbound.Config()`: caps 8 procedures / 4 abstractions, probation, demotion without deletion, incumbent reserve 0.4 |
| LB_rep | LB again (determinism replicate) |

**Single shot** (`bench_mode.py`): arm NEW+ALL+M2r+W2 (the default), work 10 s, on dev592, dev83 and SM55.

| arm | configuration |
|---|---|
| BASE | the default |
| LB | `REI_LIB_BOUND=1` |

LIB-BOUND acts only on the CTX (lifelong) solve path, so single-shot rows are expected to be unchanged. The single-shot
arm verifies that rather than assuming it.

`REI_LIB_BOUND=1` (new in `rei/solver.py`) sets `rei.context.LIB_BOUND` in every process. It is never set under the
legacy switch, and `bench_mode` records it in `config.json`.

## Frozen rule (LB vs BASE)

These rules come from LIB-1 (`PLAN.md`), unchanged. Exams = cold + eval L3 + controls (hidden-valid).

**Adopt-safe:**
- exams ≥ BASE in total;
- no stream more than 1 exam below;
- controls not lower by more than 1 per stream;
- determinism replicate identical. Every solve row of LB and LB_rep must agree on task, phase, fit, hidden validity,
  program hash and work units.

**Improvement:** adopt-safe, and exams ≥ BASE + 3.

**Interference control:**
- median operators offered per learning solve lower under LB;
- learning hidden-valid not lower by more than 2 per stream.

**Added for this confirmation:**
- lifelong wrong fits not higher in total;
- single-shot hidden-valid not lower on dev592, dev83 or SM55;
- single-shot wrong fits not higher in total;
- unit gate passes.

**ADOPT** (LIB-BOUND joins the lifelong default) only if improvement, interference control and every added condition
hold. Otherwise **KEEP OFF**.

Check of `verdict_confirm.py` on P6's lifelong rows (e1d975a default; the replicate is stood in by a copy, and there are
no single-shot rows):
- it reproduces 379 → 409 exams and 86 → 65 wrong fits;
- the median operators offered falls from 11 to 10;
- it fails "no stream more than 1 exam below" (ZYXW: 51 → 49), as reported in P6's record.

## Coordination with VOCAB-P7 (running on Verda from 794fbdb)

Both mechanisms bound the lifelong vocabulary. On the code as it stands, P7 wins when both are set:
`Rei._solve_ctx` calls `vocab.solve_ctx` before it checks `LIB_BOUND`, so they never run together.

If both pass their frozen rules, nothing is merged until a combined configuration is confirmed. That configuration would
be built on a branch merging `claude/vocab-p7` and this branch:
- LIB-BOUND's selection (abstraction caps, procedure caps over activated memories, probation, demotion) applies inside
  P6/P7's home-only phase;
- P7's fallback phase stays as it is.

It would run on the same 8 streams plus the single-shot sets, with the same rule against the then-current default.
