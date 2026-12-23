# ONE-MEM stage 2: the spent F streams (plan and rule, frozen before it runs)

**Why.** The ONE-MEM rerun went forward under its frozen rule (`RESULT-RERUN.md`: net +173 against ONE, 8 of 8 streams,
50 distinct tasks better and 19 worse, p = 0.000122). That evidence comes from the 8 dev592 streams where the gap was
found and that suggested the mechanism. `PLAN.md` fixed stage 2 then: the **spent** F0–F7 streams, never used in
ONE-REI-2 or ONE-MEM. They are **spent, not held out**: CTX-1b used them when they were sealed, and LANG-2b and CONST-1
Stage B used them later. **No default changes before stage 2**, as frozen.

**Material and custody.** CTX-1b's F sets, as LANG-2b and CONST-1 Stage B ran them: **2 streams × 8 sessions**,
F0-F3:XYZW and F4-F7:XYZW, pattern XA YA ZA XB WA YB ZB WB. The custodian (MBX) stages the 16 io files. The developer
has never opened them and does not open them; the runner reads them only inside the job. Only aggregates leave the
job (`verdict.json`), with no task text or programs.

**Arms** (on the same tree, the frozen commit):
- **ONE:** the lifelong default, switch off.
- **ONE-MEM:** `rei.onerei.MEMORY` on, exactly as in the rerun (38267b6), the overshoot fix included.
- `stage2_run.py` is `run.py` with one line changed: `make_streams(io, DEFAULT_SETS, ...)`, the F sets, instead of
  `DEV_SETS`.
- A determinism rerun of ONE-MEM on F0-F3:XYZW.

**Rule** (`PLAN.md`'s, unchanged; `stage2_verdict.py` runs `verdict.py` with 2 streams expected):
- score = extra right − 2 × extra wrong, ONE-MEM against ONE, over all rows of the 2 streams;
- **STAGE 2 PASSES** if the net is above 0 **and** a one-sided paired sign test over the distinct tasks whose net is
  not 0 gives p < 0.05 (one candidate). The two streams cover different families, so no task repeats: each changed task
  is one item;
- **PROMISING** if the net is above 0 and p ≥ 0.05;
- **NOT CONFIRMED** if the net is not above 0.
- **Stated next to the verdict:** the score without exact recall, and every set (phase × level) whose net is negative.
- **Target readings,** net with no cutoff: eval L3, learn L2, cold L3. The stream sign test (2 streams) carries
  almost no information and is reported only.

**Gates (no verdict if one fails):**
- unit tests as in the rerun: test_native_run, test_seq_limits, test_to_python and test_work each alone, then every
  module in its own process (`NATIVE-LOOKUP/suite.py`, `unit_gate_modules.py`; a module that ran 0 tests counts as
  failed). The job stops on failure;
- both streams and all sessions present, with the same solves in both arms;
- no errors;
- determinism;
- charged work: no solve above its allowance + 0.05 s, recall included.

**Power** (stated before the run; from the rerun's rows, `RESULT-RERUN.md`):
- Stage 2 has a quarter of the streams. Since no task repeats between the two F streams, the right proxy is any two
  dev streams treated as independent, with (stream, task) as the item.
- **At the dev effect size, all 28 pairs of the 8 dev streams reach p < 0.05** (p from below 0.0001 to 0.011; 44 to
  72 changed items, 33–56 better). So if the effect carries over at its dev size, stage 2 almost surely passes.
- **The F families are new to the mechanism, and the effect may be smaller.** With about 30 changed items, a one-sided
  sign test at p < 0.05 has power 0.89 if 75 % of changed items improve (dev: about 72 %), 0.73 at 70 %, 0.51 at 65 %
  and 0.29 at 60 %.
- So a smaller true gain, say 60–65 % of changed tasks better, has an even or worse chance of being called PROMISING
  instead of passing. PROMISING here means "collect more items", not a failure.

**What a pass allows.** ONE+MEMORY becomes a candidate for the lifelong default: the switch flip with its identity
checks, recorded as an owner decision. A non-pass changes nothing; the dev result stays development evidence.

**Job** (`verda_stage2.sh`, SMOKE=1 first; LF; `bash -n` passed):
- the native build;
- the unit tests (the job stops on failure);
- then 5 processes: ONE-MEM and ONE on the 2 streams, and the determinism rerun;
- then the verdict.

**Staging:**
- the archive of the frozen commit;
- `FIO=<folder with F0A-io.json … F7B-io.json>`, 16 files, staged by MBX: F0A, F0B, F1A, F1B, … F7A, F7B, each
  `<family><session>-io.json` in the format of the dev io files;
- output in `results/one-mem-stage2/` (`runs/`, `one/`, `det/`, `verdict.json`, `verdict.md`, unit logs).

**Expected time:** 8 vCPU: the unit tests about 35–50 minutes, then the arms about 45–60 minutes (one 8-session stream
per process), so about 1.5–2 hours. 16 vCPU: about 1.25 hours.

**Checked before the freeze:**
- `stage2_run.py`, `stage2_verdict.py` and the script logic, on a stand-in made of dev592 files renamed F0A–F7B (no
  F data was read): Python backend, smoke tasks, 2 sessions, every gate true, streams named F0-F3_XYZW and F4-F7_XYZW;
- `tests/test_one_mem_stage2.py`: passes, promising and not confirmed on fabricated 2-stream rows.

## Not run (2026-12-23)
The owner dropped stage 2 as a separate gate after the stage 1 result was known. ONE+MEMORY was adopted on the S0–S3
result (`RESULT-RERUN.md`, "Owner decision"). F0–F7 moves into the single validation of the combined REI. This plan,
runner and script stay as frozen, unrun.
