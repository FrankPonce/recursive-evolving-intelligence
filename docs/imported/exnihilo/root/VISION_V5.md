# EX NIHILO — Vision V5 (2026-11-30)

Evolution of the Generation 16–23 vision, revised against what the implemented engine actually did.
See `AUDIT_CURRENT.md` for the evidence behind each claim.

## What the evidence says

| Original idea | Result so far |
|---|---|
| Gen 17: equivalent solutions hide resources | Worked: zero-cost schedules yielded real, verified capabilities. |
| Gen 20: inventions become environments | Worked once: a composed world gave a 12-word, 1-error-correcting, constant-energy code no root world supports (a known constant-weight code; the optimum is 14). |
| Gen 19: keep purpose-free capabilities | Backfired at scale: promoting everything novel made the library as broad as the base space, so nothing composed toward depth. |
| Gen 23: independent validation of usefulness | Confirmed the hard way: the engine exploited its own measurements twice (duplicating observer, `1.0 != 1`). |
| Gen 16: possibility is relational | Not yet implemented: all novelty is measured on outputs, not relationships. |

The pattern: **the engine optimizes whatever is cheapest to measure.** Every boundary it hit was a measurement, and every exploit was a gap in one.

## Improvements derived from the philosophy

1. **Reward the adjacent possible, not novelty.** Credit a primitive by how many new behaviors become reachable within k steps when it is added, counted exactly in bounded spaces. Dead ends score zero; building blocks toward deep functions score high.
2. **Generation 17 turned inward.** Programs with identical behavior form equivalence classes. Their shared structure is the abstraction (compression); their differences in ignored dimensions (cost, shifted-input behavior, intermediate states) are exaptation candidates. One mechanism, two outputs.
3. **Every reward gets an adversary.** Before a reward channel is trusted, a cheap search looks for programs that score high but fail an invariance check (noise before measurement, input relabeling, numeric canonicalization).
4. **Use random search, do not fight it.** Random is the best cheap covering of short programs. Make it one operator in a portfolio whose finds feed the archive, with budget allocated by measured return per second.
5. **The lab's physics built from discoveries.** World laws may be discovered number→number primitives; lab capabilities may become Cosmos root data types. The two engines feed each other.

## The evolved vision

- **Gen 24 — Invent instruments, not inventions.** Real inventions arrived with new measurements, units and interfaces. The primary output is an instrument: an observer, a unit, and a calibration showing it measures something real.
- **Gen 25 — Calibration is validation.** The engine may invent any measurement, but no measurement may grade itself. Each must be checked against something the engine cannot redefine: exact mathematics, physical replay, or independent use by another agent.
- **Gen 26 — Conventions between agents.** A rock becomes currency only by agreement. Several organisms with different archives exchange capabilities; a capability is valuable when importing it grows the importer's adjacent possible.
- **Gen 27 — The adjacent possible as the one intrinsic quantity.** Novelty, archiving, world construction and self-redesign count only insofar as they accelerate growth of the reachable set. External anchors (arena, real buyers) stay outside the engine.

**Thesis:** *Don't build a system that thinks outside the box. Build one that invents instruments that redraw the box, and that cannot move the box by redrawing its own ruler.*

## Application

The competition-grade story is not "the AI invented a product" but "it found a resource nobody had a unit for, built the instrument to measure it, and showed someone else using it". Next real-world step: a domain with real side effects and no published tables (e.g. equivalent operating schedules on real energy or compute traces).

## Test order

1. Portfolio with random search (#4).
2. Adjacent-possible reward (#1) with compression of equivalence classes (#2). Success criterion: deep-task success rises over longer campaigns while `random6` stays flat. This is the Roihu-scale experiment.
3. Reward adversary (#3).
4. Cross-engine physics (#5), then multi-agent conventions (Gen 26).

None of this is assumed novel; see the literature review below.

## Literature review (2026-11-30, web search; abstracts and summaries, not full papers)

| V5 idea | Closest prior work | What we take | Novelty verdict |
|---|---|---|---|
| Compression of equivalent solutions (#2) | DreamCoder (Ellis et al., PLDI 2021); Stitch, corpus-guided top-down compression (Bowers et al., POPL 2023); babble, library learning modulo equational theories with e-graphs and anti-unification (Cao et al., POPL 2023); LILO (2023) | Compression utility `(uses-1)*(size-1)`; library growth only in a sleep phase; empirical behavioral equivalence classes stand in for babble's equational theory | Compression from equivalence classes is established. Mining *within-class differences* for exaptation was not found. |
| Adjacent possible as reward (#1, Gen 27) | Kauffman's TAP; urn model with triggering (Tria, Loreto et al. 2014; Heaps'/Zipf predictions); empowerment (Klyubin et al. 2005); GoBI, k-step reachability expansion (ICML 2023) | Exact 1-step reachability count; Heaps' law as a diagnostic for open-endedness | Reachability rewards exist in RL. Using reachable *distinctions* (partitions) to choose library abstractions was not found. |
| Reward adversary (#3, Gen 25) | Evaluator Stress Tests: invariance-based proxy-gaming detection (2025); Alan Turing Institute reward-hacking detection guidance; reward-hacking surveys | Perturbation and invariance checks before trusting a reward | Established in RL/LLM alignment; applying it inside an open-ended discovery loop is a modest extension. |
| Portfolio with random search (#4) | Bandit adaptive operator selection in GP (Kim et al. EuroGP 2011; dynamic MAB, Belluz et al. GECCO 2015; PushGP rate control, Ni and Spector 2024); random operator choice is often hard to beat in program repair (Hanna et al.) | Return-per-cost bandit with an exploration floor | Standard. |
| Conventions between agents (Gen 26) | Baum's Hayek machine (property rights, auction-based credit assignment); Economy of Minds (2026) | Credit flowing to agents whose capabilities enable downstream success | Established; our variant would measure value as the importer's adjacent-possible growth. |
| Exaptation from equivalent solutions (Gen 17) | Barve and Wagner, Nature 2013: latent secondary functions in random viable metabolic networks; combinatorial exaptation models | Exaptations are abundant by-products of neutral variation | Biological precedent is strong; the computational null-space framing was not found. |
| Engine-generated environments and interestingness | POET; OMNI-EPIC (Faldor, Zhang, Cully, Clune 2024): foundation model judges interestingness, environments as code | Archive-relative interestingness checks | EX NIHILO deliberately avoids an LLM idea generator; OMNI-EPIC is the main contrast. |

Two parts seem not to be covered by the sources found: (a) using *within-equivalence-class differences* as exaptation candidates, and (b) the information-theoretic adjacent possible (new input partitions, invariant to re-encoding) as the abstraction criterion. Neither is claimed as novel without a deeper review.

Sources: arxiv.org/abs/2211.16605 (Stitch); arxiv.org/abs/2212.04596 (babble); arxiv.org/abs/2006.08381 (DreamCoder); arxiv.org/abs/2310.19791 (LILO); pmc.ncbi.nlm.nih.gov/articles/PMC5376195 and arxiv.org/abs/2401.10114 (urn models / adjacent possible); arxiv.org/abs/1310.1863 (empowerment); arxiv.org/abs/2308.13661 (GoBI); arxiv.org/abs/2507.05619 (Evaluator Stress Tests); alan-turing-institute.github.io/tea-techniques/techniques/reward-hacking-detection; gwern.net/doc/reinforcement-learning/model-free/2000-baum.pdf (Hayek machine); neurips.cc/virtual/2026/poster/150266 (Economy of Minds); arxiv.org/abs/2405.15568 (OMNI-EPIC); quantamagazine.org/evolutionary-modeling-study-provides-new-evidence-for-exaptation-20130904 (Barve and Wagner); arxiv.org/html/2406.15976v1 and arxiv.org/html/2306.05792v2 (operator selection).

## Progress log

- 2026-11-30: #4 portfolio, #2 sleep compression, #1 adjacent possible as new input partitions, #3 three adversary rules (self-pairing, re-encoding, reading serialized text), Gen 16 self-made conditions. Each adversary rule was discovered by the engine exploiting the previous measure. Abstractions became recognisable (character/word frequency tables, multiplicity profiles). Named-task parity with random at equal trials; not yet at equal time; deep tasks unsolved. Details in `AUDIT_CURRENT.md`.
- 2026-11-30 (later): learned operator arm (DreamCoder-lite weights fitted from the engine's own discoveries). At 3,000 trials it is the first configuration whose deep-task success rises with trials while random6 stays flat (+1.0 to +1.4 deep tasks vs controls, development panel). Ranked experiment plan in `EXPERIMENTS.md`.
- 2026-11-30 (confirmatory): on a frozen fresh panel with 50 new seeds, the accumulation engine reaches deep tasks blind search does not (+1.02 vs random, +0.50 vs random6 at 10,000 trials). The learned arm's development-panel advantage did **not** replicate and is retracted. Compression plus adjacent-possible abstraction, not the learned weights, carries the depth gain.
- 2026-11-30 (overnight, autonomous): Heaps' law confirmed for encoding-invariant distinctions (portfolio holds ~0.45 while random falls to 0.17) but the advantage lives in programs >6 operators. New mechanisms, each with tests and a pilot: delayed-credit bandit (inconclusive, +0.5 deep), instrument invention with label-free orthogonal factor bases (recovers gain and delay exactly when observers are exhaustive; search does not get there reliably), Gen 17 domain adapter for unpriced dimensions (`APPLICATIONS.md`), importer-valued two-engine market (negative: −0.7 deep for the pair), cross-engine physics (Cosmos discoveries as lab laws), and library retirement (unproductive abstractions hidden from search, still replayable). Details in `EXPERIMENTS.md`.
- 2026-12-01: preregistered delayed-credit confirmation on a sealed panel (50 fresh seeds): **not confirmed** (−0.08 [−0.30, 0.12]); retracted. Small-seed pilots for new mechanisms have now failed replication twice; future pilots should use ≥50 seeds before any claim.
- 2026-11-30 (Devpost, sealed): judge and generator benchmarks on 262k projects. Effort predicts prizes; atypical technology pairs add a tiny confirmed signal; the adjacent-possible generator beats copying past winners but its own lift was not confirmed; winners avoid conventional combinations. Details in `EXPERIMENTS.md`.

## Gen 28: the philosophy applied to the idea machine (2026-11-30)

The user asked to use the engine's own principles to improve it. Each item names the principle, the evidence that prompted it, and what changed.

1. **Usefulness must not grade itself → three separate roles.** An LLM proposes, the engine certifies (`examples/idea_certify.py`: measures only, never ranks), and a scorer frozen before any idea existed judges (`examples/treehacks_test.py`). The certifier's own measures are not the target of the test.
2. **Every measure gets an adversary → the convention adversary.** Sealed Devpost: winners use combinations popular with earlier winners *less* than comparable non-winners (RR 0.94). Past success is an incumbent definition of usefulness; the certifier flags ideas that copy it. Tag atypicality looked strong (0.587) until a tag-count adversary cut it to 0.517: the same lesson as the engine's ≥8 gamed measures.
3. **Explore differences the incumbent ignores (Gen 17) → under-priced technologies.** Applied to judges instead of metrics: technologies with a high shrunken winner rate but few users. The data answered honestly: they are mostly sponsor tools with their own prize tracks. That is a real, exploitable difference (fewer competitors per prize), not a deep invention.
4. **Adjacent possible → rising and under-combined pairs, with a diversity cap.** One rising tool ("claude") took most of the top pairs, the same single-gradient collapse as an operator bandit without a floor. The certifier now caps each technology at 3 pairs, the analogue of portfolio's 20% floor.
5. **Novelty is reported, not rewarded.** Sealed: text novelty vs all earlier projects predicts nothing once effort is controlled (0.500). Surface novelty is a re-encoding; the engine only rewards new distinctions (partitions). For ideas, the analogous quantity is a new *combination* of capabilities, which is the only idea-content signal that survived.
6. **Inventions become environments → past winners are part of the world model.** Each event's winners change what counts as conventional for the next event; the certifier recomputes conventions and growth from everything before the cutoff, so its "box" moves with what has been discovered.
7. **Results decide (no new claim without a sealed test).** Each of these changes is tested once, on TreeHacks 2026 (sealed, never viewed), against the same LLM without the engine (`PREREG_TREEHACKS.md`).

Next candidates from the same principles (not yet built): (a) *idea-level partitions*: represent an idea by which user situations it distinguishes, not by its words, and reward ideas whose partition is new; (b) *keep purpose-free capabilities*: a library of rising technologies that no idea uses yet, carried forward across events; (c) *conventions between agents*: several proposers trading ingredients, valued by how many of the other proposers' ideas they unlock (Gen 26 applied to teams).

## Gen 29: imagination engine and the cognitive core (2026-11-30)

- **What worked:** ideas as executable-ish compositions of typed capabilities; the adjacent possible (parts established, never
  combined) is what later winners build (2.7x, sealed) and what the world goes on to build (2–3x controls). The engine imagines;
  the LLM only renders skeletons into pitches. LLMs measurably stay inside the known (69–76% of their skeletons already existed).
- **What limits it:** representation. 20 coarse roles yield valid but bland skeletons. Same lesson as the substrate result:
  representation drives the gain. Next representation: capabilities as typed transformations of *user situations*
  (input state → output state), so a composition is a pipeline a user lives through, and novelty = a new partition of situations.
- **Adversaries can block invention:** the self-pairing rule (anti-gaming) made constants impossible, so halving was unreachable.
  Rule: every adversary also needs a test that legitimate inventions still pass it.
- **On the "Evolving Abstraction Model" (cognitive seed, Astra discussion):** the right framing, and EX NIHILO already is a weak
  version of it (programs are executable abstractions; sleep compression is concept formation; partitions are the native measure).
  The evidence so far says the cognitive core must earn each claimed capability with a sealed test: compression + adjacent
  possible earned depth (+1.02); learned weights did not (−0.06); lower substrates fail until the search can form constants
  and relate a thing to itself. Proposed order: (1) self-relating moves (x with f(x)) and constant formation, (2) transfer tests
  across universes (abstraction learned on series improves text), (3) learning mechanisms as inventions evaluated on unseen
  tasks (AutoML-Zero style), with the five requirements (transfer, recursive abstraction, self-improvement, representational
  autonomy, net efficiency) as preregistered gates.
