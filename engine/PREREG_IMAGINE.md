# Preregistration: imagination engine backtest on the Devpost timeline (2026-11-30)

Frozen: `examples/imagine_backtest.py` + `exnihilo/imagination.py`, sha256 `76c7942f83da68ebfb2ae09be7fc79779cc164977ccf6702a8c610ca2ab6f03d:b425818dc84ecb1e69b393f269e9241192509015860dc7e8139ee524c7fad560`. One shot.

## Setup
Idea skeleton = (problem domain, capability A, capability B), A and B with different functional roles (20 typed roles,
~200 technologies; plumbing excluded). At cutoff T every generator sees only projects ended before T and proposes 20 skeletons per
domain (16 domains) that nobody had built in that domain before T. Outcomes over projects starting in [T, T+730 days).
Events split by salt `exnihilo-imagine-v1`: DEV events at 2016/2017/2018 (seen), SEALED events at 2019/2020/2021/2022 (unseen).
No generator reads prize labels.

## Dev results (seen; the domain/capability-count adversary was added after the first dev look)
| generator | winner RR (event × tags × capabilities × domains) | realized in 2 y | built by a winner |
|---|---|---|---|
| exaptation | 0.652 [0.313, 1.281] | 0.440 | 0.218 |
| adjacent | 4.038 [0.897, 14.167] | 0.150 | 0.071 |
| portfolio | 0.974 [0.499, 1.710] | 0.370 | 0.190 |
| frequency (control) | 0.406 [0.122, 0.805] | 0.194 | 0.077 |
| obvious (control) | 0.648 [0.334, 1.086] | 0.378 | 0.159 |
Before the adversary, exaptation/portfolio looked like 1.4–1.7x: that was mostly projects with more ingredients.

## Hypotheses (sealed)
- **I1 (primary, winning):** `adjacent` winner RR lower 95% bound > 1.
- **I2 (foresight):** `portfolio` realized rate > `frequency` realized rate at every one of the 4 sealed cutoffs.
- **I3:** portfolio − frequency winner RR difference lower bound > 0.
- Everything reported regardless.

## Interpretation fixed in advance
- I1 confirmed: combining two capabilities that are each established in a domain but never combined anywhere is what later
  winners do disproportionately, beyond ingredient counts. Hit rates are tiny (~0.1% of projects), so it is a rare-but-strong signal.
- I2 confirmed: the engine's imagined combinations are real adjacent possibles (built later) at a higher rate than matched controls.
- Not market value; Devpost prizes are mostly sponsor tracks.

## Sealed result (one run, 2026-11-30; `results/imagine/sealed.json`, `sealed.log`)
| generator | winner RR [95% CI] | realized in 2 y | built by a winner |
|---|---|---|---|
| exaptation | 0.965 [0.583, 1.502] | 0.358 | 0.162 |
| **adjacent** | **2.699 [1.188, 7.803]** | 0.093 | 0.039 |
| portfolio | 1.358 [0.786, 2.275] | 0.238 | 0.113 |
| frequency (control) | 0.822 [0.282, 2.252] | 0.109 | 0.052 |
| obvious (control) | 1.243 [0.655, 2.275] | 0.289 | 0.131 |
Realized per sealed cutoff, portfolio vs frequency: 2019 0.300 vs 0.163; 2020 0.312 vs 0.106; 2021 0.078 vs 0.075; 2022 0.263 vs 0.091.

- **I1 CONFIRMED:** combinations of two capabilities each established in a domain but never combined anywhere are built by
  later winners 2.7x as often as by comparable non-winners (same event, tag count, capability count, domain count). Rare: ~0.1% of projects.
- **I2 CONFIRMED (4/4 cutoffs, 2021 barely):** the engine's imagined combinations get built later 2-3x as often as matched controls.
- **I3 not confirmed:** portfolio vs frequency on winning (+0.54 [−1.00, +1.53]).
