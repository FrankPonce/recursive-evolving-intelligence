# Finding ID1: computational instrument discovery on real time series (development, not supported, 2026-12-01)

**One sentence.** Measurements the engine discovered on household power data did **not** add held-out predictive
information to a strong conventional feature set. That set was already near perfect: PowerCons balanced accuracy
0.989 (B) vs 0.987 (B + discovered), difference −0.2 pp, 95 % CI [−0.6, 0.0]. At the same trial budget, the
engine's discovered measurements did beat randomly generated programs on both datasets.

Status: **development evidence only.** Both datasets were used in earlier EX NIHILO experiments (E5, substrate
confirmations). This is not an independent sealed confirmation.

## Question
Do computationally discovered executable measurements add predictive information beyond a strong conventional feature
set? (Gravital Horizon demo, suggested by Astra as the fastest commercially meaningful test using existing
infrastructure.)

## Feasibility note
* **Data already on disk, no download:** PowerCons (UCR/UEA archive, research terms; `docs/DATA.md`), household
  electricity, 144 ten-minute readings per day, warm vs cold season, **official split 180 train / 180 test**. Secondary:
  ItalyPowerDemand (UCR/UEA), 24 hourly z-normalized readings, Oct–Mar vs Apr–Sep, official split 67 / 1029.
* **Existing infrastructure reused unchanged:** `exnihilo.domains.explore` (label-free novelty search; `portfolio` =
  the engine, `random6` = its built-in random control), `exnihilo.realdata.SERIES_OPERATORS`, and the positional
  primitives from E5 (`examples/substrate_experiment.POSITIONAL`: argmax, argmin, first/second half, rotate).
  `exnihilo/instruments.py` turned out to be laboratory-world partition search, so it was not used.
* Runner: `examples/instrument_discovery.py` (standard library only: logistic regression, DFT and bootstrap are
  hand-written). Series are integers (value × 100), so the DSL sees exact readings.

## Protocol (fixed before the pilot; nothing changed after it)
| arm | features |
|---|---|
| A | standard statistics: mean, std, min, max, median, range (6) |
| B | strong conventional set, tsfresh-style, hand-written (54 on PowerCons): quantiles, IQR, skew, kurtosis, CV, peak/mean, relative position of the first/last max and the min, change statistics, autocorrelation at 6 lags, trend slope, 8 segment means, half difference, 5 DFT magnitudes + 2 phases, strikes above/below the mean, mean crossings, peak counts, binned entropy |
| C | engine `random6` control, 3000 trials, then the selection below (10 programs) |
| D | engine `portfolio`, 3000 trials, then the same selection (10 programs) |
| E | B + D |

* **Search** (C and D): label-free, on at most 64 unlabeled TRAIN series; same operators, trials and seeds (0–4).
* **Selection** (identical for C and D, TRAIN labels only): numeric programs defined on every TRAIN series, ranked by
  univariate train |AUROC − 0.5|, then skipped if |Spearman| > 0.9 with a kept program; keep K = 10.
* **Classifier** (identical for all arms): L2 logistic regression (Newton), features standardized on TRAIN, λ ∈ {0.03,
  0.3, 3, 30} chosen by stratified 5-fold CV log-loss on TRAIN, refit on all of TRAIN.
* **Freeze:** selected programs, protocol, and engine/data hashes written to `frozen.json` with sha256
  `26693c133b349f362e493ec399f29dc69405ad2e1ab009a20c53633f6957f849` and **committed (341fca7) before anything read
  TEST**. `evaluate` refuses to run if the file, the engine or the data hashes changed.
* **Primary endpoint:** PowerCons TEST balanced accuracy, E − B, averaged over the 5 seeds; 95 % paired bootstrap
  over test days (2000 resamples). E beats B only if the lower CI bound is > 0.

## Pilot (train only, `pilot_train_only.json`)
TRAIN was split 2/3 fit and 1/3 check, with 300 trials and 2 seeds. Every arm ran end to end, and C and D each
selected 8–10 programs from 11–23 numeric candidates. Its numbers are not evidence: E − B was −1.7 pp on PowerCons
and 0.0 on ItalyPower.

## Held-out results (`results.json`)
Balanced accuracy (BA), mean over 5 seeds for C/D/E, with 95 % bootstrap CI over test cases.

**PowerCons (primary; 180 test days)**
| arm | BA | 95 % CI | AUROC | per-seed BA |
|---|---|---|---|---|
| A standard | 0.867 | [0.817, 0.914] | 0.942 | — |
| B conventional | **0.989** | [0.972, 1.000] | 1.000 | — |
| C random programs | 0.937 | [0.903, 0.964] | 0.981 | .950 .939 .928 .939 .928 |
| D discovered | 0.952 | [0.927, 0.973] | 0.988 | .978 .944 .933 .939 .967 |
| E = B + D | 0.987 | [0.969, 0.999] | 1.000 | .989 .978 .989 .989 .989 |

**ItalyPowerDemand (secondary; 1029 test days)**
| arm | BA | 95 % CI | AUROC |
|---|---|---|---|
| A | 0.586 | [0.556, 0.616] | 0.643 |
| B | **0.961** | [0.949, 0.973] | 0.989 |
| C | 0.858 | [0.842, 0.875] | 0.923 |
| D | 0.887 | [0.874, 0.900] | 0.954 |
| E | 0.955 | [0.944, 0.966] | 0.988 |

**Contrasts (BA, pp, 95 % CI)**
| | PowerCons | ItalyPower |
|---|---|---|
| **E − B (primary)** | **−0.2 [−0.6, 0.0]** | −0.6 [−1.3, 0.0] |
| D − C (engine vs random programs) | +1.6 [+0.3, +3.0] | +2.9 [+1.7, +4.2] |
| D − B | −3.7 [−6.1, −1.6] | −7.4 [−8.7, −6.1] |
| B − A | +12.2 [+7.7, +17.3] | +37.5 [+34.4, +40.7] |

**Verdict: E does not beat B.** The discovered measurements added nothing measurable to the conventional set, and on
their own they were clearly worse than it. They were better than matched-trial random programs on both datasets.

## Compute per arm
Twenty search jobs ran in parallel on 20 cores, so the wall-clock times below include contention, which all jobs shared.
| | PowerCons | ItalyPower |
|---|---|---|
| A feature extraction (train + test) | 0.008 s | 0.007 s |
| B feature extraction (train + test) | 0.27 s | 0.17 s |
| C search + selection, per seed | 229–234 s (mean 231) | 72–76 s |
| D search + selection, per seed | 319–444 s (mean 359) | 113–133 s |
| classifier (CV + fit), B / E | 3.6 s / ≈5.0 s | 1.8 s / ≈2.3 s |
Equal trials were not equal wall-clock: the portfolio produced about 2.5× more distinct programs (921–1171 vs
419–455) and used about 1.5× the time. A D − C comparison at equal wall-clock was not run.

## Discovered expressions (top-ranked on TRAIN, PowerCons, all 5 seeds)
* seed 2: `sum(second_half(input))`: **total consumption from noon to midnight** (train AUROC 0.974). This is the
  clearest one.
* seed 0: `sum(second_half(rotate(second_half(input))))`: afternoon-to-midnight total, shifted by one reading (0.984).
* seed 4: `sum(second_half(unique(input)))`: sum of the later half of the *distinct* readings (0.984).
* seed 1: `sum(sort(reverse(unique(second_half(input)))))`: sum of the distinct afternoon/evening readings (0.984).
* ItalyPower, seed 0: `argmax(rotate(second_half(input)))`: **the hour of the evening peak** (0.920).
The engine rediscovered "when energy is used" (evening load, timing of the evening peak), which is real and
interpretable. B already covers it through its segment means, relative argmax position and phase features. Several
programs use `unique`, which makes them depend on value coincidences at the data's resolution; they are harder to
interpret and probably fragile.

## Limitations
* **Ceiling.** B reaches 0.989 BA and 1.000 AUROC on PowerCons, leaving at most 1.1 pp of headroom. The primary
  endpoint could hardly have come out positive. Headroom should have been checked before choosing the dataset (see
  the lesson below).
* Development data: both datasets were used earlier in this project (outcome alignment diagnostics over all PowerCons
  days), although no earlier result influenced this protocol's features or selection.
* The CIs resample test cases only; the 5 search seeds are averaged, not resampled.
* E = B ∪ D was fixed in advance. Selecting discovered programs conditionally on B (residual information) was not
  tried. That would be a different, preregistrable design.
* The engine searched only 64 unlabeled series (the engine's cap). Selection used univariate train AUROC, which
  favors programs similar to existing features.
* Two binary seasonal tasks from the same domain; they say nothing about faults, anomalies or harder industrial labels.

## Lesson for CLAUDE.md
Check baseline headroom before running a value-added test: if the strongest baseline is near the ceiling on training
CV, choose a harder task or a residual endpoint (evidence: ID1, B at 0.989 BA / 1.000 AUROC on PowerCons).

## Website copy
**Not proposed.** The result is negative on its key endpoint, so it does not support a Horizon or Cosmos claim. An
accurate line, if the site discusses experiments at all, would be: "On public household power data, the engine
rediscovered interpretable measurements such as evening consumption, and beat randomly generated measurements at
equal search budget, but added nothing beyond a strong conventional feature set (development result)."

## Reproduce
```
python examples/instrument_discovery.py pilot  <new dir>
python examples/instrument_discovery.py freeze <new dir>     # ~7.5 min on 20 cores
python examples/instrument_discovery.py evaluate <new dir>
```
