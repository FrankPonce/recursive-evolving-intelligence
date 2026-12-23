# EX NIHILO — experiment plan ranked by pilot evidence (2026-11-30)

Following Gen 22, candidate experiments were ranked by running cheap executable pilots, not by argument.
Scripts: `examples/pilots.py`, `examples/long_ablation.py`. Raw data: `results/pilots-2026-11-30/`, `results/learned-long-2026-11-30/`.
All numbers below are development evidence: the task panels have shaped the implementation.

## Pilot results (local, 3–5 seeds)

### Long ablation: does the learned arm help? (3,000 equal trials, 5 seeds)

| Trials | portfolio deep | portfolio without learned arm | random | random6 |
|---:|---:|---:|---:|---:|
| 250 | 0.0 | 0.0 | 0.0 | 0.2 |
| 500 | 0.2 | 0.0 | 0.0 | 0.2 |
| 1,000 | 0.6 | 0.0 | 0.0 | 0.2 |
| 2,000 | 1.0 | 0.2 | 0.0 | 0.2 |
| 3,000 | 1.4 | 0.2 | 0.0 | 0.4 |

Paired at 3,000 trials: deep tasks, learned vs no-learned +1.2 [0.6, 1.8]; vs random +1.4 [0.6, 2.2]; vs random6 +1.0 [0.4, 1.6]. Named tasks tie (−0.4 to 0.0, intervals include zero). Probe behaviors: portfolio 898 vs random 381, but learned vs no-learned −93 [−155, −19]: the learned arm trades breadth for depth.

Deep witnesses include `length(unique(chars(lower(x))))` (found exactly, in base operators) and solutions built on learned abstractions (`sort(p_…(lower(x)))`).

**This is the first result matching VISION_V5's success criterion**: deep-task success rises with trials while random6 stays roughly flat.

### Pilot A — Heaps' law (2,000 trials, 3 seeds)

Slope of log(distinct probe behaviors) vs log(trials), second half of each run:
portfolio 0.88 / 0.99 / 0.99; random6 0.67 / 0.65 / 0.66. Portfolio's discovery rate is close to linear (not saturating); random6 is clearly sublinear. **Strong signal.** Caveat: some portfolio behaviors are long compositions of questionable value, so the slope partly measures combinatorial reach, not usefulness.

### Pilot C — accumulation-only behaviors (2,000 trials vs 24,000 pooled random6 trials)

Each portfolio run found 176–211 probe behaviors that random6 never found with 12× the trials, mostly 5–10 operators deep (up to 45). None of those solved a panel task at 2,000 trials, but the 3,000-trial ablation shows deep-task solutions do emerge from this region. **Real signal; usefulness still thin.**

### Pilot B — pre-adaptation from hidden differences (2,000 trials, 3 seeds)

29–34 groups per run of programs identical on training inputs but different on the engine's self-made conditions (e.g. `columns(x)` vs `columns(sort(x))`). **None** of those differences showed on the unseen probes, and their task-solving rate (2.9–4.2%) was barely above the archive's (2.4–2.8%). **Weak as designed**: probes resemble training data, so the hidden differences never matter. A real test needs a world shift toward the kinds of variation the conditions contain.

### An insight the data produced

The learned arm *hurts* early (named tasks at 250 trials: 1.8 vs 3.6 without it) and helps only later. The bandit allocates budget by immediate reward per work unit, so it systematically undervalues an arm whose payoff is delayed. Experiment: delayed-credit arm allocation (credit an arm for discoveries its outputs enable later, using the trial lineage), compared against the current bandit.

## Ranked plan

| Rank | Experiment | Evidence so far | Roihu sizing (≈1 BU per core-hour, to be checked) |
|---:|---|---|---|
| 1 | **Confirmatory deep-task run** with a freshly, independently written deep panel; portfolio vs no-learned vs random vs random6; 50 seeds × 10,000 trials | Ablation positive on development panel | ~4 configs × 50 × ~40 s ≈ 2–3 core-hours |
| 2 | **Heaps' law scaling**: 20 seeds × 50,000 trials, slope over time per mode | Pilot A strong | ~4 × 20 × ~15 min ≈ 20 core-hours (sleep cost grows; measure first) |
| 3 | **Delayed-credit bandit** vs current bandit, same protocol as #1 | Produced by the ablation data | ~3 core-hours |
| 4 | **Accumulation-only certification**: tasks the engine can solve that random6 cannot within N trials, certified by large random6 runs | Pilot C real, usefulness thin | random6 is cheap: ~5 core-hours for 10⁶–10⁷ trials |
| 5 | **Pre-adaptation with world shift**: archive hidden differences, shift distribution mid-run, compare adaptation speed | Pilot B weak as designed; redesign first | ~5 core-hours |
| 6 | Hidden-physics instrument invention; two-engine market; exploit arms race; fixed-ruler self-tuning | Not yet piloted | Pilot locally first |

Total for ranks 1–5 is roughly 35–40 core-hours, well inside 100 BU if the rate is about 1 BU per core-hour. Check the current Roihu CPU rate at docs.csc.fi/computing/hpc-billing before submitting.

## Rules for the Roihu runs

- Write the fresh deep panel before running and do not change it afterwards. Record its hash in the protocol.
- One Slurm array task per (config, seed); single core; outputs to separate directories.
- Report every config and every seed, including failures.

## Rank 1 result — confirmatory run `results/confirm-2026-11-30` (local, 18 cores, 741 s)

Protocol frozen before search: fresh panel `examples/confirm_panel.py` (sha256 `9fbfab1d…12be00`), 7 new deep tasks each verified reachable, unsolvable by any ≤3-operator program, ≥3 distinct answers, inputs disjoint from all exploration/probe/panel data. Two panel defects were caught and fixed by these checks before freezing (degenerate gap inputs; too little length variety). Seeds 5000–5049 (never used in development), 10,000 trials, 4 configs, 600/600 checkpoints reported.

Fresh-panel deep tasks solved (mean of 50 seeds):

| Trials | portfolio | portfolio without learned arm | random | random6 |
|---:|---:|---:|---:|---:|
| 1,000 | 0.08 | 0.18 | 0.00 | 0.02 |
| 3,000 | 0.42 | 0.56 | 0.00 | 0.16 |
| 10,000 | 1.02 | 1.08 | 0.00 | 0.52 |

Paired at 10,000 trials (95% bootstrap):
- portfolio − random: **+1.02 [+0.74, +1.30]** (confirmed)
- portfolio − random6: **+0.50 [+0.18, +0.84]** (confirmed)
- portfolio − no-learned: **−0.06 [−0.42, +0.32]** (not confirmed)
- named tasks: vs random −0.12 [−0.28, +0.04], vs random6 −0.14 [−0.30, +0.02], vs no-learned +0.44 [+0.20, +0.68]

**Conclusions.**
1. **Confirmed on a fresh panel:** the portfolio engine (blind + grounded arms, sleep compression with partition-based adjacent possible, adversary rules) reaches deep tasks that blind search does not, and the gap widens with trials. random never solved one in 500,000 trials; random6 solved about half as many.
2. **Not confirmed:** the learned operator arm's deep-task advantage (+1.2 in the 5-seed development ablation) did not replicate with 50 fresh seeds. It was most likely small-sample noise. The arm does give a small named-task gain (+0.44), and the learned and no-learned configurations solve different task mixes (learned: more `reverse-sorted-distinct-lower-words` 10 vs 2; no-learned: more `distinct-gaps-of-distinct-sorted` 5 vs 1).
3. Named-task performance ties random throughout.
4. Limitation: the panel was written by the same agent that built the engine.

## Rank 2 result — Heaps' law scaling `results/heaps-2026-11-30` (local, 18 cores, 2,421 s)

Protocol frozen before search (held-out inputs sha256 `c88e1616…`, 24 per root, disjoint from all training, probe, panel and self-made condition inputs). Seeds 6000–6019, 30,000 trials, 4 modes, 80/80 runs. Local growth exponent per decade = log(count ratio)/log(trial ratio).

| Measure | Mode | 100–300 | 300–1k | 1k–3k | 3k–10k | 10k–30k |
|---|---|---:|---:|---:|---:|---:|
| distinctions | portfolio | 0.46 | 0.49 | 0.56 | 0.46 | 0.44 |
| | grounded | 0.43 | 0.48 | 0.46 | 0.40 | 0.34 |
| | random6 | 0.35 | 0.38 | 0.34 | 0.37 | 0.32 |
| | random | 0.35 | 0.31 | 0.25 | 0.23 | 0.17 |
| behaviors | portfolio | 0.87 | 0.97 | 1.00 | 0.92 | 0.81 |
| | random6 | 0.74 | 0.67 | 0.64 | 0.63 | 0.62 |
| | random | 0.66 | 0.60 | 0.55 | 0.47 | 0.43 |
| ≤6-operator behaviors | portfolio | 0.81 | 0.77 | 0.73 | 0.62 | 0.58 |
| | random6 | 0.73 | 0.66 | 0.63 | 0.61 | 0.60 |

Paired, last decade (95% bootstrap): portfolio − random6 distinctions +0.124 [0.076, 0.171], behaviors +0.184 [0.161, 0.206], ≤6-op behaviors −0.017 [−0.034, 0.001]; portfolio − random distinctions +0.267 [0.210, 0.323]; portfolio − grounded distinctions +0.098 [0.033, 0.164].

**Reading.** Portfolio sustains a roughly constant sublinear exponent (~0.45) for encoding-invariant distinctions on held-out inputs (the Heaps signature), while random saturates (0.35 → 0.17) and random6 stays lower (~0.33). The hypothesis as preregistered held for both measures **but not for the ≤6-operator control**: among short programs portfolio is no better than random6. Its sustained advantage comes from compositions longer than 6 operators. That is consistent with accumulation opening deeper regions, and also with bloat; held-out distinctions argue against pure re-encoding but do not establish usefulness. Cost: portfolio ~573 s and grounded ~1,143 s per 30k-trial run (sleep scans all trials, roughly quadratic).

## Overnight round (2026-11-30, autonomous)

### Delayed-credit bandit (rank 3) — `results/delayed-credit-2026-11-30`, 20 dev seeds (7000–7019), 10,000 trials

Arms are credited when an abstraction built from their discoveries is promoted, and when later discoveries use it. Deep tasks (both deep panels pooled; development evidence): +0.15 [−0.30, 0.65] at 1k, **+0.50 [0.00, 1.05] at 3k**, +0.50 [−0.45, 1.50] at 10k; named tasks −0.5 [−1.05, 0.0] at 1k, then ties. **Inconclusive, leaning positive.** Needs ~50 fresh seeds and a sealed panel; a cheap Roihu candidate.

### Instrument invention (Gen 24/25) — `exnihilo/instruments.py`, `results/instruments-2026-11-30`

27 lab worlds differ only in hidden gain, memory and delay. The engine is rewarded only for new partitions of the family and picks, without labels, a basis of coarse, pairwise-orthogonal instruments; calibration against the hidden parameters is evaluation-only.
- **Existence:** among all 5,789 ≤3-operator observers × 6 actions, 12 instruments isolate gain exactly, 3 isolate delay, none isolates memory (its effect is entangled with gain at this depth).
- **Selection works:** given that exhaustive set, the label-free basis recovers **gain and delay exactly** (3 factors, 18 of 27 worlds jointly separated). The first greedy selector failed and was replaced by exact search.
- **Search does not get there reliably:** 2,000 rounds, 20 seeds: adaptive isolates gain 1/20, delay 1/20; random gain 8/20, delay 2/20. Adaptive scores better on the engine's own objective (joint separation 14.2 vs 9.1): it invents factorizations that separate worlds better than the human parametrization but do not match it.
- **Consilience across actions failed** (requiring ≥2 actions to agree leaves ~7 partitions; true gain instruments all share one action). Negative result recorded.

### Domain adapter (Gen 17 on data) — `exnihilo/domains.py`, `examples/domain_demo.py`, `APPLICATIONS.md`

Finds compact measurements that split situations all incumbent metrics lump together. First version was exploited by injective re-encodings ("splits every pair"); fixed by requiring compression. On synthetic load profiles it found ramping-variety and net-trend measures (rediscovering a real priced dimension, ramping). random6 is competitive on this shallow example (best 25 vs 28 pairs split; 7 vs 15 candidates).

### Two-engine capability market (Gen 26) — `exnihilo/market_exchange.py`, `results/market-2026-11-30`

Engine A explores the original synthetic worlds, B the shifted ones. Every 500 trials each imports up to 2 of the other's abstractions, accepted only if they open new distinctions on the importer's own conditions; the exporter is credited in a ledger. 20 seeds (8000–8019), 6,000 trials per engine, market vs isolated pair.

~47 trades per run. Deep tasks: A −0.05 [−0.70, 0.60], B −0.50 [−1.15, 0.15], **union −0.70 [−1.35, −0.05]**. **Negative.** Likely mechanism: imports consume library capacity (cap 64) and dilute the operator pool both arms draw from; importer-side distinction value does not predict usefulness toward depth. Possible fixes to test: separate import quota, value imports by subsequent use (delayed credit), or retire unused imports.

### Cross-engine physics — `results/physics-2026-11-30`, 6 seeds (9000–9005), 120 organism cycles

Lab worlds may carry a `transform` law: a Cosmos-discovered base-operator list→list program acting on the observable trace (primary invariant untouched). With import on vs off: codebooks **+4.8 [1.3, 8.3]** (≈7 per run come from imported-physics worlds), best single-error-correcting code efficiency +0.087 bits/work [0.000, 0.177], witnessed invented objectives +1.3 [−1.2, 5.3], lab worlds unchanged (both hit the 40-world cap, which limits imports to ≈2 per run). **Modestly positive, small sample;** world saturation is the binding constraint.

### Library retirement — `results/retire-2026-11-30`, 20 dev seeds, 10,000 trials

Abstractions never part of a novel discovery for ≥500 trials are hidden from search (kept resolvable). Deep tasks +0.10 [−0.55, 0.80] at 10k, named −0.05 [−0.25, 0.15]. **Null on a single engine.**

### Market with library retirement — `results/market-retire-2026-11-30` (same protocol as the market pilot)

Deep tasks, market − isolated: A +0.35 [−0.30, 0.95], B +0.20 [−0.45, 0.80], union **+0.25 [−0.60, 1.10]** (vs −0.70 [−1.35, −0.05] without retirement). Retirement removes the market's harm, which supports the library-dilution explanation, but trading shows no significant benefit.

### Imported physics with world retirement — `results/physics-retire-2026-11-30`

World retirement fired 0.17 times per run: almost every lab world yields at least one capability, so "≥5 uses, zero discoveries" is too strict to relieve saturation. Results match the physics pilot (codebooks +4.5 [1.2, 7.7]). A yield-per-use criterion would be needed.

## State after the overnight round

| Mechanism | Status | Evidence |
|---|---|---|
| Portfolio + sleep compression + partition adjacent possible | **Confirmed** (fresh panel, 50 seeds) | +1.02 deep vs random, +0.50 vs random6 |
| Sustained discovery (Heaps) | **Confirmed** for distinctions; not for ≤6-op programs | +0.12 exponent vs random6 |
| Learned operator arm | **Retracted** (did not replicate) | −0.06 vs no-learned |
| Delayed-credit bandit | Inconclusive, leaning positive | +0.50 [0.00, 1.05] at 3k |
| Instrument invention | Partial | Exact recovery of 2/3 hidden parameters only with exhaustive observers |
| Cross-engine physics | Modestly positive | +4.8 codebooks, 6 seeds |
| Two-engine market | Negative → neutral with retirement | −0.70 → +0.25 |
| Library retirement | Null alone; removes market harm | +0.10 |
| Gen 17 domain adapter | Works on synthetic data; random competitive | Rediscovered ramping as a dimension |

Next Roihu candidates, cheapest first: delayed credit at 50 fresh seeds on a new sealed panel (`slurm/roihu_compare.sh`, ~3 core-hours); market + retirement at 50 seeds; Heaps at 100k trials (sleep is roughly quadratic, so measure one run first).

## Preregistered: delayed-credit confirmation (prepared 2026-12-01, not yet run)

- Sealed panel `examples/sealed_panel_dc.py`, sha256 `f00c9ca2cf8352de…`: 7 new deep tasks (4–6 operators), validated by `examples/check_panel.py` (reachable; no ≤3-operator solution; 4–7 distinct answers; inputs disjoint from all training, probe, panel, held-out and self-made condition inputs; no duplicate of earlier tasks).
- Configs: `portfolio-dc` vs `portfolio`; seeds 10000–10049; 10,000 trials; checkpoints 3,000 and 10,000.
- **Primary outcome:** sealed deep tasks at 10,000 trials, dc − plain, paired by seed. **Decision rule:** CONFIRMED iff the 95% bootstrap lower bound > 0.
- Runner `examples/confirm_dc.py` (freeze / job / analyze / run); every job refuses to run if the panel or engine hashes differ from the frozen protocol (tested by tampering).
- Roihu: `slurm/roihu_confirm_dc.sh`, instructions `ROIHU.md`, bundle `exnihilo_roihu_bundle.tar.gz` (51 files, clean-room tested). Estimated ≈3 core-hours.
- The engine is deterministic for fixed seeds, so a local run of this protocol gives the same answer as Roihu (up to Python-version differences).

### Result: delayed-credit confirmation — `results/confirm-dc-local` — **NOT CONFIRMED**

Run locally under the frozen protocol (panel `f00c9ca2…`, seeds 10000–10049, 10,000 trials, 200/200 checkpoints).

| Outcome | dc − plain (95% CI) |
|---|---|
| **Primary: sealed deep tasks @10k** | **−0.08 [−0.30, 0.12]** |
| sealed deep @3k | −0.06 [−0.22, 0.10] |
| development deep panels @10k | 0.00 [−0.48, 0.46] |
| named tasks @10k | +0.06 [−0.14, 0.26] |

Means @10k: sealed deep 0.50 (dc) vs 0.58 (plain). The 20-seed development estimate (+0.50) did not replicate on the development panels either with 50 fresh seeds (0.00), so it was noise. Delayed credit is **retracted** as a depth mechanism. The sealed panel is harder than earlier ones (≈0.5 tasks per run); `lower-char-multiplicity-profile` and `distinct-lower-word-bigrams` account for most solutions in both arms.

Pattern across this project: both 5–20-seed positive signals for new mechanisms (learned arm, delayed credit) failed preregistered replication; the one finding that survived (portfolio vs blind search) had a large effect.

## Substrate experiment: can the engine invent "when" concepts? — `results/substrate-2026-12-01`

Preregistered in `examples/substrate_experiment.py` (development evidence: ItalyPowerDemand had been examined). New split (seed 7), search seeds 0–2, incumbent metrics peak and trough, resolution adversary on. Arms: base operators (max/min/mean) vs **lowlevel** = base + generic positional primitives (argmax, argmin, first_half, second_half, rotate), each with portfolio and random6.

| Arm | Robust candidates | Top-5 alignment (engine's own ranking) | Top-5 using positional primitives | Best alignment (diagnostic) |
|---|---:|---:|---:|---:|
| base / portfolio | 13.3 | +5.6% | 0% | +10.6% |
| base / random6 | 7.7 | +5.8% | 0% | +11.2% |
| **lowlevel / portfolio** | **49.0** | **+12.6%** | 67% | **+31.0%** |
| lowlevel / random6 | 24.7 | +10.8% | 67% | +31.7% |

Primary (lowlevel − base, portfolio, per seed): +0.3, +10.2, +10.6 points (mean +7.0; positive in 2/3 seeds, n = 3). Secondary (portfolio − random6, lowlevel): −4.3, +4.4, +5.5 points.

**Composed "when" concepts that emerged**, none of them specified: `argmax(step-to-step changes(second_half(x)))` = the hour of the steepest rise in the second half of the day (an evening-ramp timing measure, +30% alignment, ranked #1 by the engine in one seed); `average(second_half(second_half(x)))` = evening level (+30%, found by random6); `argmax(second_half(x))` = when the afternoon/evening peak occurs (+25%). Learned abstractions included `second_half(delta(x))` and `rotate(second_half(x))`.

**Reading.** The representation mattered far more than the search: positional primitives roughly tripled the best season alignment (11% → 31%) and doubled the engine's own top-5 alignment, while portfolio vs random6 on the same primitives is a wash (as on every shallow problem). **Caveats:** n = 3 seeds; the primitive set was chosen *after* diagnosing that timing was missing, so although generic, it is motivated by this dataset; Italy is development data. A confirmation needs a fresh dataset with the same primitives frozen.

### Result: substrate confirmation on PowerCons — **CONFIRMED** — `results/confirm-substrate-powercons`

Frozen protocol (data sha `PowerCons` CSV, primitive-source hash, engine hashes; 360 household days × 144 ten-minute kW readings; incumbent metrics total energy and peak; season never seen by search or ranking). Primary: lowlevel/portfolio − base/portfolio top-5 alignment per seed: **+10.8, +8.3, +6.5, +15.3, +18.2 points** (5/5 positive, mean +11.8) → CONFIRMED by the preregistered rule.

| Arm | Top-5 alignment (engine's own ranking) | Top-5 using positional primitives | Best alignment (diagnostic) |
|---|---:|---:|---:|
| base / portfolio | −3.5% | 0% | 21.4% |
| base / random6 | −3.9% | 0% | 18.7% |
| lowlevel / portfolio | **+8.3%** | 92% | 29.8% |
| lowlevel / random6 | +9.5% | 100% | 25.3% |

The engine's top-ranked measures were mostly *when* concepts: `argmax(input)` (time of the day's peak, +15%), `argmax(second_half(input))` (+27%), `argmin(reversed(second_half(input)))`. Portfolio vs random6 on the same primitives: −3.1, −1.4, −12.2, +2.9, +7.6 points (no advantage).

**Conclusion.** Generic positional primitives, frozen after the Italy development run, replicate on a fresh dataset: the engine's own label-blind ranking moves from season-irrelevant to season-aligned measures. **The gain comes from the representation, not the search algorithm.** Absolute alignment remains modest (+8% for the top five; best ~30%).

## Idea judge and generator on 262k Devpost projects (2026-11-30, preregistered, sealed)

Scripts `examples/idea_judge.py`, `examples/idea_generator.py`; preregistrations with frozen hashes and sealed results in
`PREREG_JUDGE.md`, `PREREG_GENERATOR.md`; outputs in `results/idea_judge/`. 400 dev events, 1,500 sealed events
(hash split), every measure computed only from what existed before each event started.

- **Judge:** effort (description length) AUC 0.639 still dominates. Atypical technology pairs: 0.587 raw, **0.517 [0.502, 0.531]**
  with effort and tag count held fixed — confirmed but tiny. Text novelty vs all earlier projects: 0.526 raw, 0.500 controlled.
  Distinctness from same-event rivals: 0.487 (slightly harmful).
- **Generator (K=50 pairs per event):** EX NIHILO adjacent possible (rising + under-combined technologies) RR 1.097 [0.994, 1.209]
  — **not confirmed** (dev said 1.30). It beats popular-with-past-winners by 0.157 [0.049, 0.273] (confirmed). Conventional pairs
  are used **less** by winners (popular 0.940, resample 0.859, both CIs below 1) — confirmed.
- Lesson repeated: a dev effect chosen after two looks shrank by two thirds. Adversaries mattered: tag atypicality's raw 0.587
  was mostly tag count.
- What it means for "a machine that hands you a winning idea": the measurable part of an idea (its technology recombination)
  explains very little of who wins; avoid conventional winning combos, prefer rising under-combined ones, and put in the effort.
  Prizes here are mostly sponsor tracks; this is not market value.

## LLM proposes, EX NIHILO certifies — sealed TreeHacks 2026 (2026-11-30, preregistered)

`examples/idea_certify.py` (certifier: novelty report, convention adversary, adjacent pairs with a diversity cap, under-priced
sponsor technologies; data before 2026-02-13 only), `examples/treehacks_test.py` (scorer frozen before ideas existed),
`PREREG_TREEHACKS.md`, `results/treehacks/`. Two fresh Claude agents got the same brief; one could use the certifier.

Closeness AUC (are winners closer to the arm's ideas than non-winners?): LLM-only 0.468, past winners 0.459, engine-only pairs 0.474,
**LLM + certifier 0.549**. Primary T1, LLM + certifier minus LLM-only: **+0.081 [0.004, 0.159], confirmed narrowly**. The
certifier-assisted ideas beat chance and beat copying past winners only with CIs touching the null.

Most interesting: an unassisted LLM and copying past winners both land *closer to the losing crowd* (AUC < 0.5); the convention
adversary and adjacent-possible menu moved the same model the other way. Limits: one generation per arm, one event (n=364,
62 winners), possible training-data contamination (shared by both LLM arms), sponsor-track prizes. Needs replication with several
generations per arm on events after the model's training cutoff before it counts as established.

### Replication R1: generation randomness (2026-11-30, `PREREG_REPLICATION.md`)
Four more independent generations per arm, identical briefs, frozen scorer. Engine-assisted ideas beat LLM-only ideas in
**5/5 generations**; mean +0.082 [0.017, 0.146] (hierarchical bootstrap over projects and generations). Confirmed. LLM-only ideas
sit below 0.5 in every generation (mean 0.452) but the CI reaches 0.53. Remaining gap: a second event after the model's training cutoff.

### Fresh events after the model's cutoff: Cal Hacks 13.0 + HackGT 13 (2026-11-30, `PREREG_FRESH.md`) — NOT confirmed
User-exported Devpost data (919 projects, 123 winners); 3 generations per arm per event; scorer and data frozen first.
Pooled certifier effect **+0.052 [−0.012, 0.112]**: positive in 6/6 paired generations but CI includes 0 (Cal Hacks +0.021,
HackGT +0.083). Certifier ideas did not beat copying last year's winners (−0.006). The pattern of the whole project repeats:
the effect shrinks on fresh data (TreeHacks +0.082 → fresh +0.052). Status: a small, consistent nudge, not an established effect.

## Gen 29 imagination engine (2026-11-30) — first confirmed "the engine imagines" result

`exnihilo/imagination.py` (typed capabilities: 20 functional roles, ~200 technologies, 16 problem domains; generators exaptation,
adjacent, portfolio; controls frequency, obvious), `examples/imagine_backtest.py`, `PREREG_IMAGINE.md`, CLI `examples/imagine.py`.
Backtest on the Devpost timeline, new salt, sealed cutoffs 2019–2022: **adjacent-possible combinations (capabilities each established
in a domain, never combined anywhere) are built by later winners 2.7x [1.19, 7.80] as often as comparable non-winners**, and the
portfolio's imagined combinations are **realized 2–3x as often as matched controls** (4/4 cutoffs). Adversary history: before
controlling for capability/domain counts, exaptation looked like 1.4x; it was ingredient count. Limits: rare hits (0.1% of
projects), crude roles ("android + cohere" is valid but uninspiring), sponsor-track prizes.

## Lower substrate (2026-11-30, `results/lower-substrate-2026-11-30`, preregistered) — NOT confirmed, with a diagnosis
Index/compare primitives only (take, drop, at, index_of, quotient, less), PowerCons, 5 seeds x 6,000 trials. Neither EX NIHILO nor
blind search invented argmax, argmin, halves or rotate (0/30 runs); usefulness also not confirmed (−0.04 vs base). Diagnosis:
(1) the DSL has no constants, and the only way to build 2 is length(pair(x, x)), which the self-pairing adversary forbids, so
halving was impossible: an adversary built against gaming also blocked a legitimate invention; (2) argmax (index_of(x, max(x)),
two operators) was allowed yet never proposed: search rarely feeds a derived value into a two-input operator alongside the input.
Next (needs its own preregistration): exempt constant-producing self-pairs (length(pair(x,x)) has one output, no distinction to game)
and add a proposal move that combines the input with a derived value.

## Tunnel vision measured (2026-11-30, `examples/tunnel_vision.py`, `results/tunnel_vision.json`)
Across independent Claude-only generations: 69–76% of idea skeletons were already built before the event; 28–43% of titles repeat
across runs. With the certifier: 26–30% already built. Consistent with published LLM-homogeneity studies.

## Situation-level loops + fresh-year replication (2026-11-30, `PREREG_SITUATIONS.md`) — NOT confirmed
`exnihilo/situations.py`: ideas must close a sense→act loop; `role_new` = a new KIND of loop in the domain. Dev showed that closing
ANY loop is winner-associated (even random unbuilt loops ~2x), so an adversary (closes-any-loop stratum) was added; after it,
role-level novelty had nothing (RR 1.0). Sealed 2024 window: loops undefined/underpowered; role_new realized less than control;
the frozen Gen 29 adjacent generator gave 6.3x [0.90, 11.6] — same direction as I1, not confirmed. Spent: the 2024 window.

## Lower substrate v2 (2026-11-30, `results/lower-substrate-v2-2026-11-30`, preregistered)
Fixes from v1 enabled for all arms (cosmos.SELF_RELATE). V1 invention NOT CONFIRMED: argmax/argmin invented as whole programs by
portfolio (7 over 5 seeds) and by random6 (10) — reachable now, but blind search found them as often; halving/rotation never found.
V2 usefulness CONFIRMED (4/5 seeds, +0.042 alignment vs base). Lesson: reachability (substrate, move set) dominates search strategy.

## Lifelong memory, development pilot (2026-12-01, `examples/lifelong_pilot.py`, `results/lifelong-pilot-2026-12-01`)
`exnihilo/memory.py` (Gen 31): cross-run memory of sleep abstractions, built as an incumbent with adversaries:
multidimensional value (exploratory, enabling, instrumental, transfer, coalition), dormancy separated from retention,
research/discovery regimes, a strictly isolated memory-free control lineage, memory-free in-run arms (no imported or derived
abstractions, no model trained on memory-using programs), counterfactual and coalition replays, re-derivation, diversity caps,
competing selectors, sham/unsafe/raw ablations. Design inputs: the user's six safeguards plus Astra's review (value
dimensions, isolation, coalitions, negative transfer, memory size vs selectivity, acquisition cost).
Pilot, 12 paired seeds, 3,000 test trials on unseen roots: full@12 − none **+0.92 [0.25, 1.67]** deep tasks; full − random
selector (same store) +1.00 [0.42, 1.67]; but **full − sham only +0.33 [−0.67, 1.33]** (sham itself +0.58). Unsafe memory costs
1.5× work per run. The memory's acquisition cost is dominated by the safeguards (control 31%, replays 40%). Dev only: the
decisive sealed contrast is memory vs sham (PREREG_MEMORY.md M2, draft). Details: docs/RESULTS.md L-P.
