# DEV-4 result: negative. decompose-v2 adds nothing inside REI's 10 s pipeline, because the decomposition stage never solves anything there

Run 2026-12-18 under `PLAN.md` (commit `c66e066`), once, 12 streams, 0 errors and 0 soft errors.
- Output: `results/dev4.json` (sha256 `11386d753a0760f1…`).
- Material: fresh N0-N2.

## Results (N0 + N1 + N2; L1 36, L2 60, L3 60, controls 30; 18 concepts)

| arm | L1 | L2 | L3 | controls | concepts acquired (raw / wide) | wrong generalizations |
|---|---|---|---|---|---|---|
| `BESTD` (decompose-v1, default) | 22 | 26 | 16 | 13 | 11 / 13 | 9 |
| `BESTD2` (v2 as imported) | 22 | 26 | 16 | 11 | 11 / 13 | 9 |
| `BESTD2+fix` | 22 | 26 | 17 | 12 | 11 / 13 | 9 |
| `BESTD2nd+fix` (no COGITO) | 22 | 26 | 17 | 13 | 11 / 13 | 9 |

**Paired comparisons at L1-L3:**

| comparison | net | wins | losses |
|---|---|---|---|
| `BESTD2+fix` − `BESTD` | +1 | 1 | 0 |
| `BESTD2` − `BESTD` | 0 | 0 | 0 |
| fix effect | +1 | 1 | 0 |
| COGITO effect | 0 | 0 | 0 |

## Decision rule

**Fails** (+1 against the required +3). decompose-v2 is **not adopted**. REI keeps decompose-v1. Nothing is tuned on
N0-N2.

## Why: the decomposition stage is starved

**Solves by component:**

| arm | deduce | bidir | macfac | conceptgraph | decompose-v1/v2 |
|---|---|---|---|---|---|
| `BESTD` | 44 | 60 | 3 | 1 | **0** |
| `BESTD2` | 45 | 57 | 3 | 1 | **0** |
| `BESTD2+fix` | 46 | 58 | 3 | 1 | **0** |
| `BESTD2nd+fix` | 46 | 59 | 3 | 1 | **0** |

The decomposition peer runs last. It gets 60 % of the time left after deduce (20 %), bidir (30 %), macfac and the
concept graph: about 3 s, inside a typed-enumerator warm-up of its own (`FORWARD_SHARE` 0.3). In none of the 12
streams did it produce a solve. The +1 and the control differences come from timing effects on the other stages.

**So DEV-4 shows that decompose-v2 cannot matter in this position, not that it does not work.** LANG-1's
piecewise/conditional concepts were missed by a pipeline in which this stage effectively never runs.

## What follows (proposals; not started)

- Test conditional-body search **where it can run**:
  1. in **studying mode** (`docs/research/reasoning-studying-consolidation.md`): an extended budget on unresolved
     episodes, after which the acquired concepts are applied at 10 s. This is the advisor's preferred new direction;
  2. or as a **core inside deduce** (a conditional map body `d_ifn(P, F1, F2)` as one more element-body form), which
     uses deduce's share and needs no extra stage.
- Either needs its own pre-registered experiment on fresh families.
- **Integration finding kept:** decompose-v2's competition accepted a digit-length trick valid only on 0..99. Any
  conditional-body mechanism needs out-of-range probes (`wide`) before a concept is kept.
