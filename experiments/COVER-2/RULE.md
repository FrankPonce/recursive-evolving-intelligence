# COVER-2: conditional extras on top of the single-shot default; frozen default-on rule

Written and committed **before** any result (2026-12-21). Development material only.

**Code base:** branch `claude/sm0-state-machines-1be56b` merged with main `e1d975a`: native3 default, seq-8192 limits
(accounting v8), adaptive PARALLEL-C, and the single-shot default arm NEW+ALL+M2r+W2.

**Arms** (bench_mode PROFILE arms, `Rei(mode='single-shot', ss_extras=...)`; `rei/defaults.py`):

| arm | extras on top of the single-shot default |
|---|---|
| **B** = NEW+ALL+M2r+W2 | none (the current single-shot default) |
| +COND | COND-1 conditional bodies (first fitting guard split) |
| +CONDs | COND-1 with Occam split selection (`induce_cond.SELECT = 'smallest'`) |
| +COVER | COVER, EUSolver-style term covers plus a decision tree |
| +CV | COND-1 then COVER (`cover.combined`) |
| +COVER+M | COVER + MULTIHYP (Occam selection among alternative fits) |

COND, CONDs, COVER and CV share the synthesizer slot, so each arm uses at most one of them.

**Sets:** dev592 (`data/dev/S[0-3][AB]-io.json`, or `data/dev9io`), dev83 (`data/ext3/dev_native_all.jsonl`) and SM55
(`experiments/SM-0/dev`, generator v2). Work allowance 10 reference seconds (v8), single shot from a fresh state (each
task in its own exam), native3 backend.

**Frozen default-on rule** (as for the other screens). An extra arm X qualifies if ALL of these hold:
1. hidden-valid(X) ≥ hidden-valid(B) on **every** set (dev592, dev83, SM55);
2. total hidden-valid(X) > total hidden-valid(B);
3. total wrong fits(X) ≤ total wrong fits(B);
4. the unit gate passed (step 1 of the script);
5. integrity: compiled disagreements 0 and errors 0, for X and B.

Among qualifying arms, the best is the one with the highest total hidden-valid, then fewer total wrong fits, then fewer
extras. It goes into the single-shot default (`rei/defaults.py`; `REI_LEGACY_DEFAULTS=1` keeps the old path). If no arm
qualifies, the single-shot default is unchanged, and the result is recorded as a negative.

`cover2_summary.py` applies exactly this rule to the bench_mode summaries.
