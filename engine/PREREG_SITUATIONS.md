# Preregistration: fresh-year replication of the adjacent possible + situation-level loops (2026-11-30)

Frozen: `examples/situations_backtest.py`, `exnihilo/situations.py`, `exnihilo/imagination.py` — hashes `2f700556b8c7853cc3217bc82ca00d69:8336796d150e00f7596043abd038991a:b425818dc84ecb1e69b393f269e92411`. One shot.

## Data
SEALED: cutoff 2024-01-01; outcomes over projects starting on/after it and ending within 400 days (to the end of the corpus,
Jan 2025), all events. No earlier backtest window contained 2024 (the latest ended 2024-01-01). DEV: cutoffs 2016/2018/2020/2022
(all events; those years were already used).

## Dev results (seen)
Loops: MH strata event × tags × capabilities × domains × closes-any-loop (that adversary was added after dev showed that
closing ANY sense→act loop is winner-associated: every loop generator, even the random control, looked ~2x without it).
| generator | winner RR [95% CI] | realized | built by a winner |
|---|---|---|---|
| role_new (new KIND of loop in the domain) | 1.000 [0.000, 5.250] | 0.094 | 0.040 |
| loop_adjacent | 3.444 [0.667, 15.000] | 0.073 | 0.028 |
| loop_frequency (control) | 1.524 [0.400, 6.000] | 0.114 | 0.047 |
| pairs_adjacent (= Gen 29 `adjacent`, I1 strata) | 1.984 [1.128, 3.809] | 0.134 | 0.063 |

## Hypotheses (sealed)
- **P1 (primary, replication of I1 on fresh years):** `pairs_adjacent` winner RR lower 95% bound > 1.
- **P2:** `loop_adjacent` winner RR lower bound > 1 (with the closes-any-loop adversary).
- **P3 (expected null from dev):** `role_new` realized rate > `loop_frequency` realized rate.

## Interpretation fixed in advance
- P1 confirmed: the adjacent-possible effect replicates on a year no test had touched (the strongest evidence so far that the
  engine imagines winner-relevant combinations). Not confirmed: I1 may have been partly a 2019–2022 phenomenon or luck.
- Single cutoff, one-year window: power is lower than for I1; a null on P2/P3 is weak evidence of absence.

## Sealed result (one run, 2026-11-30; `results/situations/sealed.json`, `sealed.log`)
| generator | winner RR [95% CI] | realized | built by a winner |
|---|---|---|---|
| role_new | undefined (no informative strata) | 0.028 | 0.008 |
| loop_adjacent | undefined | 0.013 | 0.003 |
| loop_frequency | undefined | 0.037 | 0.013 |
| pairs_adjacent | 6.300 [0.900, 11.600] | 0.078 | 0.037 |

- **P1 NOT CONFIRMED:** large point estimate, CI includes 1 (one-year window, few hits). Same direction as I1 (2.7x) and dev (2.0x).
- **P2 NOT CONFIRMED:** no stratum contained both a winner and a non-winner among loop-closing projects with hits.
- **P3 NOT CONFIRMED:** role-new loops were realized less often than random unbuilt loops (0.028 vs 0.037).
- Reading: situation-level loops as implemented add no measurable signal; the adjacent-possible pairs effect points the same
  way on fresh years but this window was too small to confirm it. The 2024 window is now spent.
