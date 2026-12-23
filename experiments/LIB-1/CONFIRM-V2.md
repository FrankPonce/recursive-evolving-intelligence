# LIB-BOUND v2: one phase when the bound cut nothing

**Status:** plan, with the rule frozen before any result (2026-12-21). Development material only.
**Approved:** one iteration, by the main session.
**Branch:** `claude/libbound-v2`, from main 1e3e9e7.
**Script:** `verda_lbv2.sh`, with `verdict_confirm.py` (unchanged).

## Why

The v1 confirmation (`RESULT-CONFIRM.md` on `claude/libbound-confirm`) passed every condition except "no stream more than
1 exam below": ZYXW went 51 → 49. The rows showed two causes:
1. learning-history divergence;
2. `libbound.solve` always splitting the allowance (60 % bounded phase, 40 % reserve), even when the bound removed
   nothing.

Because of the second cause, late solves found after 6 s, and deduce solves needing more than 60 % of deduce's share,
could not be reached. Across all streams, 17 of the 29 lost exams were BASE solves after 6 s.

## The change (only this)

`rei/libbound.py`, `Config.version = 2` (the default). `version=1` reproduces v1.

When `cut_nothing(...)` holds, the solve is ONE phase with the whole allowance, using the bounded selection; no reserve
phase follows. `cut_nothing` holds when the bounded selection already contains:
- every context vocabulary entry; and
- every memory of the default activation.

Otherwise the solve keeps v1's split. P6's lifelong path (`vocab.solve_ctx`) works the same way. Nothing else changes:
caps, probation, demotion, ranking and the reserve fraction stay as they were.

Unit tests (`tests/test_libbound.py` `TestV2Split`):
- nothing cut gives one `_solve` call with the full allowance (phase recorded as `single`);
- something cut still gives the 60 / 40 split;
- `version=1` always splits;
- `cut_nothing` follows its definition.

## Arms (as `CONFIRM.md`)

**Lifelong** (`cascade.py`): 8 dev592 streams (S0-S3 × 8 orders), 8 sessions, work 10 s, native3.

| arm | configuration |
|---|---|
| BASE | the main 1e3e9e7 default |
| LB | `--lib-bound`, v2 |
| LB_rep | LB again (determinism replicate) |

**Single shot:** arm NEW+ALL+M2r+W2, work 10 s, BASE vs `REI_LIB_BOUND=1`, on dev592, dev83 and SM55.

## Frozen rule (LB v2 vs BASE; the conditions of `CONFIRM.md`, unchanged)

**LIB-1 adopt-safe:**
- exams ≥ BASE in total;
- no stream more than 1 exam below;
- controls not lower by more than 1 per stream;
- determinism replicate identical, solve by solve.

**Improvement:** exams ≥ BASE + 3.

**Interference control:**
- median operators offered per learning solve lower;
- learning hidden-valid not lower by more than 2 per stream.

**Added conditions:**
- lifelong wrong fits not higher;
- single-shot hidden-valid not lower on any set;
- single-shot wrong fits not higher;
- unit gate passes.

**ADOPT** (LIB-BOUND v2 joins the lifelong default) only if all of these hold. Otherwise **KEEP OFF**. No further
iteration.

**A caveat on the median-offered condition:** `offered` is the operators of the solve's last phase. v2 runs more solves as
one bounded phase, so its offered counts are those of the bounded selection, which is the quantity the condition is meant
to measure.
