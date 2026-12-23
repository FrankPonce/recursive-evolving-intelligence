# EX NIHILO — Results

Every experiment that informs a claim, newest first within each section. **Verdicts are exactly what the preregistered rule
says.** "Dev" = development evidence (data seen while developing; suggests, never confirms). Raw files are under `results/`
(small JSON/logs versioned; SQLite campaign databases not). Protocol details: [METHODOLOGY.md](METHODOLOGY.md); lab notebook:
[`EXPERIMENTS.md`](../EXPERIMENTS.md).

## Summary table

| # | Question | Verdict | Key number |
|---|---|---|---|
| E1 | Does accumulation beat blind search on deep tasks? | **Confirmed** | +1.02 [0.74, 1.30] vs random; +0.50 [0.18, 0.84] vs random6 (50 seeds, 10k trials) |
| E2 | Do new distinctions keep growing (Heaps)? | **Confirmed** | exponent ~0.45 (portfolio) vs 0.17 (random); +0.12 vs random6; advantage only in programs > 6 operators |
| E3 | Learned operator arm helps? | **Not confirmed** (retracted) | −0.06 |
| E4 | Delayed-credit bandit helps? | **Not confirmed** (retracted) | −0.08 [−0.30, 0.12] |
| E5 | Positional primitives let it compose "when" concepts on real data (PowerCons)? | **Confirmed** | 5/5 seeds, +11.8 points top-5 alignment; representation, not search, drives it |
| E6 | Index/compare-only substrate: does it invent argmax/halving? (v1) | **Not confirmed** | 0/30 runs; diagnosed causes |
| E7 | Same, with the diagnosed causes fixed (v2) | invention **not confirmed** (blind search found argmax/argmin as often); usefulness **confirmed** | 4/5 seeds, +0.042 alignment |
| I-J | Idea content predicts hackathon prizes beyond effort? | H1 **confirmed, tiny** | atypical tech pairs 0.517 [0.502, 0.531] controlled; effort AUC 0.639 |
| I-G | Engine names, before an event, pairs that winners use? | G1 **not confirmed**; G2, G3 confirmed | adjacent 1.10 [0.99, 1.21]; beats copying past winners +0.157; conventional pairs used less by winners |
| I-T | LLM + certifier closer to winners than LLM alone (TreeHacks 2026)? | **Confirmed** (narrowly), **replicated** over 5 generations | +0.081 [0.004, 0.159]; 5/5 generations, mean +0.082 [0.017, 0.146] |
| I-F | Same on two events after the model's training cutoff? | **Not confirmed** | +0.052 [−0.012, 0.112], positive in 6/6 generations |
| I-I | Do winners build the engine's adjacent-possible combinations? Are its imagined combinations realized? | **Confirmed** (I1, I2) | 2.7× [1.19, 7.80]; realized 2–3× controls at 4/4 cutoffs |
| I-S | Situation-level loops; fresh-year replication of I1 | **Not confirmed** | pairs 6.3× [0.90, 11.6]; loops underpowered; role-new no better than control |
| T-V | Do LLM ideas stay inside the known? (measurement) | measured | 69–76% of Claude-only skeletons already built; 28–43% of titles repeat |
| L-P | Lifelong memory: does experience on other domains help unseen tasks? (**dev pilot**) | promising, **content not shown** | full@12 − none +0.92 [0.25, 1.67] deep; but − sham only +0.33 [−0.67, 1.33]; 12 seeds |
| S-P | Why do imported abstractions help? Scaffolding decomposition (**dev pilot**, branch explore/scaffolding) | knowledge > structure; **random scaffolding does not help** | remembered − matched random/inert/diverse/distance +0.75 [0.36, 1.16]; random − none −0.45; 20 seeds |
| CF-R | Is per-abstraction counterfactual credit measurable? (diagnostic) | **No** at feasible budgets | reliability ≈ 0 at 200/600/1,500-trial replays × 6 reps |
| LA | Library retention ablation: is library value additive, redundant or complementary? (**dev**) | full vs none **+0.85 [0.30, 1.35]**; convex-leaning, linear not excluded | 0/25/50/75/100%: 1.25/1.30/1.40/1.85/2.10 |
| H18-L | Do invented two-hole abstractions help on interaction tasks? (**dev**, branch explore/multihole) | **No**; hand-supplied binary primitives do | two-hole arms 0–0.05 of 10 vs hand +1.25 [0.85, 1.65] |
| BC | Does EX NIHILO beat a classic synthesis baseline at equal wall-clock? (**dev**) | **No — bottom-up enumeration dominates** | 60 s: enumeration 7/7 dev and 7/7 confirm deep tasks vs portfolio 1.6 / 1.1 |
| LE | Do libraries extend an enumerator beyond its exhaustive depth? (**dev**, Codex-authored tasks) | a remembered macro gave a shortcut on 1 of 12 tasks (a near-copy of the reference); arms not cost-matched (see corrections) | memory 1.00 (3/3 runs, generalises to hidden cases) vs 0 for all other arms at 180 s |
| LF | How much of an external curriculum (BIG-bench list_functions, 250) can each substrate express in a bounded search? | base **6**, +structure **32**, +numbers/logic 30, +structure+map/filter 36, **+numbers/logic+map/filter 43** | per-element (45) and conditional (41): still 0 (need longer element functions, closures over the list, indices) |

---

## Engine (synthetic tasks and real time series)

### E1 — Portfolio beats blind search on depth (confirmed)
Fresh deep-task panel written after development stopped, **by the same agent that built the engine** (the frozen protocol states this limitation; corrected 2026-12-01 after Codex review) (7 tasks proven to need > 3 operators), 50 seeds, 10,000 trials per arm.
Portfolio (blind + grounded + learned arms, sleep compression, adjacent-possible abstraction) solved +1.02 [0.74, 1.30] more
deep tasks than `random` and +0.50 [0.18, 0.84] more than `random6`. Named shallow tasks: parity with random at equal trials.
`results/confirm-*`, `examples/confirm.py`, `examples/confirm_panel.py`.

### E2 — Heaps' law of new distinctions (confirmed)
Held-out distinctions vs trials: portfolio keeps an exponent ~0.45; `random` saturates (~0.17). Versus `random6`, +0.12, but the
advantage lives in programs longer than 6 operators (could be depth or bloat). `results/heaps-2026-11-30`.

### E3/E4 — Learned arm and delayed credit (retracted)
Positive small-seed pilots (+1.0 to +1.4 deep on a dev panel; +0.5) did not replicate on sealed panels with 50 fresh seeds
(−0.06; −0.08 [−0.30, 0.12]).

### E5 — Representation drives real-data discovery (confirmed on PowerCons)
ItalyPowerDemand (dev): base operators found only rounding noise (→ resolution adversary). With generic positional primitives
(argmax, argmin, halves, rotate) the engine composed "when" concepts (e.g. hour of steepest evening rise); best alignment with
the held-out season 11% → 31%. PowerCons (preregistered): positional − base top-5 alignment +10.8, +8.3, +6.5, +15.3, +18.2
points (5/5 seeds; −3.5% → +8.3%); portfolio ≈ random6, so the gain is the representation. `results/confirm-substrate-powercons`.

### E6 — Lower substrate v1 (not confirmed, diagnosed)
Primitives: take, drop, at, index_of, quotient, less (no positional concepts), PowerCons, seeds 0–4, 6,000 trials. Invented
targets: 0 in all 30 runs (portfolio and random6); usefulness vs base −0.04. Causes: (1) no literals in the DSL + the self-pairing
adversary forbids `length(pair(x, x))`, so constants (and halving) were impossible; (2) two-input operators received the current
program only in their first slot, so `index_of(x, max(x))` was unreachable for blind search. Also found: random search did build
argmax as a *component* of larger programs; v1 only checked whole programs. `results/lower-substrate-2026-11-30`.

### E7 — Lower substrate v2 (fixes enabled for all arms)
`cosmos.SELF_RELATE` on for all arms (any-slot wrap; constants allowed under `length`), seeds 5–9, 6,000 trials.
**V1 (invention) NOT CONFIRMED**: argmax and argmin were invented as whole programs (`index_of(x, max(x))`) — portfolio in 5/5
seeds (7 inventions), but random6 in 5/5 too (10 inventions), so EX NIHILO did not beat blind search. Halving and rotation were
never invented by either arm, and no sleep abstraction captured a target. **V2 (usefulness) CONFIRMED**: index/compare
substrate − base top-5 alignment −0.016, +0.049, +0.056, +0.028, +0.094 (4/5, mean +0.042). Positional primitives given
outright still did best (+0.120). Reading: the fixes made two concepts reachable; reachability (substrate + move set) is what
mattered, not the search strategy — the same lesson as E5. Halving needs constant formation *and* a two-step composition
that neither search found in 6,000 trials. `results/lower-substrate-v2-2026-11-30`.

### Development pilots (not claims)
Instrument invention recovers gain/delay only with exhaustive observers; consilience-by-action failed. Two-engine market −0.70
deep (with retirement +0.25). Cross-engine physics +4.8 codebooks (n = 6). Retirement alone null. See EXPERIMENTS.md.

---

### L-P — Lifelong memory, development pilot (2026-12-01; dev evidence only)
`exnihilo/memory.py`, `examples/lifelong_pilot.py`, `results/lifelong-pilot-2026-12-01/`. Three lineages per policy built
memory over 12 episodes (1,500 trials each) on generated series/text/table domains. Tests ran on the original synthetic
roots (never seen by the lineages): 12 paired seeds, 3,000 trials. Deep = dev deep panels + spent confirm panel (dev data).

| arm (deep tasks @ 300 / 1,000 / 3,000) | mean | paired vs none @3,000 |
|---|---|---|
| none | 0 / 0.33 / 1.08 | — |
| full@3 (safeguarded, 3 episodes) | 0.17 / 1.08 / 1.67 | +0.58 [−0.42, 1.67] |
| **full@12** | 0.08 / 0.75 / **2.00** | **+0.92 [0.25, 1.67]**, 7+/1− |
| random selector, same store | 0.25 / 0.50 / 1.00 | −0.08; full − random **+1.00 [0.42, 1.67]**, 6+/0− |
| **sham@12** (random programs, same count/size/kind) | 0 / 0.17 / 1.67 | +0.58 [−0.17, 1.33]; **full − sham +0.33 [−0.67, 1.33]** |
| all@12 (carry everything, no selection) | 0 / 0.33 / 1.25 | +0.17; full − all +0.75 [0.00, 1.58] |
| unsafe@12 (popularity, no safeguards) | 0.17 / 0.50 / 1.42 | +0.33; costs **1.5× work per run** (176k vs 117k units) |
| raw@12 (recent abstractions, no consolidation) | 0.08 / 0.50 / 1.67 | +0.58 |

Reading (dev, 12 seeds, so treat as hypotheses): (1) safeguarded memory beat no memory on deep tasks, and selection
mattered: random picks from the *same* store did nothing, carrying everything did little. (2) **The sham control was
not beaten**: random programs of equal size also helped (+0.58), so "the remembered content causes the gain" is not shown;
part of the effect may be extra library entries reshaping search. This is the decisive contrast for the sealed test
(PREREG_MEMORY M2) and needs ~50 seeds. (3) No negative transfer on the shifted suite (distinctions: full@3 +3.8
[0.75, 7.1]; all arms ≥ −0.5), but that suite was not designed to mislead. (4) Native distinctions did not track deep tasks
(full@12 +3.8 [−3.0, 10.7]). (5) **Cost**: a safeguarded lineage spent ~6.0M work units for 12 episodes. Only 29% was the
runs themselves: 31% was the control lineage and 40% the counterfactual replays. full@3 reaches none@3000's deep level by
~1,000 trials, saving ~85k units per use, so its ~1.2M-unit experience breaks even after ~14 uses. full@12 needs far more.
(6) Coalitions: targeted-pair synergy −0.38 vs random +0.33 (descriptive, 19 pairs): no sign that co-usage finds
complements. (7) Store after 12 episodes: 377 entries, 128 active, 249 dormant (mostly capacity/diversity caps), only 30
counterfactually tested; credit coverage is the bottleneck. 258 entries were re-derived by the memory-free lineage and 25
were questioned.

### S-P — Structural scaffolding decomposition (2026-12-01; dev pilot, branch `explore/scaffolding`)
Question raised by L-P's sham result (Astra): do imported abstractions help through structure (sampling, shortcuts,
accessibility) rather than knowledge? `exnihilo/scaffold.py`, `examples/scaffold_pilot.py`,
`results/scaffold-pilot-2026-12-01/`. Seven libraries per seed, all matched to the causal arm's (kind, size) profile
(12 entries), 20 paired seeds, 3,000 trials, fresh experience lineages. Deep = dev deep + spent confirm panels.

| arm | deep @3,000 | library use (share of trials) | accessibility gain | prep s |
|---|---|---|---|---|
| none | 1.75 | — | — | 0 |
| inert (each entry ≡ one base op) | 1.65 | 9.4% | 0 | 2.6 |
| random | 1.30 | 4.6% | 7.7 | 0 |
| diverse (max operator distance) | 1.70 | 5.6% | 10.5 | 0.5 |
| distance (max unreachable partitions) | 1.05 | 7.1% | **50** | **31.9** |
| experience (random store entries) | **2.20** | 7.5% | 18 | 0 |
| causal (memory.select) | 2.15 | 7.5% | 35 | 0 |

Paired contrasts (equal trials; equal seconds and equal work agree unless noted): inert − none −0.10 [−0.90, 0.70]
(sampling change alone: nothing); random − inert −0.35 [−1.05, 0.35]; distance − random −0.25 (equal seconds −1.00
[−1.50, −0.55]: its preparation costs as much as the whole search); diverse − random +0.40 [−0.30, 1.05];
**experience − random +0.90 [0.15, 1.60]** (15+/4−; also at "equal seconds" and equal work, but see the censoring correction below); causal − experience
−0.05 [−0.90, 0.85]; causal − none +0.40 [−0.50, 1.30]; experience − none +0.45 [−0.30, 1.20]. Pooled: remembered
(experience, causal) − matched non-remembered (random, inert, diverse, distance) **+0.75 [0.36, 1.16]**.
Across all 140 runs, accessibility gain does not predict deep tasks (r = −0.02), and neither does library use (r = 0.07).

Reading (dev): (1) **The L-P sham effect did not replicate**: random structure gave −0.45 vs none here (L-P: +0.58).
Both are within noise, so "scaffolding without knowledge" has no support yet. (2) **Remembered abstractions beat matched
non-remembered ones**, also at equal wall-clock and equal work. Experience carries something that random, diverse and
accessibility-targeted structure does not. (3) Causal valuation adds nothing over random picks from the store, consistent
with CF-R. (4) The accessibility measure as defined (partitions beyond 2-operator base reach) is not the mechanism. The
arm that maximised it did worst. (5) Memory vs none is positive in both pilots (+0.92, +0.45) but its CI includes 0 here;
deep-task counts have SD ≈ 1.5 per run, so ≥ 50 seeds are needed.

### CF-R — Reliability of per-abstraction counterfactual credit (2026-12-01, `examples/cf_reliability.py`)
Leave-one-out replays from a warm-started state with 12 remembered abstractions, 6 independent replicates (common random
numbers within a replicate), native distinctions. Reliability of entry means (two-way entry × replicate ANOVA) at replay
length 200 / 600 / 1,500 trials: **−0.24 / 0.11 / −0.90** (enabling); instrumental −0.41 / 0.31 / −0.38. In the pilot
stores (88 entries with 2 tests each), between-entry variance of credit equals what noise alone predicts. Cheap main-run
signals do not predict credit (r = 0.0–0.1); the free re-derivation count does slightly (r = 0.31). **Conclusion: on this
substrate, removing one abstraction out of 12 has no effect measurable above search divergence at feasible budgets.** The
default counterfactual selector has been ranking on noise, which explains causal ≈ experience. Value appears to be
collective (S-P (2)) rather than located in individual entries. Next: estimate credit with randomised subset designs
(remove random halves of the library across many runs; every run informs every entry, as in group testing or Shapley
sampling), or by pooling over episodes as HGM aggregates over clades (PRIOR_ART.md). Do not build cheaper versions of an
estimator that measures nothing.

### LA — Library retention ablation (2026-12-01; dev, `examples/library_ablation.py`, branch explore/scaffolding)
Per seed, the 12-entry remembered library (causal selection from the S-P stores) with a random fraction kept (2 random
subsets per seed and fraction), or kept + refilled with random programs of the same kind and size. 20 seeds, 3,000 trials.
Deep tasks at 0 / 25 / 50 / 75 / 100% kept: **1.25 / 1.30 / 1.40 / 1.85 / 2.10**; full vs none **+0.85 [0.30, 1.35]** (third
dev pilot with memory > none). Midpoint − linear −0.28 [−0.65, 0.10]: convex-leaning (value arrives with the last
entries), which argues against substitutability (that would be concave); complementarity and a size threshold remain
possible. Random refill vs keep: +0.38 [0.00, 0.75] at 25%, +0.25 at 50%, −0.03 at 75%. Size matters a little for small
libraries, but content dominates (25% remembered + 75% random = 1.68 < full remembered 2.10).

### H18-L — Two-hole abstractions (operator invention, 2026-12-01; dev, branch `explore/multihole`)
Kernel made arity-generic: abstraction parameters are hole leaves (`['hole1']`, ...), entries carry `input_kinds`, and
`max_holes` caps invention (default 1: a 400-trial portfolio run has the same state hash as before). Sleep can invent
two-hole templates by anti-unification-lite over the corpus (selectors: affordance, compression) or random well-typed
templates. Also found and fixed (opt-in `strict_redundant`) an adversary gap: `render` or self-pairs hidden behind a
library call. Dev panel: 10 interaction tasks (two computed substructures related by a binary operator; no program of
≤ 3 operators solves them). 20 seeds, 3,000 trials:

| arm | interaction (of 10) | dev deep | binary entries | trials using them |
|---|---|---|---|---|
| unary (incumbent) | 0 | 1.15 | 0 | — |
| two-hole, affordance | 0 | 1.15 | 14 | 7.8% |
| two-hole, compression | 0.05 | 0.90 | 26 | 10.6% |
| two-hole, random templates | 0 | 1.65 (+0.50 [−0.30, 1.30]) | 38 | 8.2% |
| hand-supplied binary primitives (size gap, sum gap, shared count) | **1.25 (+1.25 [0.85, 1.65], 15+/0−)** | 1.25 | — | — |
| random6 | 0 | 0.30 | — | — |

**Not supported.** Invented binary abstractions did not help, and the selected templates are mostly packaging
(`pair(length(hole1), input)`). Diagnosis: compression can only abstract what search already proposes, and two-branch
programs (`subtract(length(a), length(b))`) are almost never proposed. Hand-supplied generic binary primitives help a
lot, which is the E5/E7 lesson again: the bottleneck is *proposing relations between two derived values*, not compressing
them. The panel also showed a floor effect (0/10 for every engine arm). Next: a proposal move that relates two derived
bank programs through a binary operator (as `self_relate` did for one), a packaging adversary for templates (pure
`pair`/`concat`/`zip` of hole and input), and an easier interaction panel before any sealed test. Halving was not run
(PowerCons data is outside the worktree); it remains a regression diagnostic.

### BC — Strong baseline at equal wall-clock (2026-12-01; dev, `examples/baseline_compare.py`)
After Codex's review (D5, D6): each arm runs to a wall-clock budget; typed bottom-up enumeration with observational
equivalence on the roots' training inputs (`examples/enumerate_baseline.py`, task-free like the engine) is added as a
classic-synthesis baseline. Measured with the new discovery profiler (`exnihilo/profiler.py`). Portfolio and random6:
10 seeds; enumeration is deterministic (3 timing replicates).

| budget | portfolio dev / confirm deep (of 7) | random6 | **enumeration** | valid proposals/s (P / R6 / E) | non-novel valid share (P / R6 / E)* |
|---|---|---|---|---|---|
| 10 s | 0.7 / 0.4 | 0.1 / 0.1 | **5 / 4** | 165 / 378 / 1,707 | 0.74 / 0.73 / 0.42 |
| 30 s | 1.3 / 1.1 | 0.8 / 0.8 | **7 / 6** | 113 / 330 / 1,051 | 0.73 / 0.80 / 0.39 |
| 60 s | 1.6 / 1.1 | 1.3 / 0.9 | **7 / 7** | 70 / 253 / 1,059 | 0.73 / 0.83 / 0.45 |

Distinctions at 60 s: portfolio 83, random6 170, enumeration 633. **Reading:** on this substrate and these panels, a
classic exhaustive enumerator reaches every deep task (4–5 operators) within a minute; EX NIHILO does not. The sealed E1
claim stands as stated (portfolio > random/random6 at equal *trials*), but at equal *time* its edge over random6 is small
(+0.3 dev / +0.2 confirm, dev data), and it is far behind classic synthesis. The portfolio also slows down as runs grow
(valid/s 165 → 70) because the per-trial novelty check scans all past trials, which is an engineering defect. It wastes 73% of
valid proposals on known behaviours. Any EX NIHILO advantage has to be shown **beyond exhaustive depth** (≥ 7–8
operators, larger operator sets, real data), where enumeration explodes. The natural next design is enumeration as the
proposal engine with sleep/memory abstractions extending its reachable depth (the DreamCoder / Stitch / BUSTLE recipe),
tested on panels deliberately deeper than the enumerator's exhaustive limit.

### LE — Library-augmented enumeration beyond exhaustive depth (2026-12-01; dev, `examples/libenum_pilot.py`)
Design from Codex (D7) and Astra (step 1 of SI1). Dev family `research/tasks/deep-dev-v1.json`: 12 tasks authored by
Codex from `research/task_spec.md`, 6 visible + 6 hidden cases each. Certificate on the visible inputs: levels ≤ 5 are
exhausted with no solution for 11/12 tasks; task #3 has a 6-operator solution; ≥ 7 is not certified
(`research/tasks/deep-dev-v1.validation.txt`). One enumerator in every arm; libraries learned inside the budget;
4 workers, shuffled; witnesses saved. Remembered library = memory.POLICY selection (12 macros) from a lineage store built
on *other* domains (acquisition 285 s / 6.2M work units, **not** charged inside the budget).

| arm | solved @60 s (visible / hidden) | solved @180 s | completed levels @180 s |
|---|---|---|---|
| plain enumeration | 0 / 0 | 0 / 0 | 5 |
| + compression library (own discoveries) | 0 | 0 | 4 |
| + adjacent-possible library (own discoveries) | 0 | 0 | 3, 0, 0 |
| + sham library (random, matched sizes) | 0 | 0 | 0–3 |
| **+ remembered library (other domains)** | **0.67 / 0.67** (2 of 3 runs) | **1.00 / 1.00** (3 of 3) | 4 |
| EX NIHILO portfolio | 0 | 0 | — |

The one solve: task `cell-spectrum` (reference `reverse(sort(values(histogram(flatten(values(columns(x)))))))`, 7
operators). The remembered macro `values(histogram(reverse(flatten(flatten(x)))))` (a multiplicity profile of nested
items, learned on table/list experience) makes it a level-5 program, `reverse(sort(M(values(columns(x)))))`, which the
enumerator reaches. Without it, plain enumeration completes level 5 and does not solve the task.
**Reading (dev, n = 1 task):** this is the first observation of the mechanism the vision needs: a remembered abstraction
extending what systematic search can reach beyond its exhaustive depth, transferring from other domains and
generalising to hidden cases. Libraries learned from the enumerator's *own undirected* discoveries are packaging
(`concat(x, adjacent(x))`) and cost levels without making tasks reachable, which supports SI1's premise that libraries
need pressure (problems) to be useful. Limits: one task, one store, acquisition cost not charged (285 s > the 180 s
budget; break-even needs ≥ 2 uses), floor effect on 11 tasks (these tasks are beyond every arm at 180 s), memory store
from a single lineage. Next: SI1 frontier curriculum (does problem-pressure produce libraries like the remembered one?),
longer budgets or intermediate-depth tasks to lift the floor, several independent stores.

**Codex blind review of LE (2026-12-01), accepted:** (1) the witness is a **near-copy** of the reference: its extra
`reverse` and `flatten` are inert on scalar cells, so this is reuse of a conveniently matching subroutine, not broad
transfer; (2) arms were not matched: memory got 12 macros immediately, while learning arms got at most 8 after spending 30% of the
budget; sham was matched to the adjacent library, not to memory; with acquisition (285 s) the memory run is about 465 s
end-to-end; (3) "break-even after 2 uses" is not estimated (plain enumeration's time-to-solve was never measured);
(4) a nominal 180 s adjacent run took 209 s (learning has no deadline check), and its "0 completed levels" excludes the
5 levels of phase 1; (5) OE uses 5 generic training inputs per root, so macros also change which representatives survive;
certification excludes programs removed by `redundant`; (6) the source store's path and hash were not in the protocol.
**Corrected reading:** a remembered macro produced a real shortcut on one task. "Only remembered abstractions work" and
"libraries need problem pressure" are **not supported** by this pilot; SI1 proceeds as exploratory development with
intermediate-difficulty tasks, ablation of the winning macro, matched library sizes and costs, and independent stores.

### LF — Expressibility of an external curriculum (2026-12-01, `examples/list_functions_reach.py`)
BIG-bench `list_functions` (Rule, Piantadosi & Tenenbaum; 250 functions over lists of 0-99, 32 examples each;
Apache-2.0; canary-marked: never used for LLM training). Exact OE enumeration on each function's own inputs, 10 s each
(at least 3 completed levels for every function): **6 of 250 functions are expressible** (3 in c001-c100, 3 in c101-c250;
operators 1, 1, 1, 3, 3, 4). The rest need what the language lacks: first/last element, singleton lists, take/drop,
small constants, conditionals, map/filter/fold. **Reading:** "teaching" EX NIHILO with an external curriculum is
meaningless until the language can express the curriculum. The next substrate step (generic primitives or
higher-order abstractions) can be measured directly as the fraction of these 250 functions it makes expressible and learnable.

**LF substrate increments (2026-12-01, `examples/substrates.py`, `results/list-functions-2026-12-01/`):** exact OE
enumeration on each function's own inputs, 10 s each; outcomes are "solved" (demonstrated program) or "exhausted-L" (no
program of at most L operators, not proof of inexpressibility). base: 6 solved (L = 3 for the rest); **A1** (+10 structure primitives:
head, last, tail, init, singleton, take, drop, nth, cons, snoc): **32** (19 in c001–c100; solutions of 1–3 operators);
A2 (+ constants 0–9, multiply, modulo, max, min, product; 25 added): 30; A3 (+ greater, even, if; 29 added): 30. More
primitives cost depth (completed levels fall from 3 to 2), which cancels their expressivity at this budget. By required
capability (keyword categories from the published descriptions; A1 / A3): position 18/135, 17/135; constants 8/137, 11/137;
aggregates 7/62 both; **per-element 1/45, 0/45; conditional 0/41, 0/41**. Reading: the next substrate step is
higher-order (computations passed to `map`/`filter`/`fold`), and depth must come from learned or taught libraries, not from
more primitives. Spec: docs/GENESIS.md.

**LF with higher-order operators (2026-12-01):** opt-in kernel support `cosmos.HIGHER` (first argument is a function body
whose `["input"]` is the element; substitution never enters it; empty by default, state hash unchanged `b81daa0b…`).
`h_map` (number→number) and `h_filter` (number→bool) with element functions from a pool built by exact enumeration over
0..99 (≤ 3 operators; 53 + 28 functions; one-time substrate cost ≈ 5 s per process, not charged per task). Coverage at 10 s:
**A1+HO 36**, **A3+HO 43** (A1 32, A3 30). Per-element and conditional categories stay at 0. Reasons, from the task
descriptions: element functions need > 3 operators (e.g. "2M − 10"); predicates must refer to the rest of the list
("larger than any preceding element", "remove the smallest"), which needs closures; some need indices. **This is a better
human-designed substrate (progress kind 1), not learning.** The interesting next result would be Genesis discovering
reusable higher-order mechanisms we did not give it.

**Where the portfolio's time goes (cProfile, 6,000 trials, seed 42, 2026-12-01):** `sleep` takes **59%** of wall time
(27.2 of 46.3 s; it rebuilds the corpus from all past trials every 25 trials, so its total cost grows quadratically), `fit_model`
14%, JSON serialisation (`dump`) 25% across all callers. The per-trial novelty scan was *not* the bottleneck: removing it
(identical state hash `b81daa0b…` at 3,000 trials) changed 6.56 s to 6.54 s. Codex was right that the profiler's diagnosis was
overstated. **Sleep runs outside the work meter**, so every "equal work" comparison so far undercharged the portfolio;
only wall-clock budgets count its full cost.

**Codex blind review of BC (2026-12-01), accepted:** (1) the panels favour this enumerator structurally: all 14 reference
programs are unary chains of 4–5 operators, and the enumerator expands unary extensions first; (2) "exhaustive depth" is
not established: observational equivalence on 5 training inputs per root discards programs that differ elsewhere, and
the reported level 5 includes an interrupted level; (3) timing ran 18 workers with jobs grouped by arm, without
recorded worker configuration or fingerprints, so contention is an uncontrolled factor; (4) *the "redundant share"
(1 − novel/valid) includes structurally rejected outputs (constants, adversary rejects) in the portfolio, which the
enumerator filters before logging. The corrected enumeration share at 60 s is 45%, not 40%. The profiler does not isolate
the cost of the novelty scan. (5) "Solved" = matching 6–7 cases; witnesses were not saved. The BC result stands as "a large
win for systematic enumeration on these panels", not general search superiority. Required design for the next
comparison (adopted): one optimized enumerator in every arm (no library / compression / adjacent-possible / sham /
experience memory), independently authored task families frozen before tuning, minimum *expanded* sizes, saved witnesses,
fresh hidden cases, randomised isolated timing, all learning and memory costs charged.

**Corrections after Codex review (2026-12-01, `research/codex_outbox.md`), applying to S-P, LA and H18-L:**
(1) **"Equal seconds" is censored.** Every run stops at 3,000 trials; the analyses truncate trajectories at a reference
arm's time but never give a faster arm more trials. "Holds at equal wall-clock" therefore only means "no arm was much
slower". Real equal-time tests must run each arm to a time budget. (2) **Trial reward is novelty of serialized-output
signatures per root**, not partitions; partitions govern sleep's abstraction choice. The search reward is therefore not
fully encoding-invariant (adversaries cover the known exploits). (3) H18-L: the hand-supplied primitives also create
**depth shortcuts** (`d_size_gap(x, unique(x))` solves three tasks in 2 operators; the ≤ 3-operator validity check covered
base operators only), and 88% of hand successes come from two tasks (keys-minus-rows 14, duplicate-count 8), so "+1.25"
mixes representation and depth. The "proposal move" partly exists already (`wrap` fills a binary operator's second slot
from the bank), so the first step is to instrument how often two *derived* arguments are proposed. Tasks have only 6
examples, and related tasks share inputs. All-zero arms with CI [0, 0] do not show equivalence. (4) LA: the 20 seeds reuse
**3 source stores**, so the effective sample size for library content is smaller than 20.

---

### H28-v1 — Seed competition, initial performance (2026-12-01; one-shot on a sealed family; not preregistered)
Spec `research/seed_spec.md`; seeds frozen before the family existed (`research/seeds/hashes.json`, commit d820b7f);
family `h28-sealed-v1` authored by Codex in an isolated folder without seeds (30 integer-list tasks, 10 each with 4–5, 6–7,
8–10 operators; validity checked by aggregates only; sha256 13ac363d…, commit b7e9062). Exact OE enumeration, 20 s per
task, 6 workers, shuffled order; answer = first program matching the 8 visible cases, scored on 8 hidden cases.
`results/h28-v1-2026-12-01/sealed.json` (aggregates + anonymous per-task outcomes only).

| seed (entries) | hidden-correct / 30 | by band 4–5 / 6–7 / 8–10 | paired vs empty |
|---|---|---|---|
| empty (0) | 1 | 1 / 0 / 0 | — |
| Astra (32) | **3** | 2 / 0 / 1 | +2 [0, +5], 2 wins, 0 losses |
| conventional, Codex (31) | **3** | 3 / 0 / 0 | +2 [0, +5], 2 wins, 0 losses |
| Opus (17) | 2 | 2 / 0 / 0 | +1 [0, +3] |
| discovered, EX NIHILO memory (32) | 1 | 1 / 0 / 0 | 0 |

**Verdict: floor effect; no seed shown better than empty.** 25/30 tasks were solved by no seed; even the 4–5-operator band
was mostly out of reach (empty 1/10). Every visible-case solution was also hidden-correct (no overfitting). Astra solved the
only 8–10-operator task. EX NIHILO's own remembered library added nothing (it was learned on other domains and is mostly
untested entries). Reading: at 20 s, what limits the learner is search depth in this substrate, not which 17–32 entries it is
given; the competition between vocabularies cannot show up until the learner reaches more of the family. The sealed family is
now spent for v1. Next: v2 (capacity to improve) needs a budget/family where the empty seed is off the floor, or longer
budgets (pre-declared).

**Secondary: BIG-bench list_functions** (250 public functions, 16 visible / 16 hidden examples, 10 s, 6 workers;
`results/h28-v1-2026-12-01/list_functions.json`; designers had not looked at these tasks, but they are public):

| seed | hidden-correct / 250 | paired vs empty [95% bootstrap] | wins / losses vs empty |
|---|---|---|---|
| empty | **57** | — | — |
| conventional (31) | 54 | −3 [−10, +4] | 5 / 8 |
| Opus (17) | 51 | −6 [−15, +3] | 7 / 13 |
| Astra (32) | 41 | **−16 [−25, −8]** | 2 / 18 |
| discovered (32) | 31 | **−26 [−36, −17]** | 0 / 26 |

**Every seed made the learner worse on balance; the more entries and the less general, the worse.** Each seed solves some
tasks the empty seed cannot (union of all seeds 69 vs empty 57), but the extra branching at every level costs more than the
shortcuts give at a 10 s budget. This is Opus's design rationale ("every entry widens every level") confirmed, and the same
lesson as A2 < A1 (LF) and the HD1 retrospective smoke tests. Not comparable to LF's 43/250 (different harness: LF reported
its own coverage protocol). Implication for H28-v2 and for Genesis: a library must be *selected per task or per level*
(conditional access, cost-aware scheduling), or its value cannot exceed its branching cost; giving more knowledge is not
the same as giving useful knowledge.

### HD1 — Hidden technological dependencies, Cosmos track (2026-12-01; dev pilot, `examples/hidden_deps.py`)
Design docs/COSMOS.md §3 with Codex's revisions. Boolean universe (exact truth tables, NAND wiring, tree gate cost),
n = 3–6 inputs, dev target list modelled on Arthur & Polak's needs (10 targets; 3 for n = 3), archive cap 400, 20 s per run,
6 reps (enumeration deterministic, 1 run), 6 workers. Legitimacy tests `tests/test_hidden_deps.py`.
`results/hd1-2026-12-01/targets.json`, `retro.json`.

**(a) Hidden targets reached (mean / 10):**
| n | enumerate | random | novelty | compression | affordance | portfolio | exact (B1) | Arthur–Polak (B2) | needs-visible |
|---|---|---|---|---|---|---|---|---|---|
| 3 | 3/3 | 3/3 | 3/3 | 3/3 | 2.5/3 | 3/3 | 0 | 0 | 0 |
| 4 | 9 | **9.7** | 1.0 | 3.0 | 3.5 | 4.3 | 0 | 0.3 | 0.5 |
| 5 | **6** | 0.3 | 0.3 | 1.0 | 0.2 | 0.3 | 0 | 0.2 | 0.5 |
| 6 | **5** | 0 | 0 | 0.3 | 0 | 0 | 0 | 0.2 | 0.3 |

**(b) Retrospective objectives** (Astra's variant): phase 1 purpose-free for 20 s; each arm exports its own top 16 entries
(no target information); archive frozen; phase 2 reveals 20 independent objectives (random NAND circuits, filtered to need
> 4 gates from the inputs) and runs exact enumeration from the exported archive for 10 s.
| n | none (inputs only) | enumerate (cheapest 16) | compression | novelty | affordance | random | portfolio |
|---|---|---|---|---|---|---|---|
| 4 | 20 | 20 | 20 | 20 | 20 | 20 | 20 (all: ceiling) |
| 5 | **20** (0.6 s) | 20 (2.2 s) | 15.7 | 13.7 | 13.7 | 14.2 | 13.7 |
| 6 | **19.7** (9.6 s) | 18.8 | 7.5 | 5.5 | 5.3 | 4.8 | 4.5 |
(seconds = censored total time over 20 objectives, unsolved counted as 10 s.)

**Verdicts (development).** (1) **Purpose-free selection did not beat strong enumeration; its disadvantage grows with the
universe** (n = 5–6: enumeration 5–6 targets, every archive arm ≤ 1). Astra's hoped-for pattern (enumeration wins small,
loses large) did not appear in this universe. (2) Target-aware controls failed almost completely (≤ 0.5), consistent with
Lenski et al.: without rewarded intermediates, deep functions are not reached; Arthur–Polak partial-match retention did not
rescue them here. (3) At n = 4 random archive churn beat every selective purpose-free arm and matched enumeration: the
selectors' bookkeeping (eviction, open-score sampling) cost more proposals than their selection earned. (4) **No exported
archive created option value**: every purpose-free archive made later objectives *slower* than bare inputs (branching cost),
the same pattern as H28 (list_functions: every seed worse than empty). Caveats: objectives are random circuits, which plain
enumeration from the inputs is naturally suited to; phase 2 gives every exported entry level-0 access with no cost-aware
scheduling; tree cost (no sharing); the Cosmos portfolio here is a re-implementation of its selection principles, not the
kernel. **Lesson across Genesis and Cosmos today: knowledge has a branching cost; value requires conditional or scheduled
access, not just possession.** Next mechanism to test (pillar III/RQ4): cost-aware access (archive entries tried with a
budget share or by learned priority) vs level-0 access, on both H28 and HD1.

### CA1 — Controlling the cost of accumulated knowledge (2026-12-01; dev, spent data)
`examples/ca1.py` (list_functions, archive = union of the 4 frozen H28 seeds, 108 entries; learn/eval split by task-id hash,
122 eval tasks, 10 s); `examples/hidden_deps.py ca` (HD1 archives). Paired vs the run's own empty control.
* **list_functions:** empty 25; unrestricted archive 19 (−6 [−13, 0]); random rotating subsets 16 (−9 [−15, −4]); random
  fixed 6: 23; relevance-selected 6 (visible examples): 25 (0); finishing step: 23; 65/35 portfolio: 25 (0);
  **priced at operator count 28 (+3 [0, +7], 3 wins / 0 losses)**; **historical utility top-6 28 (+3 [0, +7], 3 / 0)**;
  price 2: −2, price 4: 0 (own control 24).
* **HD1 archives (n = 5, 6):** level-0 access 3.3–13.3 / 20 vs bare inputs 19.3–20; price 2, price 4 and protected
  portfolio all ≈ bare inputs. **Access control removes the harm; these archives add nothing** (their content is not useful
  for random-circuit objectives).
* Mechanism measured: in 10 s the empty seed completes search level 3 on 237/250 list functions; seeds except conventional
  complete only level 2 (conventional reaches 3 on 45). A library costs a whole level of depth (Codex's level-size model).

### CA2 — Knowledge quality × task structure (Astra's 2×2; 2026-12-01; dev, generated families)
`examples/ca2_diag.py`: 8 hidden random concepts (4–5 nodes); related tasks = compositions of two concepts (+ wrapper);
unrelated = random programs of matched size; oracle library = the concepts; learned library = compression of solutions to
40 easy training tasks (plain enumeration, 10 s each; acquisition ~1–2 min, reported separately). 40 + 40 tasks, 10 s.
Seed 1 on the laptop; seeds 2–6 on GitHub Actions (2-core runners), each seed a separate job with its own control.

| vs empty, per 40 tasks (mean over 6 seeds [bootstrap over seeds]) | related | unrelated |
|---|---|---|
| oracle, unrestricted | +31.2 [+26.2, +36.0] | +2.8 [+1.0, +4.8] |
| oracle, protected portfolio | +27.2 [+23.5, +30.5] | +3.5 [+2.3, +4.5] |
| **learned, unrestricted** | **+11.2 [+8.8, +13.5]** (every seed: +12, +11, +8, +16, +7, +13) | +1.0 [−1.2, +3.2] |
| learned, protected portfolio | +6.7 [+5.3, +8.0] | +1.5 [−0.2, +3.5] |

**Verdict (development): the search architecture can exploit good knowledge (oracle), and the system learns useful
knowledge from its own experience where tasks share structure (positive in all six seeds), without average harm on unrelated
tasks.** The learned library captures ~36 % of the attainable gain. Caveats (Astra): related tasks are built to favour
reuse (positive control, not breadth); unrelated tasks may share substructures by chance; acquisition costs are outside
the per-task budget.

### DC — DreamCoder-lite and bootstrapping by learned inverse laws (2026-12-01; dev, CA2 families)
`examples/dreamcoder_lite.py`: wake (solve unsolved training tasks) → abstraction (compression) → grammar fit (every
production priced 1/2/3 levels by frequency in solutions; DreamCoder's mechanism for keeping search narrow). Seed 1.
* Forward only: training stalls at 26/40 (rounds 2–3 add nothing; the library captured variants of about half the
  concepts). Related +11 [+5, +17] (library + prices), **prices alone +5 [+1, +9]** (knowledge that narrows search);
  unrelated −12 [−19, −6] without protection (learned priors are bets on the distribution); racing recognition keeps +11
  with −5 on unrelated; portfolio +7 / −2.
* **With learned inverse laws and backward solving (`--bidir`):** the system tests every pair of list steps for
  g(f(x)) = x on random lists (laws are discovered, not given) and, when a pair is valid on the visible outputs, solves the
  easier task x → g(y). Training solved 31 → 38 → 38/40 over rounds (the forward-only run of the same seed records
  26 → 26 → 26; different runs). Compression produced `reverse(snoc(reverse(x), k))`, i.e. prepend-a-constant as a *unary*
  library step, for which law discovery then found the inverse `tail`. **Correction (Codex review 2026-12-01):** prepend
  already exists in the substrate (`d_cons`, binary); the library made it available as an invertible unary step
  (improved accessibility, not invention). Within the bidir run, backward solving at evaluation adds only **+3** (23 vs
  20, 3 wins / 0 losses); the rest (+17 [+11, +23] vs empty) comes from the library trained with backward solving.
  Library growth and grammar change together between rounds, so **a causal developmental loop is NOT established**.
  **Decisive control (`examples/loop_control.py`, seeds 1, 7, 8, 2, 3): one shared round 0, then three continuations whose
  jobs share one worker pool.** Training solved after 2 more rounds, grown laws / base laws only / no backward solving:
  27/27/27, 30/30/**33**, 38/38/38, 39/39/39, 28/29/**31** (round 0: 24, 19, 23, 33, 18). **Solves that used a law learned
  from the library: 0 in every seed.** Verdict: the developmental loop (knowledge → new law → more learning) is **not
  supported**; bootstrapping is real but comes from the growing library and grammar (DreamCoder's mechanism: +3, +14, +15,
  +6, +13 training tasks with plain forward search); backward solving helps only before a library exists and slightly hurts
  afterwards (budget split). Also: separate runs at 10 s per task differ by up to 10 training solves at round 0 under
  different machine load, so cross-run comparisons of absolute levels are invalid (lesson recorded). Prior
  art: DreamCoder (iterative library learning), FlashMeta (inverse semantics for backward synthesis). Also: acquisition
  (~54 s) and solution scanning are outside the per-task timer; laws are finite-sample hypotheses (40 random lists).

### C — Experimental imagination (Genesis hypotheses, Cosmos experiments; 2026-12-01; dev)
`examples/imagination_queries.py`: Genesis keeps every program consistent with the visible cases; per round a policy picks
an input (random, max-entropy discriminating, or invented by mutation), an oracle answers, hypotheses are filtered.
**Null, with a clear reason:** with 2 visible cases the simplest consistent hypothesis was already correct whenever the
truth was representable (12/40); with 1 visible case, a single query of *any* kind (random included) identified all 12.
Competing programs here disagree on almost every input, so discrimination has nothing to add. v2 needs hypotheses that
differ only on rare inputs (thresholds, conditionals, edge cases), the situation of industrial diagnosis.
**v2 (threshold family) — harness bug found by Astra (static code audit), confirmed and fixed.** The earlier v2 runs are
INVALID: deduplicating predicates by filtering one 100-element list exhausted the interpreter's 256-node fuel for 27 of
28 predicates (confirmed: `ValueError: expanded fuel`), collapsing them into one `!err` signature (H0 = 1 in 24/24 tasks).
Fix: per-value signatures over 0..99 (one call per value), undefined predicates rejected, ONE frozen predicate pool shared
by generator and workers; harness tests `tests/test_imagination.py` (truth in hypothesis space for every task, ambiguity
kept, positive entropy, distinguishing input eliminates the wrong neighbour) pass. **Valid result (24 tasks, truth in H0
24/24, up to 12 competing hypotheses):** identified tasks after 0/1/2/3/4 queries, 1 visible example: random 4/8/8/8/9;
**Cosmos discriminating (max entropy over a pool of example lists) 4/9/14/14/15**; invented by random mutation identical;
best single number `[v]` (strong baseline) 4/7/9/16/19. Paired: discriminating − random **+6 [+2, +10] at 2 queries (6 wins,
0 losses)**, +6 [+1, +11] at 4; with 2 visible examples +7 [+3, +12] and +6 [+1, +11]. The single-number baseline overtakes
by 4 queries (+4 [0, +9]): the pool runs out of discriminating inputs and random mutation does not invent them. **Verdict
(development): first positive Genesis–Cosmos interaction, but its mechanism is classic active learning (max-entropy
query selection; no novelty claim).** Next: invent distinguishing inputs directly (search for an input on which surviving
hypotheses disagree) and beat the single-number baseline.

### PR — Pruning audit (Astra, 2026-12-01; dev, spent list_functions split)
`cosmos.redundant` (an anti-reward-hacking rule from Cosmos) rejects every [op, q, q] (x*x, x+x, concat(x, x)) inside the
enumerator. New opt-in `libenum.Enumerator(prune='semantic')` relies on observational equivalence alone (default stays
historical, so past results reproduce). Plain enumeration, 122 held-out list functions, 10 s, one shuffled pool:
novelty pruning 28, semantic pruning 28, 0 wins / 0 losses (`examples/prune_pilot.py`, `results/prune-2026-12-01`).
The rule is semantically unjustified for synthesis but not a measured bottleneck here.

### CA2-C — CA2 confirmation on an independently authored, sealed family (PREREG_CA2.md; 2026-12-01) — **CONFIRMED**
Family `ca2-sealed-v1` (198 programs: 8 concepts, 40 training, 5×30 evaluation) written by Codex in an isolated folder
(spec + language code only), sha256 `cba2464c…` committed before evaluation (172f877); contents never viewed by Claude;
runner frozen before the family existed; one run (`results/ca2-confirm-2026-12-01/result.json`). All 198 programs valid.
Training: 21/40 solved, library 7 entries, acquisition 42 s (0.28 s per evaluation task amortised).
**Primary (shared + novel, 60 tasks): learned − empty = +9 tasks = +15.0 pp, 95 % bootstrap [+4, +15] tasks, 9 wins /
0 losses → success criterion met.** Protected portfolio +6 (+10 pp) [+2, +11], 6 / 0.
Per category, empty / learned / portfolio (of 30): shared 10/16/15; novel 4/7/5; partial 0/0/0 (out of reach for every
arm: unmeasured); **misleading 3/0/2 (unprotected knowledge was misled; the portfolio limits it)**; unrelated 2/2/2.
Limitations recorded before execution apply: tasks share 8 concepts, so the task-level interval overstates precision;
this is evidence on this family, not universal transfer; timing accounting indicative; 8 hidden cases per task.
The mechanism (compression of the learner's own solutions) is established prior art (DreamCoder/Stitch-style); the
contribution is the controlled demonstration in this system, including the misleading-similarity cost.

### M4 — Autonomous education (2026-12-01; development pilots, in progress)
`examples/m4_dreaming.py` (v0: external / random dreams / frontier dreams), `examples/m4_education.py` (v1: Astra's five
arms on persistent Genesis checkpoints: external, replay, random, frontier, deficiency-targeted sub-goals; retention).
Shared round 0, then 40 × 10 s of search per round per arm, all arms in one shuffled pool.
**v0, seeds 1, 7, 8 (Astra's per-task analysis, 2026-12-01):** pooled held-out related (120), learned access: empty 4,
external 26, random 23, frontier 27; unrelated: empty 51, external 31, random 38, frontier 45. Frontier vs external:
related 10 wins / 9 losses, unrelated 16 / 2; under the protected portfolio the unrelated advantage shrinks to +2
(external 48, frontier 50): **dreaming may change search bias more than capability.** Frontier dreams solved 179/183
(97.8 %) vs random 57/183 (31.1 %), yet unlocked no external training task beyond the external arm: **activity is not
development; current frontier dreams are too familiar (consolidative).** External and frontier final libraries share
7/8, 8/8, 8/8 entries; on seed 8 the same membership gives 6 vs 15 related solves → causal diagnostic
`examples/m4_swap.py` (library × grammar from saved checkpoints, canonical library order) queued on v1 checkpoints.
**Cautions for the confirmatory version (Astra):** search budgets are matched but curriculum generation, failed
generation, consolidation and serialisation are not charged (claim: "nominally budget-matched search", not equal total
compute); replay/targeted may leave slots unused; sub-goal views are consumed in a fixed order (sort first); retention is
measured only at the final checkpoint; `strip()` keeps hidden cases in the task object (unused by learners, boundary
could be stronger); dream solutions enter the corpus without validation beyond visible cases; no frozen-learning
repeated-search control yet. **v0 pooled over 8 seeds (1, 7, 8 laptop; 2–6 GitHub Actions; 320 held-out tasks per family):** related, learned:
empty 49, **external 134**, random 112, frontier 103; related, portfolio: external 120, random 104, frontier 98. Unrelated,
learned: empty 129, external 89, random 83, **frontier 112**; portfolio: 133 / 129 / 136. Frontier − external on related
(learned) per seed: −8, 0, +9, −5, −4, −9, −1, −13. On the GitHub seeds the external arm also unlocked MORE training tasks
(36–40 vs 28–34): it spends its whole budget on the hard tasks instead of splitting it with dreams. **Verdict
(development): at equal search budget, these generative dreams (random programs; library∘operator / library∘library)
do not beat practising on the external tasks; M4-A is not reproduced with these generators.** Only consistent upside:
less harm on unrelated tasks under unrestricted access (112 vs 89), a wash under the portfolio.
**v1, seeds 1, 7, 8 (laptop):** no arm unlocked external training tasks beyond the external arm (final 26/26/26/26/26;
32/32/30/32/32; 37 for all). **Targeted sub-goals were almost never solved (0/52, 0/51, 10/30)**: views of the required
output (e.g. sorted(y)) are usually as hard as y, so this decomposition did not make problems easier. Replay re-solved
48–72 old tasks; frontier dreams 50–67 of 51–72; random 6–17. Retention fine (24–25/25–26; 35/35). Held-out: no arm
consistently above external (frontier portfolio related 4 vs 10 on seed 1, 15 vs 9 on seed 8).
**Swap diagnostic (`examples/m4_swap.py`, library x grammar from the v1 round-2 checkpoints, canonical library order):**
seed 8 (identical membership): related learned 16/16/15/16 for all four combinations, and v1 external = frontier = 16:
**v0's 6 vs 15 did not reproduce** (variance or enumeration order, not knowledge). Where combinations differ (seed 8
portfolio related 8 vs 14–15; unrelated learned 9 vs 13–17) the change follows the PRICES (entry costs, grammar), not new
entries; seed 7 shows no difference at all; seed 1 lib=frontier+gram=frontier is worst on related (10 vs 13–14).
Reading: so far dreaming and replay change search bias slightly and inconsistently; they do not add capability.
Next design ideas: adaptive difficulty frontier via charged short probes (neither trivial nor
inaccessible); M4-C educational *pathways* (sequences of tasks that jointly unlock a target), compared with random,
difficulty-ordered and individually selected curricula. Primary endpoint for confirmation: protected-portfolio held-out
performance; replication unit = developmental lineage; thresholds fixed from v1 variance before fresh authoring.
**v1 pooled over 7 seeds (1, 7, 8 laptop; 3–6 GitHub run 46588662111; seed 2 lost on CI; `examples/m4_pool.py`,
`results/m4v1-2026-12-01/pooled.json`; 40 related + 40 unrelated held-out tasks per seed):** related, protected portfolio
(primary endpoint), arm − external per seed, mean [bootstrap 95 %]: replay −1.4 [−4.0, +1.0], random −1.6 [−5.0, +1.3],
frontier −0.9 [−3.9, +2.1], targeted −1.6 [−4.3, +0.7]. Related, learned access: external 113 total, every other arm
79–97 (random −4.9 [−8.6, −1.4]). No arm finished with more external training tasks than external on any seed (external
≥ every arm; random and targeted fell behind on seeds 4 and 6). Retention similar for all arms (external 173/189,
frontier 178/189). The one consistent effect: under UNRESTRICTED access frontier dreams hurt unrelated tasks less
(+4.7 [+2.3, +7.6], 7 wins / 0 losses); under the protected portfolio it disappears (+0.1). **Verdict (development):
M4-A/B not supported. With these generators, self-generated education at equal search budget is no better than
practising on the external tasks, and it is not even charged for generation.** Registry: M4A. Dreaming remains a
candidate mechanism, not a required component; M4 no longer blocks MS1 or Cosmos.

### RS1 — Reachable-state expansion where capabilities create interventions (Cosmos; 2026-12-01; dev pilot)
v1 `examples/rs1_reachable.py` (smoke only, 3 worlds; its affordance signature read the world's tool-dependency
definitions: **privileged**, found by Astra). v2 `examples/rs1_v2.py` after Astra's review; `results/rs1-v2-2026-12-01.json`.
Generated crafting worlds (5 materials, 2 rare and gated by tools; 13 tools in 5 layers; hidden targets = the 4 tools of
the two deepest layers; nothing tells an arm which tools exist or matter). Five world families, 12 worlds each, 3 reps
per stochastic arm averaged inside a world (the world is the unit), 20,000 environment steps, restoring a stored state
free for every arm. Exact causal evaluator: availability ablation over tool sets (dial prerequisites never block
reachability; they cost steps).
**Hidden targets reached (% of 4, mean over 12 worlds):**
| family | random | BFS | state novelty | oracle afford. | **observable afford.** | learned afford. | obs + invented macros | obs + random macros | target-aware |
|---|---|---|---|---|---|---|---|---|---|
| clean (diagnostic) | 100 | 4 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| distract (diagnostic) | 8 | 0 | 40 | 99 | 99 | 99 | 100 | 95 | 99 |
| decoy | 7 | 0 | 28 | 57 | 67 | **95** | 80 | 45 | 99 |
| entangled | 3 | 0 | 8 | 88 | 85 | 85 | 89 | 71 | 88 |
| complementary | 1 | 0 | 17 | 92 | 90 | 90 | **100** | 72 | 92 |
Paired over worlds (pp, bootstrap 95 %, worlds better/worse):
* **Observable affordances vs state novelty:** distract +58 [47, 70], decoy +38 [30, 47], entangled +77 [69, 85],
  complementary +72 [60, 84], 12/0 in every family; vs BFS and random: +67 to +99, 12/0.
  The non-privileged signature (only actions executable here) matches the oracle and beats it in decoy worlds (oracle
  − observable −9.7 [−17.4, −2.8]).
* **Learned affordances** (observable minus actions the organism itself saw to have no effect) vs observable: decoy
  +28.5 [17.4, 38.9] (10/0); identical elsewhere (no no-op actions there).
* **Selected (invented) macros vs matched random macros:** distract +4.9 [2.1, 7.6] (6/0), decoy +34.7 [20.1, 47.9]
  (9/1), entangled +18.1 [6.2, 31.2] (7/1), complementary +27.8 [15.3, 41.7] (9/0). Random macros HURT vs no macros (−3.5
  to −21.5). Selected macros vs no macros: complementary +10.4 [2.8, 20.8] (6/0), decoy +13.2 [−0.7, 27.8], others
  within ceiling.
* Cost: observable-affordance runs 0.8–1.5 s and 700–3,800 archived cells per 20,000 steps; state novelty 1.9 s and
  ~18,000 cells; BFS cheapest per step but reaches nothing deep.
**Reading (development).** Representing a state by *what can be done in it*, observed rather than given, turns
exploration from hopeless (BFS, novelty) to near ceiling in these worlds; learning which actions are inert fixes fake
affordances; retaining the action windows that crossed into new affordance cells beats retaining equally many random
windows of the same agent, i.e. **selection, not mere temporal abstraction, carries the macro benefit**. Caveats: (1)
the worlds are generated by us: distractor dials leave executable actions unchanged, which is exactly what an
action-set cell ignores (partly by construction; decoy and entangled families are the stress tests); (2) ceilings
(many arms 85–100 %) compress the macro comparisons; harder worlds or smaller budgets are needed; (3) environment
steps are the budget; wall-clock is reported, not matched; (4) macro selection is by boundary crossing, not yet by
measured downstream causal value; (5) prior art: Go-Explore (cell representations), affordance/empowerment intrinsic
motivation, options from bottleneck trajectories. Contribution: the controlled measurement, not the mechanisms.

**Equal elapsed time (Astra's request; `examples/rs1_wallclock.py`, `results/rs1-wallclock-{1s,3s}-2026-12-01.json`).**
- **Budget:** each arm runs until its own clock reaches the budget, checked before every environment step, so archive
  maintenance, cell computation, macro selection and lookahead are all charged. Jobs are shuffled in one pool.
- **Two stronger goal-independent baselines:**
  - *abstract*: Go-Explore on the standard compact cell (tool set, materials // 2, dials // 3)
  - *empower*: epsilon-greedy one-step lookahead to the successor with the most executable actions
- **Steps per second differ a lot:** random runs ~3× more steps per second than observable cells, BFS ~23×,
  empowerment ~5× fewer.

Hidden targets (pp), budget 1 s (3 s in brackets):
| family | random | BFS | novelty | abstract | empower | obs | learn | obs+macros | obs+random macros | learn+macros |
|---|---|---|---|---|---|---|---|---|---|---|
| distract | 9 (33) | 0 (0) | 10 (39) | 30 (75) | 16 (40) | 76 (100) | 76 (99) | 97 (100) | 64 (100) | 95 (100) |
| decoy | 8 (14) | 0 (0) | 7 (30) | 14 (66) | 8 (27) | 20 (70) | 54 (98) | 43 (94) | 22 (67) | **69 (100)** |
| entangled | 4 (13) | 0 (0) | 3 (9) | 10 (39) | 6 (23) | 49 (94) | 44 (91) | 60 (97) | 40 (94) | 56 (97) |
| complementary | 2 (9) | 0 (0) | 2 (17) | 14 (41) | 9 (22) | 47 (100) | 47 (96) | **88 (100)** | 45 (97) | 84 (100) |

Paired over worlds at 1 s:
- **obs vs every baseline:** CI excludes 0 in all families except decoy vs abstract (+6.3 [−6.2, 18.1]).
- **learn + macros vs abstract:** +46 to +70, 12/0 in every family.
- **Selected macros vs none:** +20.1 [9.7, 30.6], +22.9 [7.6, 37.5], +11.1 [2.1, 20.1], +41.7 [30.6, 52.1].
- **Selected vs random macros:** +32.6, +20.8, +20.1, +43.1, each CI excludes 0.

At 3 s most affordance arms reach the ceiling. There abstract is the closest baseline (decoy obs − abstract +4.2
[−9.7, 18.1]), but learn + macros still beats it by +34.0 [19.4, 50.0].

**Reading.** The RS1 ordering survives matched wall-clock time and the stronger goal-independent baselines. In the
non-ceiling regime, Astra's macro criterion is met: selected macros beat both no-macro and random-macro arms in all
four non-diagnostic families. Still missing: independently authored worlds. The mechanism-neutral specification for an
isolated Codex author is in research/world_spec.md.

### RS1-C — Independent confirmation (PREREG_RS1.md; 2026-12-01). **NOT CONFIRMED**

**Setup.**
- **Protocol:** the harness (`examples/rs1_confirm.py`), arms, budgets, endpoint, exclusions and analysis were frozen
  at fef4138, before any world existed.
- **Worlds:** written by Codex in an isolated folder containing only the mechanism-neutral `research/world_spec.md`.
  The module is sealed (`research/sealed/rs1_worlds.py`, sha256 `c6a90963…`, hash committed before any run, never
  read by Claude).
- **Families:** transform, navigate, inform, construct; 20 instances each, all eligible.
- **Budgets:** primary 3 s elapsed per run, secondary 20,000 steps; 3 reps. Run once:
  `results/rs1-confirm-2026-12-01.json`.

Reachable hidden targets reached (%), primary budget:
| family | random | BFS (internal state) | novelty | abstract | empower | obs | learn | obs+m | obs+rm | learn+m |
|---|---|---|---|---|---|---|---|---|---|---|
| transform | 100 | 70 | 100 | 56 | 95 | 100 | 100 | 100 | 100 | 100 |
| navigate | 0 | **91** | 0 | 9 | 0 | 31 | 29 | 41 | 24 | 40 |
| inform | 100 | 80 | 100 | 100 | 46 | 100 | 100 | 100 | 100 | 100 |
| construct | 26 | 12 | 30 | 35 | 20 | 39 | 39 | 36 | 37 | 39 |

**Verdict (decision rule: CI > 0 in ≥ 3 of 4 families).**
- **P1** (learn + macros − strongest baseline): **0/4.** transform and inform 0 (ceiling); navigate −51.4 [−64.5,
  −37.9] vs BFS; construct +3.9 [0.0, 10.0].
- **P2** (selected − random macros): **1/4** (navigate +16.9 [6.7, 27.5]).
- **P3** (macros − none): 1/4.
- **S1** (obs − strongest baseline): 0/4.
- Equal-steps secondary: 0/4 for all.

**Reading.** The RS1 claim does not transfer to environments we did not design.
1. **Two of the four authored families are solved by every arm, random walk included.** The spec asked for a range of
   difficulty without filtering, which is what Astra recommended to avoid selection bias. The author's worlds are
   mostly easy, so these families cannot discriminate.
2. **In navigation, BFS wins by a wide margin** (91 vs ≤ 41). Our BFS deduplicates on the internal state, which
   was declared a privileged, conservative baseline. More importantly, the set of executable actions barely changes
   with position in a spatial world, so action-set cells collapse and say nothing about where the agent is.
   Observable-affordance cells are blind to exactly the structure that matters there. Selected macros still beat
   random ones there (+16.9).
3. In computational construction, every arm is within about 10 pp. There is a small edge for affordance cells
   (+3.9, CI touching 0).

The development results stand as evidence about *our* worlds, which share one property: capabilities change the set
of executable actions. That is the condition under which affordance cells are informative. The confirmatory status of
RS1 is **failed**. Any revised claim must name that condition up front and be tested on fresh sealed worlds. The
same worlds are now development data and cannot be reused for confirmation.

Registry: RS1.

### MS1-A — Minimal metacognitive controller over existing search modes (Genesis; 2026-12-01; dev)
Question: can Genesis choose, per task, *how* to search (plain, knowledge-first, uniformly priced library, learned
grammar, focused library; how long each) better than strong hand-written schedulers? Organisms: the 7 M4 v1 lineages
(`results/m4v1-2026-12-01/seed*/external-r2.json`). Per lineage: 80 discovery tasks (40 control, 40 held for
selection checks) are recorded under every mode, a controller is chosen offline from those traces, and the chosen and
human controllers then run live on 80 fresh CA2 test tasks (40 related, 40 unrelated) at a 10 s budget.
Controllers: H0 plain, Hk knowledge-first, H1 protected portfolio, H2 doubling interleave, H3 relevance rule; P = best
fixed schedule (≈3,000 candidates); C1 = one feature rule choosing between two schedules; C2 = up to three rules; R1 =
random controllers of C1 form.
* **v1 (diagnostic only; `examples/ms1_controller.py`, `results/ms1a-2026-12-01/`).** Two defects found by Astra: the
  endpoint counted *visible-case* consistency, and `slice()` restarted unfinished levels (re-search after every pause;
  the test `test_v1_slicing_revisits` documents it; H2 simulated 232 vs live 206). Totals over 7×80: H1 234, H2 206, H3
  236, P 255, C1 264. C1 − H1 +4.3 [1.6, 7.6]; C1 − P +1.3 [0, 2.6]: ~70 % of the gain is the fixed schedule.
* **v2 (`examples/ms1_controller_v2.py`, `results/ms1a-v2-2026-12-01/pooled.json`).** True generator resumption
  (tested equal to an uninterrupted run), endpoint = **hidden-case validity** (8 hidden cases per task, never seen by
  search), CPU and elapsed time recorded separately, 10 frozen random controllers run live, strongest human controller
  picked on control tasks before test (H2 in 6/7 lineages, Hk in 1). Simulation now matches live (H2 213 vs 214).
  **Valid held-out solves (totals over 7×80):** H0 148, Hk 175, H1 212, H2 214, H3 210, random controllers 198 (mean),
  P 235, C1 232, C2 236.
  | paired over lineages | mean per 80 | 95 % CI | relative | better/worse |
  |---|---|---|---|---|
  | C1 − strongest human (frozen on ctl) | +3.0 | [0.6, 5.9] | +10.0 % | 6/1 |
  | C2 − strongest human | +3.6 | [0.7, 7.3] | +11.8 % | 5/1 |
  | P − strongest human | +3.4 | [0.6, 7.3] | +11.4 % | 4/0 |
  | **C1 − P** (task-conditional part) | **−0.4** | [−2.1, 1.0] | −1.3 % | 4/3 |
  | C2 − P | +0.1 | [−1.3, 1.6] | +0.4 % | 3/3 |
  | C1 − random controllers | +4.9 | [3.5, 6.2] | +17.2 % | 7/0 |
  By family (C1 vs H2, totals): related 105 vs 94, unrelated 127 vs 120. Lineage 8 contributes 10 of the 21 extra
  solves. Live seconds (total, 7×80 tasks): H2 4,012, P 3,673, C1 3,637. Acquisition: recording every mode on the
  control tasks costs ≈2,100–3,700 CPU s per lineage, plus ≈5 s of selection; the ≈50 s saved per 80 deployed tasks
  repays it only after several thousand tasks, so **net value after acquisition is negative at this deployment
  scale** (the extra solves are the benefit; they have no agreed price).
  **Reading (development).** Against Astra's dev targets: ≥10 % relative over the strongest frozen human controller is
  met exactly at the boundary by C1 (+10.0 %, CI excludes 0) and by C2/P; the gain appears in both task families but
  is uneven (one lineage carries half); net value after acquisition is not shown. Decisively, **the task-dependent part
  adds nothing measurable once the best fixed schedule is known** (C1 − P −0.4, C2 − P +0.1). What MS1-A found is
  parameter tuning of a portfolio schedule (level 1 of Astra's ladder: when to use existing mechanisms, globally), not
  per-task metacognition. Prior art: algorithm selection (Rice 1976), portfolio scheduling (SATzilla; Streeter &
  Golovin). Registry: MS1A.

* **Transfer (Astra: can acquisition be shared instead of repaid per lineage?).** Script:
  `examples/ms1_transfer.py`, output `results/ms1a-v2-2026-12-01/transfer.json`. The simulation runs on the recorded
  v2 traces, where simulated and live results agree.
  - Totals over 7×80: own P 235; P from another lineage 209 (mean over sources); one P selected on the pooled control
    tasks of the other six lineages 206; H2 213.
  - Foreign P − own P: −3.7 [−6.5, −1.3], worse in 6/7 lineages. Foreign P − H2: −0.6 [−2.5, 1.0].
  - Foreign C1 − own C1: −5.7 [−9.1, −2.5].
  - **Discovered schedules do not transfer between lineages:** applied to another organism, they are no better than
    the human interleave.
  - The value is specific to each organism's knowledge state, so acquisition would have to be repaid per lineage (and
    again after its knowledge changes). Break-even at the measured rate is ≈4,400 tasks per lineage (Astra's
    arithmetic).

### RS2 — Counterfactual developmental-affordance valuation of retained macros (Cosmos; 2026-12-01; dev pilot)
`examples/rs2_counterfactual.py`, `results/rs2-2026-12-01.json` (main), `results/rs2-bigcf-2026-12-01.json` (large
counterfactual budget). Astra's question: does keeping inventions *for what they enable* causally improve later
invention, after paying for the valuation? Per RS1 v2 world (4 non-diagnostic families × 12 worlds, 4 reps averaged
inside a world): one identical checkpoint (3,000 steps of observable-affordance exploration) yields a pool of ≤32
macros (crossing windows + matched random windows). Each policy keeps K = 4; then a fresh downstream exploration with
those macros for 8,000 steps **minus the steps its valuation used**. Endpoint: hidden deep targets reached (pp).
Counterfactual policies run short forked rollouts with random K-subsets and score only *observable* tool discovery:
cf-item (randomized-subset per-macro credit) and cf-group (best whole subset); "-free" = same choice, cost not charged.
**Hidden targets reached (pp, mean of 12 worlds):**
| family | none | random | novelty | utility | reuse | **afford** | cf-item | cf-group | cf-item free | cf-group free | cf-item free, 8× budget |
|---|---|---|---|---|---|---|---|---|---|---|---|
| distract | 79 | 54 | 64 | 65 | 51 | **93** | 41 | 48 | 69 | 76 | 94 |
| decoy | 21 | 18 | 9 | 13 | 21 | 34 | 12 | 10 | 28 | 29 | **53** |
| entangled | **50** | 26 | 31 | 37 | 22 | 43 | 20 | 11 | 39 | 28 | 55 |
| complementary | 51 | 32 | 45 | 38 | 34 | **67** | 33 | 37 | 56 | 61 | 63 |
(afford = mean change in the number of executable actions when the macro is run from 12 archived states, ≈1,800
probe steps charged; cf at 8 subsets × 500 steps = 4,000 charged; the 8× column uses 32 × 2,000 = 64,000 uncharged.)
* **Retaining random macros is worse than retaining nothing:** none − random +25.5 [9.9, 39.6] distract, +24.5 [16.7,
  33.3] entangled, +19.3 [0.5, 38.5] complementary, +3.6 decoy. Capabilities carry a branching cost (cf. H28, HD1).
* **Observable affordance expansion is the best affordable policy:** afford − random +39.1 [27.1, 50.0], +16.1 [1.0,
  31.2], +17.2 [3.1, 31.8], +34.9 [16.1, 52.6] (CI excludes 0 in all four); afford − none +13.5 [4.2, 23.4] distract,
  +12.5 [−2.1, 29.2] decoy, +15.6 [−5.7, 36.5] complementary, −7.3 [−21.4, 6.8] entangled.
* **Counterfactual valuation does not pay at this budget:** charged, it is the worst family of policies (half the
  downstream budget goes to valuation); uncharged at the same size, it is still below afford (−23 to −4 pp).
* **With 8× the downstream budget spent on it for free**, randomized-subset credit beats afford in decoy +19.3 [10.4,
  27.6] (11/1) and entangled +12.0 [−3.6, 29.7]; ties elsewhere. Group (whole-subset) selection does not beat
  per-item credit. So the counterfactual signal exists but costs far more than it returns here.
**Reading (development, one pilot).** Selection is the whole story: the same pool helps or hurts depending on which
four macros are kept. The policy that works is cheap and observable (does the macro open more executable actions?);
a direct causal estimate of downstream discovery is informative only at a cost of many downstream budgets, the same
pattern as per-entry credit in CF-R. Not yet tested: amortizing one valuation across many downstream runs, valuing
with rollouts from archived deep states rather than the start state, longer horizons, and cross-world transfer
(macros here are world-specific). Registry: RS2.

**Follow-ups (Astra: amortization and deep-state rollouts first).** Result files:
`results/rs2-{deep,amort8,deep-amort8}-2026-12-01.json`.
- **Deep-state forks** (rollouts starting from the 8 most developed archived states) make counterfactual valuation
  *worse*. cf-item − afford: −24 to −44 pp charged; −19 to +2 pp free.
- **Amortizing one valuation over 8 downstream runs** narrows the gap but never closes it. cf-item − afford: −25.0,
  −9.4, −4.7, −12.0 pp. Deep and amortized together: −21.9, −7.3, −0.5, −16.1.
- Conclusion: direct counterfactual valuation of individual macros stays below the cheap affordance heuristic in
  every RS2 configuration tried.

### RS2-B — Learned prediction of developmental value (Cosmos; 2026-12-01; dev pilot)
`examples/rs2b_predictor.py`, `results/rs2b-2026-12-01.json`. Astra's proposal: keep the expensive counterfactual
evaluations and turn them into training evidence for a cheap predictor.

**Method.**
- **Training:** 4 families × 12 worlds (ids 0–11). Per macro there are 9 cheap probe features (affordance gain, craft
  rate, applicability, length, crossing flag, reuse, action kinds, craft and gather counts). The label is per-macro
  randomized-subset counterfactual credit from 32 × 2,000-step forked rollouts. One-time cost: 3.07 M environment
  steps for 48 worlds (1,410 samples).
- **Predictors:**
  - ridge regression (pure Python)
  - a one-feature symbolic rule: the feature with the best rank agreement, which turned out to be the
    gather-action count
- **Test:** 12 **fresh** worlds per family (ids 100–111), no retraining. Each predictor pays only its probe steps
  (~1,800–2,000). Endpoint: hidden targets, 4 reps.

**Results.** Hidden targets (pp):

| family | none | random | afford | **ridge** | stump | cf-item (charged) |
|---|---|---|---|---|---|---|
| distract | 73 | 50 | 80 | **91** | 88 | 50 |
| decoy | 21 | 24 | 45 | **52** | 41 | 11 |
| entangled | 49 | 30 | 44 | 55 | **58** | 18 |
| complementary | 48 | 42 | 50 | **72** | 54 | 22 |

Ridge − afford: +10.4 [1.6, 20.8], +6.8 [−2.6, 16.7], +10.9 [2.6, 19.3], +22.4 [10.4, 35.4]. Ridge − none: +17.2,
+31.2, +5.7 [−7.8, 19.3], +24.5. Ridge − random: +25 to +41, CI excludes 0 in all four families.

**Reading (development, one pilot).**
- A cheap predictor fitted on expensive causal evaluations transfers to unseen worlds of the same generator. It
  beats the hand-chosen affordance heuristic in 3/4 families, and its deployment costs the same as afford.
- What it learned is simple. The weights concentrate on affordance gain (0.29) and gather actions inside the macro
  (0.31): macros that refill materials are worth keeping.
- The counterfactual evidence is useful as training data, not as a per-decision procedure.

**Caveats.**
- The test worlds come from the same generator family; independently authored worlds are still missing.
- **A shuffled-label control has not been run yet.** Without it, "learned from causal evidence" is not separated from
  "a better hand-picked feature".
- The 3 M-step training cost is amortized only if many worlds use it.

This is a candidate EX-1 artifact: an executable valuation rule exchanged through EX-0. Registry: RS2B.

**RS2-B controls (Astra).** Same fresh test worlds, labels cached (`results/rs2b-labels-2026-12-01.json`); results in
`results/rs2b-controls-2026-12-01.json`. Each row gives the paired difference in pp, mean over 12 worlds, for the four
families in order: distract / decoy / entangled / complementary.

| control | result |
|---|---|
| **Shuffled labels** (ridge on permuted labels) − afford | −33.3 / −33.9 / −5.2 / −19.3 |
| ridge − ridge-shuffled | +43.8 / +40.6 / +16.1 / +41.7, **CI excludes 0 in all four** |
| **Minimal predictor** (ridge on affordance gain + gather count) − afford | +5.2 [0.5, 10.4] / −2.6 / +13.0 [−0.5, 26.6] / +16.1 [3.6, 29.7] |
| full ridge − minimal | +5.2 / **+9.4 [1.0, 18.8]** / −2.1 / +6.2 |
| **Leave-one-family-out** (never trained on the test family) − afford | +9.9 [1.6, 18.8] / +9.9 [−0.5, 20.3] / +3.1 [−10.4, 16.1] / +21.9 [8.3, 35.4] |
| **Learning curve**, 3 training worlds per family (12 in total) − afford | +10.9 / +2.6 / +14.6 / +21.4 |
| Learning curve, 6 per family − afford | +7.8 / +6.8 / +13.5 / +10.4 |

**Amortization.** The predictor's advantage is priced by giving afford extra downstream steps.

- ridge − afford with +2,000 steps: +4.2 / 0.0 / +4.2 / +12.0. With +4,000 steps: +0.5 / −6.8 / −4.7 / +3.1.
- So the predictor is worth about 2,000–4,000 environment steps per deployment world.
- Labelling costs 64,000 steps per training world. With 12 training worlds (768 k steps), break-even is about 190–380
  deployment worlds. With 48 training worlds (3.07 M steps), it is about 770–1,500.

**Reading (development).**
1. The counterfactual labels carry real information: shuffling them destroys the predictor.
2. Most of what they teach is one simple fact, that macros which refill materials are worth keeping. Together with
   affordance gain, that fact explains most of the effect, so the learned rule is close to a better hand-written
   heuristic. It was found from causal evidence rather than chosen by us.
3. It transfers to a family it never saw in 2 of 4 families (CI excludes 0).
4. It needs few training worlds.
5. It pays off only when reused across hundreds of worlds. Cheaper labels, such as shorter rollouts or fewer subsets,
   are the obvious lever.

### EH2-0 — Oracle representations OUTSIDE the DSL: large headroom; fixed encode → solve → decode placement beats the same pieces as free operators (2026-12-03; dev)
**Files:**
- `examples/eh2_envs.py`, `examples/eh2_oracle.py`; output `results/eh2-oracle-2026-12-03/`.
- Design and readings: `docs/EVENT_HORIZON.md` "EH2-0 implementation", committed at fcc4c64 before the full run.
- Machine: 12 workers, accelerated profile, load 1 % / 9 %, wall 496 s, seed 1, one shuffled pool.

**Tasks:** 88 sampled tasks y = D(g(E(x))), with g a random 2–6-node base-DSL program over the latent:

| environment | tasks |
|---|---|
| bits | 7 |
| runs | 24 |
| poly | 24 |
| perm | 17 |
| grid | 16 |

bits, perm and grid hit the 600k-sample cap.

**E/D are outside the DSL in practice:** current Genesis found none of the 10 encoders or decoders in 30 s.

| arm (current Genesis; 10 s) | bits /7 | runs /24 | poly /24 | perm /17 | grid /16 | **all /88** |
|---|---|---|---|---|---|---|
| A: raw | 0 | 2 | 0 | 7 | 0 | **9** |
| A3x: raw, 30 s | 0 | 2 | 0 | 7 | 0 | **9** |
| **F: oracle E/D (search g on E(x))** | 7 | 23 | 23 | 13 | 16 | **82** |
| MACRO: E, D as ordinary operators | 3 | 14 | 17 | 9 | 7 | **50** |
| CONV: delta coding | 3 | 0 | 1 | 4 | 0 | **8** |
| RAND: random bijective scramble | 0 | 0 | 0 | 0 | 0 | **0** |

**Paired comparisons:**
- F − A: 73 gained, 0 lost.
- F − MACRO: 32 gained, 0 lost.
- On the 50 tasks both F and MACRO solve, F takes a mean of 0.35 s against 3.59 s (about 10×), and a median of 0.035 s
  against 2.45 s.
- F returned no invalid answers.

**Reading (against the readings fixed in advance):**
- **The gate passes on both conditions.**
  - F − A is 83 % of tasks; 3× compute adds nothing.
  - F − MACRO is substantial: 32 tasks, and about 10× time on the shared ones.
- **CONV and RAND are far below F,** so the gain is the specific representation, not the coding framework.
- **MACRO recovers 41 of A's 73-task deficit.** Having the outside-DSL *operators* is about half of the value.
  Restricting them to fixed coordinates (encode at the leaves, decode at the root) gives the rest, plus the speed.
  This is the same mechanism as EH1-0's rep-vs-macro gap, now with pieces the DSL cannot express.
- **Clarification (Astra review, same day).** With one supplied E/D pair, Astra's STRUCTURED-MACRO arm (the same
  operators, placement fixed to encode → solve → decode) *is* F, up to target matching. F matches E(y); a structured
  macro would check D(g(E(x))) = y, so it is at least as strong. The 32-task F − MACRO gap is therefore, by
  definition, the effect of constrained search: knowing where E and D go. It is not a separate representational
  advantage. The meaningful structured-macro control appears only once several candidate pairs are available
  (EH2-A: structured portfolio over the whole library).
- **Domain caveat.** Each round trip was checked only on the generators' declared domains (for example, sorted
  distinct subsets of 0..11 for bits). That is empirical evidence on sampled cases, not certified reversibility.

**Limits:**
- Upper bound by construction: tasks are sampled to be short in the oracle latent, and the oracle supplies E and D.
  This shows headroom, not that such representations can be found.
- One seed and one run. Environments are unevenly sampled (bits 7 tasks).
- The latent grammar is sham_program plus h_map/h_filter; the five environments were authored by Claude.
- Development data only.

**Next:**
- **EH2-A (acquisition):** can Cosmos find E/D pairs without the oracle? Search a space of structural encoders
  (grouping, counting, indexing, positional; preservation-checked), selected by downstream utility on training
  tasks. Controls: random preserving encoders and MACRO-style use of the acquired pieces. Evaluate on fresh
  environment seeds.
- **Confirmation needs independently authored environments.**

### EH-R — EVENT HORIZON headroom re-checked against today's Genesis (2026-12-03; dev, EH1-0's 120 related tasks)
**Files:**
- `examples/eh_recheck.py`; output `results/eh-recheck-2026-12-03/`.
- Design: `docs/EVENT_HORIZON.md`, committed at 296b92a before the runner.
- Machine: 12 workers, load 24.0 % / 15.0 %.

**Audit of EH1-0:**
- Its oracle "representation" was a within-DSL subtree of the reference program applied at the leaves, with the
  identity decoder. That is EVENT HORIZON's own known trap.
- Its baseline was the old plain enumerator.

| arm (10 s; accelerated) | valid / 120 | mean seconds |
|---|---|---|
| PLAIN (EH1-0's enumerator; EH1-0 had 26 under the legacy profile) | 41 | 7.078 |
| GEN: current Genesis (scheduled P20-50-30, sel1gi, first-generation witnesses) | 99 | 3.265 |
| GEN-3x: current Genesis at 30 s | 100 | 8.513 |
| **GEN-REP: current Genesis on EH1-0's oracle encodings** | **114** | **0.312** |

**Reading:**
- **Today's Genesis absorbs most of EH1-0's headroom:** 41 → 99 of the oracle's 114.
- **Oracle coordinates still add +15** (18 gained /
  3 lost), at **about 10× less time**. 3× compute adds 1.
- **So within-DSL coordinate changes remain an efficiency frontier,** with the caveats that the oracle reads the
  reference program and that CA2 related tasks are compositions by construction.
- **Two open steps:**
  - acquiring and selecting such coordinates without the oracle (EH1-A)
  - representations *outside* the DSL's program space (EH2; design added to `docs/EVENT_HORIZON.md`)
- A small WH-0 transfer diagnostic is designed in `docs/WORMHOLE.md`.

**Correction to OURO-DEV2 (Astra):** "92 vs 36" counts certified **slot instances** across sample seeds. Counted as
distinct mechanisms it is **31 vs 12 distinct witness slots** (of 57) and **27 vs 9 distinct programs**, with sham 13
and 10. In addition, H2 (B-only witnesses) **passed**: +8 of 192, or 7.4 % of backward-needing tasks. H1 failed and
B − D = 0, so feedback-exclusive knowledge has some utility, but the full causal cycle is not established.

### OURO-DEV2 — Structural operator families, one bounded development round (2026-12-03; dev): acquisition strongly positive, downstream headroom absent
**Files:**
- Design: `docs/OURO_DEV2_DESIGN.md`, committed at a31d8f6 **before** the runner existed.
- Runner: `examples/ouro_dev2.py`.
- Output: `results/ouro-dev2-2026-12-03/`.
- One implementation bug, in the summary step only (an unhashable slot key), was fixed and the summary re-derived
  from the saved rows. Nothing was rerun.
- Machine: 11 workers, load 22.0 % / 5.0 %.

**Setup.**
- **Operators:** 24, sampled from six family grammars (seed 2026, 4 per family).
- **Slots:** 57 witness slots × 3 sample seeds = 171 instances.
- **Discovery:** PROP-1B's discovery machinery, unchanged.
- **D:** forward-only discovery with **CPU equal to B's measured CPU** per instance (Astra).

**Link 1, acquisition (certified witness instances):**

| arm | F1 bijections | F2 encodings | F3 arithmetic | F4 mixed | F5 conditional | F6 controls | total | discovery CPU (s) |
|---|---|---|---|---|---|---|---|---|
| B feedback (COSMOS-equipped) | 9 | 48 | 12 | 12 | 11 | 0 | **92** | 282.4 |
| D no feedback, CPU-matched | 3 | 27 | 3 | 0 | 3 | 0 | **36** | 282.5 |
| E sham-equipped | 3 | 27 | 6 | 0 | 3 | 0 | **39** | 270.7 |
| C forward, same candidates | 3 | 27 | 3 | 0 | 3 | 0 | **36** | 227.9 |

- **Feedback discovery certifies 2.6× more witnesses than CPU-matched discovery without feedback** (92 vs 36), with
  sham (39) ≈ D.
- The gain appears in every invertible family, most in F4 (12 vs 0) and F3 (12 vs 3). The non-invertible controls
  certify nothing.
- This generalizes PROP-1B's acquisition result from hand-chosen operators to grammar-sampled structural families at
  matched CPU. It is development evidence.

**Downstream** (deterministic proxy of the frozen deployment; valid solves):

| distribution | A | B | C | D | E | F (oracle) | G | A+BO |
|---|---|---|---|---|---|---|---|---|
| deep (192; 108 need backward) | 166 | 171 | 171 | 171 | 171 | 172 | 167 | 174 |
| ordinary (80; 53 need backward) | 60 | 60 | 60 | 60 | 60 | 60 | 46 | 60 |

- **Pre-stated decision inputs:**
  - **H1 (oracle headroom) = 5.6% → fails** (gate 15 %).
  - H2 (B-only witnesses) = 7.4% → passes.
  - **B − D = 0**: per-operator mean 0.0, between-operator SD
    0.0903; per family {'F1': 1, 'F2': -4, 'F3': 2, 'F4': 0, 'F5': 1, 'F6': 0}.
- **Why:** first-generation witnesses plus forward search already solve most deep tasks (A = 166/192).
  Even correct witnesses for the new operators add only 6.
- **The branching cost persists:** A + B-only witnesses (174) beats B (171).
- **Preservation holds:** ordinary is 60 for every main arm; without first generation (G),
  46.
- **Efficiency (OURO-EFF, descriptive):** CPU per valid solve is about equal across arms (deep: A 4.126,
  B 4.095, D 3.971 s). No efficiency signal.

**Decision, by the rule committed before the run: H1 fails, so the task generator lacks headroom.** The bounded round
is over, with no further redesign.

**Where OUROBOROS stands after this round:**
- **Acquired cognition improves further acquisition:** strong, at matched CPU, across sampled structural families
  (development evidence).
- **Feedback-acquired mechanisms improving downstream reasoning beyond compute-matched acquisition:** not
  demonstrated. With the current substrate, first-generation witnesses plus forward search leave little downstream
  headroom on the tasks we can generate, so the witness route does not reach the downstream link.

**Options (for Astra and Frank):**
1. Freeze an independent confirmation of **link 1 alone** (acquisition under feedback, CPU-matched, independently
   authored operator families).
2. Pursue the downstream link through another route: acquired representations, retrieval mechanisms, or structural
   transfer (EVENT HORIZON / WORMHOLE).
3. Test OURO-EFF where solve rates saturate.

### OURO-0 dev pilot — Headroom of the OUROBOROS v0 design, before freezing (2026-12-03; dev)
**Files:** `docs/OUROBOROS_V0_PROTOCOL_DRAFT.md` (not frozen); `examples/ouro0_dev.py`;
`results/ouro0-dev-2026-12-03/pilot.json`.

**Pre-freeze fixes to the length index** (Astra's audit of 60b32e4):
1. **Single offset only:** only singleton length relations index. A multi-offset relation may need different
   offsets on different examples, and general retrieval is not implemented. Tested: a {0, −1} relation scans the
   full pool.
2. **Cache keyed by implementation:** relations are cached per operator *implementation* (code, constants, closure)
   and certification domain. Tested: the same name and signature with different code gives a fresh relation.
3. **Ablation:** a witness-first scan without the index costs exactly what SEL1G costs on the 7 losses
   (570,773 vs 570,773 operations; the same results), so **the gain
   is the index, not the search order**. SEL1GI after the fixes: 118,229 operations
   (unchanged). Output: `results/share0-index-v2-2026-12-03/`.

**Pilot setup:**
- **Arms A–G** as in the draft protocol. The acquisition arms reuse PROP-1B pilot 1's certified witness sets on its
  11 *development* operators: B is COSMOS-equipped discovery (16 witnesses), C forward (8), D forward at 4×
  candidates (10), E sham-equipped (8), and F the hand-written oracle (12).
- **Deployment:** a deterministic proxy of the frozen one (forward to a complete level 3, then guarded Selective with
  the length index at 200k operations).

| distribution | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| ordinary (CA2 dev 4, 80) | 61 | 61 | 61 | 61 | 61 | 61 | 48 |
| new-op (seed 790, 88) | 76 | 83 | 81 | 83 | 81 | 83 | 82 |
| mixed (seed 791, 88) | 85 | 85 | 86 | 86 | 86 | 86 | 84 |

**Findings:**
- **Utility and preservation look healthy on dev data.** B − A = +7 on new-op with no ordinary-task loss.
- **Oracle headroom:** 18.9 % of backward-needing new-op tasks, above the 15 % gate.
- **First generation is essential:** without it at deployment (G), ordinary tasks drop from 61 to 48.
- **The primary comparison B − D is 0 everywhere.** The witnesses that matter downstream are found without feedback
  at matched compute. The feedback-only witnesses (the tier-H rearrangements) are not needed by these tasks.
- **The mixed generator has no headroom** (oracle +1): wrapping a new operator in an old context made tasks easier.

**Decision:** the protocol is **not frozen**. Gate H2 (feedback-specific headroom) fails by design with operators
like these. The next step is an operator and distribution design step on development material:
- operators whose useful witnesses are compositions of first-generation inverses
- tasks where generic first-generation decompositions cannot substitute for them

The confirmation operators are then authored independently from a property-level spec, and never from our witnesses.

### SHARE-0 — Where backward work goes, and a length index that removes the second-generation cost (2026-12-03; dev)
**Files:**
- `examples/share0_headroom.py`: instrumentation, no engine change.
- `examples/share0_index.py`.
- `exnihilo/backward.py`:
  - the `Backward._scan` and `_try_entry` hooks (behaviour unchanged; parity tests pass)
  - `length_relation`
  - `Selective(index=True)`
- `Genesis.reason(selector='sel1gi')`.
- Tests in `tests/test_backward.py`:
  - the indexed variant never loses a solution with an unbounded budget
  - the derived `d_cons` / `d_snoc` relation is {-1}
- Outputs: `results/share0-headroom-2026-12-03/`, `results/share0-index-2026-12-03/`,
  `results/share0-fixedtime-2026-12-03/`.

**1. Headroom first** (Astra). Tasks and deterministic tables are those of the removal diagnostic (forward to a
complete level 3); budget 1M operations.
- **Repeated sub-goals have almost no headroom left.** On the 7 backward losses:

  | | first gen | ALL (unguarded) | SEL1G |
  |---|---|---|---|
  | expansions / unique goals | 221 / 121 | 1304 / 485 | 1189 / 578 |
  | operations inside repeated subtrees | 15% | 22% | **0%** |

  SEL1G's failure memo already skips every complete repeat, which is why the memo ablation in SEL-1 showed nothing.
  **Memoization cannot deliver the ~73 % reduction.**
- **99.9% of backward operations are one-sided pool scans.** The cost is scans per
  *distinct* goal: SEL1G explores 4.8× more distinct goals than first generation.
- **Scan breakdown** (SEL1G on the 7 losses):
  - 81 % of scan applications are list-pool scans by `d_cons` arg 0, `d_snoc` arg 1 and `d_ins1` arg 1.
  - Only **2.4 %** of list-pool entries are length-compatible with the goal.
  - A length filter would skip 79.4% of all scan applications.
- **ALG-0 (analytical):** the 5 list-permutation witnesses of both generations (reverse, rotl, rotl2, revtail, swapends)
  give n=3: 155 sequences → 6 distinct; n=4: 155 sequences → 24 distinct; n=5: 155 sequences → 40 distinct; n=6: 155 sequences → 46 distinct; n=7: 155 sequences → 48 distinct; n=8: 155 sequences → 50 distinct.
  - The redundancy is real (3–4× at n ≥ 5, 26× at n = 3), but equal permutations give equal goal vectors, which the
    memo already merges.
  - On this evidence ALG-0's savings in search are already captured. Its value would lie in *not exploring* permuted
    goals at all, which remains untested.

**2. The length index.**
- **The relation comes from the operator.** For a list-valued binary operator whose given argument is a list, the set
  `len(other) − len(result)` is derived from the **operator's own behaviour** on the certification domain (for
  `d_cons` arg 0 it is {−1}). It is an invariant Cosmos could acquire itself, which connects to VOID.
- **How it is used:** in guarded passes, `Selective` retrieves only the pool entries whose per-example length vector
  matches `len(y) + c`, from an index, instead of scanning.
- **Fallback:** the relation is bounded-domain evidence, so the unguarded exhaustion fallback still scans the full
  pool.

On the 7 backward losses:

| arm | valid at 200k | valid at 1M | mean ops to completion | mean backward time |
|---|---|---|---|---|
| BASE | 7/7 | 7/7 | 154,817 | 2.699 s |
| ALL | 0/7 | 0/7 | 1,163,007 | 18.318 s |
| SEL1G | 1/7 | 7/7 | 570,773 | 8.141 s |
| SEL1GI | 7/7 | 7/7 | 118,229 | 1.219 s |
| BASE-GI | 7/7 | 7/7 | 21,909 | 0.218 s |

- **Cost drops 79 % against SEL1G.** With both generations the index brings the cost **below first generation
  without it** (155k → 118k operations).
- **First generation alone gets 7× cheaper** (BASE-GI).
- **Searches that end without a solution stay expensive,** because of the full-scan fallback. The protected schedule
  (SCHED-1) keeps them from starving forward search.

**3. Fixed time, 10 s** (dev: the SEL-1 loss tasks and organisms; P20-50-30 for every arm, so the same deployment
policy is used for both organisms).

| arm | NEWOP / 88 | CA2 / 160 | total / 248 | lost vs first-gen sel1gi | mean wall |
|---|---|---|---|---|---|
| first generation, selector all | 80 | 121 | 201 | 0 | 2.645 s |
| first generation, sel1gi | 80 | 121 | 201 | 0 | 2.546 s |
| both generations, sel1g | 83 | 115 | 198 | 6 | 2.671 s |
| **both generations, sel1gi** | 83 | 121 | 204 | 0 | 2.505 s |

**With the same deployment policy, the second-generation witnesses are net positive with zero losses:** 204 vs 201,
which is +3 on NEWOP; the CA2 harm is gone (121 = 121).

**Reading (development).**
- **What this is:** the first positive net downstream utility of witnesses acquired through feedback (PROP-1B), once
  the deployment architecture (protected scheduler, goal-local guard, length index) stops accumulation from costing
  more than it adds.
- **Limits:**
  - The effect is small: +3 of 248.
  - It is measured on the development tasks where the architecture was iterated, after several labelled follow-ups.
  - The length index is heuristic beyond the certification domain.
- **Next:** freeze the deployment policy (`scheduled`, P20-50-30, `sel1gi`) and run the OUROBOROS v0 evaluation on
  fresh families (ordinary, new-operator, mixed). Arms:
  - first generation only
  - plus second-generation witnesses from feedback discovery (COSMOS-equipped)
  - plus second-generation witnesses from discovery without feedback (FWD), and from compute-matched discovery (FWD+)
  - plus sham witnesses
  - plus oracle new-operator witnesses
  - the removal intervention

  The task generator over the new operators needs more headroom to give the test power; that is a design point for
  the protocol.

### SCHED-1 — Protected, exactly resumable reasoning schedules (2026-12-02; dev, on the SEL-1 loss tasks)
**Files:**
- `exnihilo/schedule.py`:
  - `ResumableEnumerator`, a subclass; `search.py` is pinned by PREREG_PROP1A and unchanged.
  - `run_schedule` and the named plans.
- `Genesis.reason(policy='scheduled', plan=..., selector=...)`.
- `tests/test_schedule.py`:
  - sliced and uninterrupted runs traverse the **identical candidate and trial sequence** under the legacy and
    accelerated profiles
  - early stop at the target
  - a capped backward phase cannot consume the protected forward continuation
- `examples/sched1_fixedtime.py`, output `results/sched1-fixedtime-2026-12-02/`.

**Design (fixed policies; no learned scheduler):**
- **Phases:** a plan is a list of (mode, share) phases over one deadline. Unused time carries forward, and the last
  forward phase gets the remainder.
- **Plans:**
  - W20R: forward 20 %, then backward up to the deadline (the PROP-1A allocation, now with exact continuation)
  - P20-50-30: backward capped at 50 %
  - P20-30-50: backward capped at 30 %
- **Pluggable modes:** modes are callables, so future reasoning modes join without replacing the scheduler.
- **Backward is not yet resumable:** a capped backward phase loses its partial search.

**Fixed time, 10 s.** These are development data: the same tasks and saved organisms as the SEL-1 fixed-time run,
where the losses were found. 12 workers, load 19.0 % / 20.0 %, worker profiles ['accelerated'].

| arm | NEWOP / 88 | CA2 / 160 | total / 248 | CA2 resumed-forward returns | CA2 mean wall |
|---|---|---|---|---|---|
| OLD-BASE | 80 | 120 | 200 | 4 | 4.371 s |
| OLD-ALL | 83 | 111 | 194 | 0 | 4.361 s |
| W20R-BASE | 80 | 121 | 201 | 4 | 3.291 s |
| W20R-ALL | 83 | 111 | 194 | 0 | 3.638 s |
| P235-BASE | 80 | 121 | 201 | 4 | 3.292 s |
| P235-ALL | 83 | 113 | 196 | 2 | 3.625 s |
| P235-ALL-SEL1G | 83 | 113 | 196 | 1 | 3.493 s |
| P253-ALL | 82 | 111 | 193 | 4 | 3.7 s |

**Findings:**
1. **Protection fixes the starvation losses.** Of the 3 resumed-forward losses, P20-50-30 recovers 2 and P20-30-50
   recovers all 3. P20-30-50 then gives backward search too little time and loses others, so its total does not
   improve.
2. **Exact continuation changes solves by +1** (W20R-BASE vs OLD-BASE). Because forward search now stops at the
   target, mean wall per task drops (CA2 4.37 → 3.29 s). It does not change what is reached in 10 s.
3. **The 7 branching-cost losses stay lost under every schedule and selector.** They need a backward search about 4×
   cheaper (the removal diagnostic: about 650k operations with SEL1-G vs about 155k for first generation). No
   allocation of the same 10 s provides that.
4. **Second-generation witnesses are still not net positive at fixed time:** the best arm with them reaches 196 vs
   201 for first generation only. They remain +3 on NEWOP.

**Decision.**
- **Plan:** P20-50-30 becomes the default plan for further development (it beats W20R with every witness and does
  not hurt first generation). It is not frozen yet.
- **Next:** reduce backward branching cost (step 2: shared sub-goal search and cheaper exploration orders), then
  freeze and evaluate on fresh families.

### Registered: SHARE-0 and ALG-0 (2026-12-02; both run 2026-12-03, see SHARE-0 above)
**SHARE-0, shared backward search.**
- **What:** task-local sharing of sub-goal results, both successes and exhausted searches.
- **Memo keys:** remaining depth, active-capability set, forward-table identity and the semantic constraints in force.
- **Comparisons:** depth-first (current) vs breadth-first, iterative deepening and cost-aware orders.
- **Provenance:** keep provenance and alternative derivations for equivalent sub-goals reached by different paths.
- **Target:** the 7 branching-cost losses (development diagnostics only).

**ALG-0, transformation-algebra headroom** (EVENT HORIZON × VOID × CONSTELLATION).
- **The problem:** the second-generation list witnesses are mostly inverses of list bijections (rotations, reverse-tail,
  swap-ends). Sequences of them reach the same permutation by many paths: rotl∘rotl = rotl2, and reverse∘reverse = id.
- **The diagnostic:** represent the resulting transformations directly (permutation representations, canonical forms,
  orbit representatives) with **manually constructed** representations first, as an architectural headroom check.
- **Measures:**
  - unique transformations vs explicit paths
  - representation overhead
  - downstream solves
  - behaviour across list lengths
- **Caveats:**
  - Bounded observational equivalence is not universal algebraic equivalence.
  - The current rotation operators must not be hard-wired as an architectural assumption.
- **Eventual hypothesis:** Cosmos discovers composition structure among acquired mechanisms and introduces
  representations that make Genesis reason more efficiently.

### SEL-1 audit (Astra, 2026-12-02, commit 712b88f) — corrections and removal diagnostic (dev)
Astra statically audited `backward.py`, `genesis.py`, `search.py`, the SEL-0/1 runners, tests and raw rows. **The
negative SEL-1 deployment result stands.** Each finding below was verified against the code and rows.

**Corrections made:**
1. **Recursive guard-state bug (real).**
   - **What was wrong:** `Selective._solve` replaced the shared one-sided indexes with a goal-filtered list and recursed
     with it installed. Child goals therefore inherited exclusions justified only by their parents, and the
     failure-memo key (goal, depth) did not capture the path-dependent witness set.
   - **Fix:** `Backward` reads one-sided witnesses through a hook (`_one_sided`) whose default is the previous
     behaviour, so parity with the confirmed engine still passes. `Selective` overrides it with a goal-local filtered
     view and never mutates shared state.
   - **New test** (`GuardIsolation`): `pair` is excluded at a 3-element parent but offered at every 2-element child,
     and every goal gets the same view on every path.
   - **Consequence:** **SEL1-G results recorded before this fix (SEL-1 sections 1–3) are confounded by the bug.**
2. **The image guard is a heuristic, not sound pruning.**
   - A failed reconstruction does not prove that a goal lies outside the operator's image (certification is bounded).
   - The guard now uses only certified image witnesses (runtime records carry `certified`) and applies the same
     kernel kind checks as ordinary reconstruction.
   - Its exclusions are deferrals: the unguarded pass keeps them reachable.
   - True image-exclusion certificates are a possible VOID acquisition target.
3. **Explicit policy.** Genesis now has a named selector, `selector='sel1g'`; the fixed-time runner no longer
   monkey-patches `Selective`.
4. **Provenance.**
   - The fixed-time summary's stamp said `legacy` because the parent process generated it, while every worker ran
     `accelerated`. The runner now stamps the worker profile and records `worker_profiles`.
5. **Measurement.** At CA2 200k operations:
   - The guarded pass *without* fallback used 35 % fewer operations than ALL (49,129 vs 75,732).
   - **SEL1-G with fallback used 14.5 % fewer** (64,778).
   - First generation alone used 37,453.
   - Operation counts are not homogeneous work units: one witness application can cost very different amounts.
6. **Priors.** The fixed-time organisms were cold-start (no reasoning history between admission and evaluation), so
   `witness_priors()` was empty there, while the deterministic harness used SEL-0 training priors. SEL-0's priors also
   credit witnesses by *operator occurrence*, not by exact causal contribution. Cold-start, trained and continually
   adapting selection must be evaluated separately.

**Removal diagnostic** (`examples/sel1_removal.py`, `results/sel1-removal-2026-12-02/`):
- **Tasks:** the **10 actual** fixed-time losses (G-BASE valid, G-ALL not): 7 solved backward and 3 by resumed
  forward search under G-BASE, and plain forward search also solves those 3. Plus 1 gained task, 10 both-solved and 5
  neither-solved controls. No sealed data.
- **Deterministic setup:** forward search runs to a complete level 3; the witnesses come from the saved organisms;
  the guard is corrected.
- **Backward losses:**
  - The 7 backward losses are solved by first-generation backward search in a median
    161k operations (2.845 s).
  - With every witness, the search does not finish within 1M operations or 20 s; ALL solves 0 of 7
    at 1M.
  - **Corrected SEL1-G solves 7 of 7 at 1M operations,** but needs a median
    648k operations (11.453 s). That is more than a 10 s budget leaves after
    forward search. At 200k it solves 1 of 7.
- **The resumed-forward losses are starvation, confirmed.**
  - First-generation backward search on these 3 tasks *exhausts* in a median 1.181 s,
    leaving time for forward search to resume.
  - With every witness, exhaustion takes a median 7.842 s.
  - In the fixed-time run, G-ALL returned **0** resumed-forward candidates, against 5 for G-BASE.
  - `_reason_bidirectional` gives backward search the whole remaining deadline, and `Enumerator.run` re-creates
    generators at unfinished levels, so resumption is not an exact continuation.
- **No single culprit; the harm is cumulative branching.** Second-generation groups on the 11 loss+gain tasks, at 1M
  operations (ALL 1, BASE 8):

  | group | ALL − group: valid | BASE + group: valid | BASE + group: mean ops |
  |---|---|---|---|
| `d_diff2` | 1 | 8 | 143k |
| `d_duphead` | 1 | 8 | 142k |
| `d_ins1` | 7 | 8 | 236k |
| `d_lin` | 1 | 8 | 143k |
| `d_plus13` | 1 | 8 | 143k |
| `d_plus7` | 1 | 8 | 143k |
| `d_revtail` | 7 | 8 | 296k |
| `d_rotl` | 1 | 8 | 212k |
| `d_rotl2` | 5 | 8 | 273k |
| `d_swapends` | 5 | 8 | 186k |
| `d_wrap` | 7 | 8 | 201k |

  - No group harms on its own: BASE + any group keeps all 8.
  - Removing one group from ALL never fully recovers.
  - Each list group roughly doubles backward cost.
  - **Mechanism:** most second-generation list witnesses are inverses of list *bijections* (rotations, reverse-tail,
    swap-ends). They rebuild *every* list goal, so no image guard can defer them, and each multiplies the branching at
    every recursion depth.

**Implications, with priority order following Astra:**
1. **A protected, resumable reasoning portfolio.** Backward search must not starve forward search, and resumption
   should be an exact continuation, as in MS1's lesson.
2. **Control of always-applicable witnesses.** Task-local behavioural equivalence: share the search of identical
   sub-goal vectors across paths, and recognise orbits of bijections, such as rotl∘rotl = rotl2 and
   reverse∘reverse = identity. Do not merge witnesses irreversibly.
3. **A cheap indexing-headroom diagnostic** for one-sided pool scans.
4. **Then freeze** the strongest corrected policy and evaluate it on fresh ordinary, new-operator and mixed families.
   The second-generation archive stays unchanged.

No learned selector and no new acquisition until then.

### SEL-1 — Deterministic selective activation of acquired witnesses (2026-12-02; dev): **partial, not yet a credible deployment architecture** (SEL1-G rows below predate the guard-isolation fix; see the SEL-1 audit above)
**Files:**
- `exnihilo/backward.py` `Selective`, with tests in `tests/test_backward.py` (equivalence with every feature off;
  completeness with an unbounded budget; memo reset).
- `exnihilo/genesis.py`: `reason(..., selector='sel1')` and `witness_priors()`.
- `examples/sel1_selection.py`: deterministic budgets, the same tables as SEL-0. ALL and BASE reproduce SEL-0 task by
  task (0 mismatches), so SEL-0's PROG / RAND / ORACLE-SEL rows are reused exactly.
- `examples/sel1_fixedtime.py`: Genesis end to end at 10 s on fresh dev data.

**Mechanisms** (Astra's list):
- **typed applicability:** witnesses indexed by kind
- **image guard:** an operator's one-sided scans are skipped on a goal none of its certified inverse/decompose
  witnesses rebuild; sound on the certification domain, heuristic beyond it
- **cost and utility ordering**
- **progressive passes with a retained fallback:** no knowledge is ever discarded
- **failure memo:** reset whenever the active set changes

**1. Operation budgets** (valid solves; NEWOP 132 tasks, CA2 240 tasks):

| policy | NEWOP 50k | NEWOP 200k | CA2 50k | CA2 200k |
|---|---|---|---|---|
| ALL (unrestricted) | 113 | 114 | 179 | 180 |
| BASE (first generation only) | 102 | 112 | 178 | 193 |
| SEL1 (pre-specified, progressive) | 113 | 113 | 179 | 180 |
| SEL1 without guard | 113 | 115 | 179 | 189 |
| SEL1 without memo | 113 | 113 | 179 | 180 |
| one guarded pass, no fallback (ablation) | 113 | 118 | 179 | 196 |
| **SEL1-G** (labelled follow-up) | 113 | 118 | 179 | 196 |
| ORACLE-SEL (SEL-0) | 119 | 122 | 196 | 197 |

- **The pre-specified SEL1 does no better than ALL.** Its budget-split progressive passes end in an unguarded fallback
  that is ALL's slow search, run with about 60 % of the budget.
- **The guard is the active ingredient;** the memo contributes nothing measurable.
- **SEL1-G** is a labelled follow-up designed after seeing run 1's ablations. It runs one guarded pass on the full
  budget and falls back to unguarded search only if the guarded search is *exhausted*, which keeps completeness
  (tested).
  - **CA2 at 200k:** 196 against the oracle's 197 and BASE's 193, with 0 losses against ALL or BASE.
  - **NEWOP at 200k:** 118 (ALL 114, oracle 122).
  - At 50k, nothing helps.

**2. Archive scaling** (200k ops; +n genuine witnesses irrelevant here: one-sided witnesses of synthetic binary
operators, inverses of synthetic list operators, and redundant copies of first-generation witnesses):

| policy | NEWOP +0 | +64 | +192 | CA2 +0 | +64 | +192 |
|---|---|---|---|---|---|---|
| ALL | 114 | 114 | 112 | 180 | 180 | 179 |
| SEL1 | 113 | 112 | 112 | 180 | 179 | 179 |
| SEL1-G | 118 | 115 | 112 | 196 | 194 | 179 |

- **SEL1-G's advantage erodes as irrelevant knowledge accumulates** (CA2: 196 → 194 → 179).
- **Why:** the guard only covers operators that have inverse/decompose witnesses. One-sided witnesses with no image
  witness, and redundant copies, still cost full scans.
- **ALL itself barely degrades here** (180 → 179). The synthetic witnesses are cheap or rarely applicable, so this
  scaling test is weak. The degradation that matters came from a few specific second-generation witnesses.

**3. Fixed time** (Genesis, 10 s, selector overhead included):
- **Data:** fresh dev data not used by SEL-0/1: NEWOP seed 779 (88 tasks) and CA2 dev families 5–6 (160).
- **Machine:** 12 workers, load 21 % / 14 %.
- **Admission:** the 16 second-generation witnesses entered Genesis through EX-0 with receiver re-certification;
  16 of 16 were admitted.

| Genesis arm | NEWOP / 88 | CA2 / 160 | mixed / 248 | mean wall (CA2) |
|---|---|---|---|---|
| forward only | 60 | 55 | 115 | 11.06 s |
| first generation | 80 | 120 | 200 | 4.37 s |
| + second generation, unrestricted | 83 | 111 | 194 | 4.37 s |
| + second generation, SEL1-G | 83 | 113 | 196 | 4.327 s |

- **First downstream gain of the second-generation witnesses:** +3 on NEWOP at fixed time (83 vs 80), with 0 lost.
  This is development evidence and small.
- **The harm on an irrelevant distribution remains:** −9 on CA2. SEL1-G recovers only 2 of the 9, so the mixed total
  is still below first generation only (196 vs 200).
- **Selector overhead is negligible:** wall time is unchanged.

**Reading.**
- On operation budgets, the guard recovers most of the selection headroom at 200k (post hoc, SEL1-G).
- At fixed time on fresh data, it recovers little.
- It does not stop degradation when irrelevant one-sided or redundant witnesses accumulate.
- **SEL-1 is therefore not yet a credible deployment architecture.**

**Next, before OUROBOROS cycle 3:**
- **Diagnose:** which second-generation witnesses cause the CA2 losses at fixed time. A cheap per-witness-group removal
  on the losing tasks.
- **Then two mechanisms the scaling test points to:**
  - behavioural de-duplication of witnesses at admission (identical behaviour on probes → one active copy)
  - exhaustion-triggered widening by prior utility
- **Data:** test both on fresh dev data.
- **No learned selector (SEL-2) yet.**

### PROP-1A-EXT — Sealed, independently authored external test (PREREG_PROP1A_EXT.md; 2026-12-02): **CONFIRMED**
**Files:**
- `examples/prop1a_external.py`, pinned and verified before start.
- Family `prop1a-ext-sealed-v1`: sha256 `eaa6849d…63df56`, authored by isolated Codex, never viewed. 168 programs: 166
  usable tasks in 12 kept families (2 excluded as constant on the visible cases).
- Output: `results/prop1a-ext-2026-12-02/`. Only aggregate analysis was read; per-task rows hold programs derived from
  sealed tasks.

**Mechanism:** the frozen PROP-1A mechanism (v2 archive, corrected engine, W20R, accelerated), 10 s per task, 12
workers.

**Machine:** not compromised.
- Pre-run load 18.0 %, probe 57717.
- In-run / calibration ratio 0.966; post / pre ratio 0.945.

**Two earlier launch attempts were refused by the pre-run gates** and produced no outcome; their `pre.json` and
`validity.json` are kept:
- `-notstarted-load43`: load 43 %.
- `-notstarted-throughput41k`: probe 41.4k while the machine was in interactive use.

| arm | valid / 166 | visible-only | backward returned / valid | censored mean time to valid |
|---|---|---|---|---|
| B | 46 | 5 | 0 / 0 | 7.636 s |
| B+ | 47 | 5 | 0 / 0 | 7.628 s |
| SHAM | 45 | 5 | 2 / 2 | 7.707 s |
| HAND | 89 | 15 | 63 / 52 | 5.408 s |
| COSMOS | 99 | 13 | 71 / 62 | 5.004 s |
| HAND-G | 99 | 15 | 73 / 62 | 4.969 s |

| contrast (per-family difference in valid proportion, bootstrap 95 % CI over 12 families) | mean [CI] | families better / worse | gained / lost |
|---|---|---|---|
| COSMOS - B | +31.6 pp [22.6, 39.3] | 11 / 0 | 53 / 0 |
| COSMOS - B+ | +30.9 pp [22.6, 38.1] | 11 / 0 | 53 / 1 |
| COSMOS - SHAM | +32.1 pp [22.6, 40.5] | 11 / 0 | 54 / 0 |
| COSMOS - HAND-G | +0.0 pp [-1.8, 1.8] | 1 / 1 | 1 / 1 |
| COSMOS - HAND | +5.9 pp [2.4, 9.5] | 6 / 0 | 11 / 1 |
| B+ - B | +0.6 pp [0.0, 1.8] | 1 / 0 | 1 / 0 |
| SHAM - B | -0.6 pp [-2.4, 1.2] | 1 / 2 | 1 / 2 |

**Verdict: CONFIRMED** by the preregistered rule: the CI lower bounds of COSMOS − B, − B+ and − SHAM are all above 0.
The leave-one-family-out COSMOS − B ranges from 29.2 to
34.4 pp.

**Secondary (descriptive):**
- **No harm on easy tasks:** on the 46 tasks B solves, COSMOS solves all 46.
- **Gains by authored size:**

  | size | tasks | B | COSMOS |
  |---|---|---|---|
  | 2–4 operators | 51 | 40 | 44 |
  | 5–7 operators | 63 | 3 | 35 |
  | 8–12 operators | 52 | 3 | 20 |

- **Every output form benefits:**

  | form | tasks | B | COSMOS |
  |---|---|---|---|
  | number | 60 | 17 | 29 |
  | list | 57 | 19 | 41 |
  | nested | 49 | 10 | 29 |

- **COSMOS ties HAND-G** (99 = 99, CI [−1.8, 1.8] pp). On the generator families it was 4.2 per family below. No
  equivalence is claimed, as the protocol requires.
- **Overfit is higher than in PROP-1A:** 9 of 71 COSMOS backward returns fit only the visible cases (13 visible-only
  in total vs 5 for B). In PROP-1A-C it was 10 of 422. Eight hidden cases per task are the same for every arm.
- **Amortization:** 1.483 discovery CPU s per task here, or
  4.65 s per extra valid solve. B+ (that compute as forward search) gains 1.

**Reading.**
- **Shown:** on a sealed, preregistered, one-shot test with tasks independently authored by another model under a
  method-free spec, witnesses that Cosmos acquired autonomously more than double Genesis's valid solves at 10 s
  (46 → 99 of 166). Matched compute and sham witnesses give nothing.
- **Registry:** `confirmatory: confirmed` for PROP-1A.
- **Not shown:**
  - generalization beyond this author and spec (one LLM author; author style is shared across families)
  - correctness beyond the bounded certification domain
  - business value
- **Novelty:** the witness forms, the engine and the validation machinery are ours. Witness functions are reproduced
  machinery (FlashMeta/PROSE). Cosmos discovered the executable mechanisms inside that scaffolding.

### REL-1 (registered, not started) — Backward overfit and hypothesis discrimination (2026-12-02)
- **The problem:** in the sealed external test, 9 of 71 COSMOS backward solutions fit the visible cases but fail
  hidden ones (13 visible-only in total vs 5 for B). Backward search builds *plausible* explanations efficiently, and
  plausibility is not correctness.
- **The plan:** integrate PROP's construction with Genesis's existing hypothesis discrimination (experiment C:
  `Genesis.hypotheses`, `experiment`, `update`). Gather competing explanations, choose discriminating inputs, and
  consolidate only well-supported mechanisms.
- **Priority:** after SEL. It matters most in EDEN, where observations will not always determine the explanation.
- **Constraint:** the sealed tasks and the programs derived from them are spent and must not be inspected to tune this.

### SEL-0 — Capability-selection headroom: accumulated witnesses slow Genesis, and selection would recover it (2026-12-02; dev diagnostic)
**Files:** `examples/sel0_selection.py`; output `results/sel0-2026-12-02/` (`summary.json`, `rows.json`). The design,
policies and decision rule are in the runner's docstring, written before the run.

**Setup:**
- **Witness pool:** the organism after two acquisition rounds. BASE is the 18 PROP-1A witnesses (15 engine entries);
  NEW is the 16 second-generation witnesses that COSMOS-equipped discovery certified in PROP-1B pilot 1.
- **Engine and budgets:** the engine is unchanged (`Gen1Counted` via `TagGen`). Budgets are deterministic: forward
  20k candidates, then backward 50k or 200k operations. 6 workers; CPU load 20 % / 18 %.
- **Task sets** (both development data):
  - NEWOP: PROP-1B's generator with the new operators, 132 tasks.
  - CA2: dev families 1–3, 240 tasks, where NEW is irrelevant.
- **Training for UTIL:** NEWOP seed 778 plus CA2 family 4, 124 tasks; 20 of 31 witness slots were ever on a solution
  path.

**Valid solves (budget-exhausted in brackets):**

| policy | NEWOP 50k | NEWOP 200k | CA2 50k | CA2 200k |
|---|---|---|---|---|
| BASE | 102 (27) | 112 (4) | 178 (59) | 193 (7) |
| ALL | 113 (16) | 114 (15) | 179 (58) | 180 (57) |
| PROG | 113 (16) | 117 (12) | 179 (58) | 194 (43) |
| UTIL | 108 (21) | 116 (13) | 178 (58) | 193 (43) |
| UTIL-PROG | 113 (16) | 114 (15) | 178 (58) | 179 (57) |
| RAND | 102 (27) | 118 (10) | 175 (61) | 193 (43) |
| ORACLE-SEL | 119 (0) | 122 (0) | 196 (0) | 197 (0) |
| ORACLE-W | 114 (15) | 118 (11) | 180 (57) | 194 (43) |

**Findings:**
1. **Accumulated knowledge harms a distribution where it is irrelevant.** On CA2 at 200k operations, adding the 16
   second-generation witnesses lowers valid solves from 193 (BASE) to 180 (ALL), and budget-exhausted tasks rise from
   7 to 57. ALL barely benefits from four times the budget (179 → 180). This is the branching cost seen in CA2, H28 and
   PROP-1B, measured directly on the organism's own acquired knowledge.
2. **Selection headroom exceeds the pre-stated 2 % threshold everywhere:**
   - ORACLE-SEL − ALL = +6 / +8 on NEWOP and +17 / +17 on CA2.
   - With the right witness subset, solutions cost about 500–1,200 operations instead of 16,000–76,000.
   - **Caveat:** the oracle uses the solution path ALL finds with 10× the budget. Part of its gain is "the 10× result
     at a fraction of the cost". It is an upper bound for selection given this knowledge, not a policy.
3. **Cheap fixed policies capture little of it:**
   - None at 50k.
   - At 200k: BASE / PROG / UTIL capture 13–14 of 17 on CA2, and PROG 3 of 8 on NEWOP.
   - UTIL (witnesses ever on a training solution path) was **no better than a random subset of the same size**
     (RAND).
4. **Knowledge headroom remains small:** ORACLE-W (correct hand-written witnesses for the new operators) gives +1 / +4
   on NEWOP, as PROP-1B found. The bigger lever on this evidence is *which* knowledge is used, not adding more.

**Decision (rule fixed before the run):** headroom > 2 % on both sets and at both budgets, so selection is worth
pursuing. The cheap fixed policies tested do not capture it, so the next step is a slightly richer but still cheap
selection mechanism:
- per-goal applicability tests
- cost-aware ordering (for example, scanning one-sided witnesses last)
- progressive widening on failure

It will be tested against these fixed policies before any learned controller.

**Limitations:**
- Development data only.
- Path sets are at operator level (TagGen steps).
- The oracle is partly a budget oracle.
- One second-generation witness set (pilot 1).

### PI-1 — Persistent integration of acquired witnesses into Genesis (2026-12-02; engineering + dev check)
**Files:**
- `exnihilo/witnesses.py`: witnesses as EX-0 capabilities.
- `exnihilo/backward.py`: the core backward engine, with attribution.
- `exnihilo/genesis.py`: witness lifecycle and `reason(policy='bidirectional')`.
- `tests/test_backward.py` (8 tests) and `examples/genesis_witness_check.py`, output
  `results/genesis-witness-check-2026-12-02/`.

**What exists now** (Astra's eight requirements):

| requirement | implementation |
|---|---|
| acquisition | `Genesis.admit_witness(cap)`. EX-0 receiver checks: identity, re-execution of the producer's probes with the kernel interpreter, kernel-signature compatibility, and **independent re-certification** on the exhaustive domain. Only fully certified witnesses are admitted. |
| retention | `state['witnesses']`: capability, status, provenance, origins, utility, log, snapshots. Saved and loaded with the organism; the state hash covers membership and status. The section is absent until the first admission, so earlier organisms keep their hash (tested). |
| retrieval | active witnesses indexed by output kind and form (`backward.Backward`) |
| composition | recursive backward search over admitted witnesses (depth 3). Each solution returns the witness ids on its derivation path; a test requires a path of 2 or more witnesses. |
| evaluation | utility per witness: reasoning calls, applied, accepted, rejected, on solution path, and valid/invalid via `Genesis.feedback(task, valid)` (negative contributions included) |
| adaptation | `Genesis.adapt(min_applied)`: an explicit, logged deactivation of witnesses that never reach a solution or are judged invalid more often than valid |
| revocation | `set_witness_status(id, 'inactive' / 'revoked', reason)`. Revoked is terminal. `snapshot_witnesses` and `rollback_witnesses` restore membership and status. |
| provenance | `acquired` vs `human`, and `origins`: an identical implementation from another producer is recorded as convergent |

**Rules for the confirmed reference:**
- **Immutable:** `witnesses.load_archive` refuses any archive whose sha256 differs from the PREREG_PROP1A reference,
  and new discoveries enter as new capabilities with their own lineage.
- **Human witnesses:** the DSL-expressible PROP-0 witnesses (`human_witnesses`, origin `human:prop0`) are reverse,
  d_cons, d_snoc, pair, add and subtract. `concat` and `d_mul` have no typed-DSL form (`d_head` is number-typed; there
  is no division operator), so they cannot be EX-0 capabilities. EX-0 never transports code.

**Findings:**
- **Engine parity:** the core engine makes the same decisions as the confirmed engine (`prop1_parity.Gen1Counted`) on
  real forward tables (test on CA2 family 1).
- **Convergent discovery:** 4 of the 6 expressible hand-written witnesses (`reverse`, `d_cons`, `d_snoc`, `pair`)
  are *byte-identical* to the programs Cosmos acquired. Content addressing gives them the same capability id, now
  recorded with both origins. Cosmos's `add` and `subtract` witnesses are different programs from ours.
- **The integrated path delivers PROP-1A's effect** (development family 1, 80 tasks, 10 s, 8 workers, one shuffled
  pool, the same saved organism for every arm). These numbers reproduce the development replicate's 40 → 68 for
  family 1, so persistence costs nothing.

  | Genesis arm | valid / 80 |
  |---|---|
  | `reason(policy='plain')` | 40 |
  | `bidirectional` with every witness deactivated | 40 |
  | `bidirectional` with the admitted acquired witnesses | **68** (42 by backward search) |

- **A side effect of PREREG_PROP1A, recorded:**
  - **What changed:** pinning the whole import closure makes `pulsar.frozen_runner` treat every pinned script as
    frozen, including `pulsar_bench.py`. The only effect is that `GRAVITAL_PROFILE` is ignored for those scripts.
  - **The confirmation is unaffected:** all 4,800 confirmation jobs stamped `accelerated`, as the protocol specifies.
  - **Test updated:** `tests/test_pulsar.py`. `pulsar.py` is pinned, so the rule itself is not changed.

**Next.** The OUROBOROS v0 design draft is `docs/OUROBOROS_V0.md`: cycle-2 discovery run *through* Genesis equipped
with W1, with frozen, no-feedback, removal and sham controls. It waits on the PROP-1B pilot.
### PROP-1B — Do acquired witnesses help Cosmos discover NEW witnesses? (VOID/OUROBOROS; 2026-12-02; dev pilots)
**Files:** design `docs/PROP1B_DESIGN.md` (committed at 951797e before any run); runner `examples/prop1b_discover.py`
(imports the frozen PROP-1A modules, changes none); draft confirmation `docs/PROP1B_CONFIRM_DRAFT.md` (not run).
Outputs: `results/prop1b-pilot1-2026-12-02/` (C = 20,000), `results/prop1b-pilot2-c60k-2026-12-02/`,
`results/prop1b-pilot3-c5k-2026-12-02/`.

**Mechanism.** A witness slot of an unfamiliar operator becomes a synthesis task (10 samples, PROP-1A forms). One
forward run (accelerated FastGuided, C candidates) is shared by all arms. If it fails, the corrected engine
`Gen1Counted` (unchanged) runs on that run's behavior table with the arm's witness set (200,000 operations, depth 3).
Classification is PROP-1A's exhaustive bounded domain.

**Operators** (11, fixed before running, none in the discovery catalog; black boxes to discovery, not in its DSL):
- Tier E: `d_duphead`, `d_plus7`, `d_wrap`.
- Tier M: `d_rotl`, `d_revtail`, `d_plus13`, `d_ins1`, `d_lin`, `d_diff2`.
- Tier H (a witness needs 2+ chained witness steps at shallow forward depth): `d_swapends`, `d_rotl2`.
- There are 23 slots, 5 predicted inexpressible, each run on 3 sample seeds (69 instances per arm).

**Arms:** FWD (forward only), FWD+ (forward 4C, fresh engine), COSMOS (18 acquired certified), HAND (PROP-0's 8),
SHAM (matched sham).

**Machine:** 6 workers. CPU load at start/end was 71/76 % (pilot 1, other sessions running), 65/17 % (pilot 2) and
22/35 % (pilot 3). Budgets are counts, so load affects only the CPU columns.

**Discovery: certified slot instances of 69** (no partial results, no false discoveries on inexpressible slots in any arm)

| pilot (sample seeds) | FWD | FWD+ | COSMOS | HAND | SHAM | COSMOS−FWD gained/lost | COSMOS−FWD+ gained/lost |
|---|---|---|---|---|---|---|---|
| 1: C = 20k (0,1,2) | 27 | 33 | **54** | 54 | 27 | 27 / 0 | 21 / 0 |
| 2: C = 60k (3,4,5) | 33 | 39 | **53** | 53 | 33 | 20 / 0 | 14 / 0 |
| 3: C = 5k (3,4,5) | 18 | 27 | **48** | 48 | 18 | 30 / 0 | 24 / 3 |

- **Distinct slots with a certified witness** (pilot 1): FWD 9, FWD+ 11, COSMOS 18, HAND 18, SHAM 9.
- **Tier H** (pilot 1): COSMOS 6/6, FWD 0, FWD+ 0.
- **Examples:**
  - `d_swapends` → `d_cons(d_last(y), d_snoc(d_init(d_tail(y)), d_head(y)))`, self-inverse.
  - `d_rotl2` → two d_cons/d_snoc steps.
  - `d_lin` → `subtract(y, add(d_k7, b))`.
  - `d_diff2` arg 1 → a subtract one-sided step.
- **Cost** (mean CPU per instance, pilot 1): FWD 1.33 s, COSMOS 1.42 s (+7 %, 1,463 backward ops), HAND 1.41 s,
  SHAM 1.55 s (6,213 ops, all wasted), FWD+ 4.77 s. COSMOS beats FWD+ at about 30 % of FWD+'s CPU.
- **One overfit witness** (pilot 2, seed 5, `d_ins1` one-sided arg 0) was found by forward search and inherited by
  every arm. It was rejected by certification (domain fraction 0.37).
- **Pair accounting.** Decompose witnesses count only as certified pairs, as in PROP-1A. For `d_ins1` decompose arg 1,
  forward finds the half alone, but it is "certified" only in arms that also find arg 0. That accounts for 3 of
  pilot 1's 27 gained.

**Single reuse vs composition** (derivation of backward-found certified witnesses, after generic pruning of cancelling
unary witness pairs such as `reverse(reverse(.))`):

| pilot | COSMOS backward-certified: single step | composed (2+ steps) |
|---|---|---|
| 3: C = 5k | 21 | **6** (all tier H: 3 × `d_swapends`, 3 × `d_rotl2`) |
| 1: C = 20k | 24 | 0 |
| 2: C = 60k | 17 | 0 |

At 20k candidates or more, the forward table is deep enough that one acquired witness step suffices even for tier H.
Chaining appears only at a shallow forward budget. The chaining is done by the engine's fixed recursion
(inverse/decompose), not by a learned construction procedure. One-sided steps do not recurse in `Gen1Counted`.
**So the effect is ordinary reuse of acquired witnesses as search knowledge, with engine-supplied composition. It is
not a generalized witness-construction procedure.**

**COSMOS = HAND on every instance** (0 gained, 0 lost, in all three pilots).
- All discovered witnesses route through `reverse`, `d_cons`, `d_snoc`, `add` and `subtract`. Both sets contain these.
- HAND's extra `concat` and `d_mul`, and COSMOS's extra `d_single` and one-sided variants, were never needed.
- The operator set did not test concat- or d_mul-shaped operators (stated in the design).

**Downstream utility (pilot 1 witnesses; NEGATIVE: no headroom).** Tasks were `f(P(x))` / `f(P1(x), P2(x))`,
generated after discovery from seed 777, 12 per operator (132 tasks), with 8 visible and 8 hidden cases. New ops were
installed as primitives for every arm. Each task got one forward run (20k) and one table, then Gen1Counted (200k ops).
Arms: BASE = acquired witnesses; +X = BASE plus arm X's new witnesses; ORACLE = BASE plus hand-written correct
new-op witnesses (ceiling).

| tasks | forward valid | BASE | +FWD | +FWD+ | +COSMOS | +HAND | +SHAM | ORACLE |
|---|---|---|---|---|---|---|---|---|
| P of 3–5 nodes (design) | 77 | 112 | 114 | 114 | 114 | 114 | 114 | 118 |
| P of 5–6 nodes (labelled follow-up) | 66 | 117 | 118 | 119 | 117 | 117 | 118 | 120 |

- **The ceiling is small.** ORACLE adds only +6 and +3 over BASE. The acquired generic list and number witnesses
  (`d_cons`, `d_snoc`, `reverse`, `add`, `subtract`) already decompose these operators' outputs without knowing the
  operator.
- **Added witnesses have a branching cost.** Any added new-op witnesses (even FWD's 8 trivial ones) raise
  budget-exhausted tasks from 4 to 15 (design tasks).
  - COSMOS: +6 / −4 against BASE.
  - The new witnesses appear in 31 of the valid programs but mostly replace a BASE route.
- **Downstream utility of the newly discovered witnesses is not shown.** That is a property of this task generator
  and the current all-witnesses access policy. It does not show that the witnesses are useless.

**Verdict (dev).**
- **Discovery: supported in 3 pilots.** Discovery equipped with acquired witnesses certifies about twice as many new
  witnesses as forward discovery: +20 to +30 instances, 0 lost, beating 4× forward compute, with no false
  discoveries. Matched sham witnesses give exactly 0.
- **It is single-witness reuse.** Composition appears only at a shallow forward budget, by the engine's fixed
  recursion.
- **Human-written witnesses are indistinguishable** on this operator set.
- **Downstream: negative (no headroom).**

**Limits:**
- the operator set and expected forms were written by this session (not independently authored)
- small set (23 slots)
- 3 sample seeds per pilot
- the discovery forms and certification domain are PROP-1A's (human-specified)
- the downstream generator leaves almost no headroom over BASE

**Provenance:**
- Source commit 951797e plus the runner as committed with this section (discovery code unchanged since the runs).
- The pilot stamps record the parent process's default pool mode. Workers ran `pulsar.profile('accelerated')`
  (fixed in the runner after the runs).

Registry: PROP-1B.
### PROP-1A-EXT (preparation record) — Sealed external evaluation prepared (PREREG_PROP1A_EXT.md, frozen at 52f6665 before authoring)
**Why.** Astra asked for an independently authored, sealed test of PROP-1A with other structures, output forms and
compositions. PROP-1A-C used new seeds of the development generator.

**What exists:**
- **Spec:** `research/task_spec_prop1a_ext.md`. It contains no method language and asks for:
  - 12 themed families × 14–18 tasks
  - a 2–12 operator size spread
  - number / list / nested outputs
  - four input regimes
- **Family:** `prop1a-ext-sealed-v1`, sha256 `eaa6849d…63df56`, 168 programs. Codex authored it, isolated, on
  2026-12-02. It is sealed and has not been viewed.
- **Runner:** `examples/prop1a_external.py`. It imports the confirmed mechanism unchanged; every shared pin is
  byte-identical to PREREG_PROP1A.
- **Primary statistic:** COSMOS − B, the per-family difference in valid proportion, with a bootstrap over families.
  The controls are B+ and SHAM.

**Smoke tests (fake families only, 4 workers, 2 s):**
- The pipeline ran end to end, including 12 backward solutions.
- Exclusions and family drop worked.
- The refusal paths worked: unpinned code, unregistered family, sealed path, reused output directory.

**Status:** no validity check, search or evaluation has been run on the sealed family. Frank or Astra schedules the run
on an idle machine.

**Note for the run:** on 2026-12-02 the pre-run probe read 43,351, below the 48,450 start gate, because other sessions
were loading the machine.

### PROP-1A-C — Confirmation on fresh families (PREREG_PROP1A.md, frozen at 3f0e191 before the run; 2026-12-02): **CONFIRMED**
**Files:**
- `examples/prop1a_confirm.py`, the runner; it is pinned and verified all 20 pinned hashes before starting.
- `results/prop1a-confirm-2026-12-02/` (`analysis.json`, `run_info.json`, `rows.jsonl`, `time_posthoc.json`).

**Design:**
- **Families:** CA2 seeds 54–63, verified unused: 800 tasks.
- **Frozen mechanism:** the v2 archive of 18 acquired witnesses (unchanged), the corrected generic engine, the W20R
  schedule and the accelerated profile.
- **Budget:** 10 s, 12 workers, one shuffled job list.

**Machine:** not compromised by the preregistered rule.
- Pre-run load 13 %; single-process probe 56.5k (reference 57k).
- In-run sentinel median / calibration median = 0.94 (threshold 0.75).
- Post / pre probe = 0.99 (threshold 0.85).

| arm | valid / 800 | per family (54–63) |
|---|---|---|
| B: PULSAR forward | 359 | 39 24 35 51 40 33 40 31 32 34 |
| B+: amortized discovery CPU (+0.31 s per task) | 360 | 39 24 35 51 41 33 40 31 32 34 |
| SHAM: random programs in the witness slots | 357 | 39 25 38 47 38 32 40 31 32 35 |
| HAND: PROP-0 engine | 498 | 57 43 50 54 52 45 59 41 49 48 |
| **COSMOS: acquired witnesses** | **611** | 65 55 67 59 65 52 72 56 57 63 |
| HAND-G: hand-written witnesses, corrected engine | 653 | 67 65 71 64 67 58 74 59 58 70 |

| contrast (per family, bootstrap 95 % CI) | mean | CI | families better | gained / lost |
|---|---|---|---|---|
| **COSMOS − B (primary)** | **+25.2** | **[20.5, 28.9]** | 10/10 | 261 / 9 |
| COSMOS − B+ | +25.1 | [20.4, 28.8] | 10/10 | 260 / 9 |
| COSMOS − SHAM | +25.4 | [21.7, 28.3] | 10/10 | 261 / 7 |
| COSMOS − HAND | +11.3 | [8.9, 13.6] | 10/10 | 138 / 25 |
| COSMOS − HAND-G | −4.2 | [−6.0, −2.7] | 0/10 | 1 / 43 |
| B+ − B | +0.1 | [0.0, 0.3] | 1/10 | 1 / 0 |
| SHAM − B | −0.2 | [−1.3, 0.8] | 3/10 | 8 / 10 |

**Verdict: CONFIRMED** by the preregistered rule: the CI lower bounds of COSMOS − B, − B+ and − SHAM are all above 0.
- **Effect size:** valid solves rise from 359 to 611 (+70 %).
- **Controls:** the amortized acquisition compute and sham witnesses change nothing.

**Secondary results:**
- **Acquired witnesses fall short of hand-written ones on the same engine:** −4.2 per family, CI excluding 0; 611 is
  94 % of 653. The likely cause is the missing `concat` and `d_mul` witnesses (as in development). No equivalence is
  claimed.
- **Overfit stays low:** 412 of 422 backward solutions are valid; visible-only fits are 29 vs 24 for B.
- **Effective reach:** 409 of 412 valid backward programs have more than 3 operators. Development found that forward
  search completes level 3 at 10 s.
- **Amortization:** 246.2 discovery CPU s is 0.31 s per task, or 0.98 CPU s per extra valid solve over B.
- **CPU and memory:** total job CPU was COSMOS 2,619 s vs B 4,959 s (solved tasks stop early). Peak working set was
  124 MB per worker for every arm.
- **Time to valid solution** (post-hoc deviation, see below):
  - censored mean B 6.73 s, COSMOS 3.80 s, HAND-G 3.38 s
  - on the 350 tasks both solve: B 2.61 s, COSMOS 1.36 s

**Deviation.** The runner's accounting wrapper overwrote each job's time to solution with a timestamp, so the pinned
analysis prints meaningless values for that one secondary endpoint. Time to valid solution was therefore recomputed
post hoc from each job's recorded wall time, which also includes the hidden-case check (`time_posthoc.json`). The
primary endpoint and the verdict do not depend on it.

**Reading.**
1. **On fresh concept families,** witness functions that Cosmos acquired autonomously make Genesis solve 70 % more
   tasks at fixed time. The gain comes from what the witnesses compute: matched compute and sham witnesses give
   nothing. This is the first confirmed improvement in EX NIHILO that comes from knowledge acquired by Cosmos rather
   than from machinery we wrote.
2. **What this does not establish:**
   - **Independent tasks:** generalization to independently authored task families. The families are new seeds of the
     development generator. An external test is required next, as Astra specified. Under the registry's rules, this
     preregistered generator-seed confirmation is recorded with `confirmatory: none`, as were PULSAR-FT and OB2-F.
   - **Correctness:** the witnesses are certified only on a bounded domain; soundness at use time comes from per-use
     rebuild checks and execution.
   - **Novelty:** none. The forms are ours, witness functions are reproduced machinery (FlashMeta/PROSE), and the
     autonomous acquisition and integration are ours.
3. **Next** (Astra's roadmap):
   - persistent integration of the acquired witnesses as EX-0 capabilities
   - PROP-1B (acquiring witness-construction procedures) in parallel
   - then OUROBOROS v0
   - an independently authored external-generalization test

Registry: PROP-1A.

### PROP-1A — Cosmos acquires witness functions; Genesis deploys them (VOID/OUROBOROS; 2026-12-02; dev)
**Files:**
- `examples/prop1_witness.py`: discovery and the end-to-end runs.
- `examples/prop1_parity.py`: parity diagnostic.
- `tests/test_prop1_parity.py`.

**Outputs** (`results/`):
- `prop1-v1-2026-12-02/` and `prop1-v2-2026-12-02/`: negative runs, kept.
- `prop1-parity-2026-12-02{-run1,-run2,}/`.
- `prop1-v3-2026-12-02/` and `prop1-v3rep-2026-12-02/`.

Development families CA2 seeds 1–3 (240 tasks). Families 34–53 stay spent. Accelerated profile.

**What is human-specified and what is discovered** (Astra's distinction):
- **We specified** the witness *forms*: inverse `x = W(y)`; decompose `arg_j = W_j(y)`; one-sided `arg_j = W([y,
  other])`. We also specified the certification domain: exhaustive, ints −4..6 and lists of length ≤ 3 over −1..2.
- **Cosmos found** the *mechanisms*: for each operator slot, Genesis's own enumerator synthesizes W from sampled
  input/output pairs, with no hand-written witness visible.
- **Examples of what it found:**
  - `reverse` is its own inverse.
  - `d_cons` → (`d_head`, `d_tail`); `d_snoc` → (`d_init`, `d_last`); `pair` → (`d_head`, `d_last`);
    `d_single` → `d_head`.
  - `add`: the missing argument is `d_head(delta(reverse([y, b])))`, which is y − b.
  - `subtract`: the missing argument is `sum([y, b])` (a = y + b), and the other argument is
    `d_head(delta([y, a]))`. Cosmos expressed subtraction's inverse through consecutive differences.
- **Not found:** no witness for 34 (operator, form) slots, including `concat`, `d_mul`, `sort`, `unique`, `zip`,
  `d_take` and `d_drop`. These are kept as failed discoveries.
- **v1:** 14 certified witnesses in 64 slots, 102 CPU s.
- **v2:** 18 certified in 72 slots, 246 CPU s, after adding `*`-typed operators such as `pair` to the catalog.
- **Certified means** the reconstruction property holds on every point of that bounded domain. It does **not** mean
  correct in general.

**1. The negative runs (v1 and v2; kept).** The generic backward engine (`GenericBackward`) used the acquired
witnesses in PROP-0's W20R strategy at 10 s. Valid of 240:

| run | B | B+ | HAND | COSMOS | COSMOS-C | SHAM |
|---|---|---|---|---|---|---|
| v1 | 140 | 139 | 170 | 131 | 129 | 133 |
| v2 | 143 | 144 | 174 | 140 | 138 | 140 |

COSMOS reached a valid backward solution on 7 tasks in v1 and 1 in v2. The engine expanded 2.4 goals per task,
against 9.7 for HAND.

**2. Parity diagnostic** (Astra's design; `prop1_parity.py`). It separates deployment quality from witness quality.
- **Setup:** one forward run per task with a fixed **candidate** budget (40,000) and one behaviour table. Every arm
  searches backward on that same table with the same **operation** budget (400,000; no arm exhausted it).
  147 tasks needed backward search.
- **Arms:** HAND (a counted copy of PROP-0's engine that agrees with the original on 147/147), GEN0 (the v1/v2 engine)
  and GEN1 (the corrected engine). Witness sets: Wh = PROP-0's hand-written witnesses in the generic format; Wcc =
  acquired witnesses on the slots the hand set covers; Wcf = all acquired witnesses.

| arm (147 tasks) | valid | returned but wrong | mean goals | mean ops |
|---|---|---|---|---|
| HAND (PROP-0 engine) | 75 | 51 | 9.8 | 6,183 |
| GEN0 + Wh | 73 | 72 | 5.7 | 657 |
| GEN0 + Wcc | 73 | 57 | 12.0 | 3,097 |
| GEN0 + Wcf (v1/v2 deployment) | **1** | **146** | 2.4 | 879 |
| GEN1 + Wh | 110 | 0 | 6.7 | 11,182 |
| GEN1 + Wcc | **106** | 0 | 7.0 | 130 |
| GEN1 + Wcf | **107** | 0 | 7.0 | 33,044 |

**What the diagnostic found** (checking Astra's static review against the code and the traces):
- **The main cause.** GEN0 returned a reconstruction as soon as a table lookup hit, without checking that the operator
  rebuilds the goal. Acquired one-sided list witnesses, for example `d_cons` arg 0 = `d_head(flatten([y, t]))`, pair
  the goal's head with *any* pool entry. That ends the search with an invalid program in 146 of 147 tasks (Astra's
  finding 2). This explains the 2.4 goals per task.
- **The fix is generic.** No per-witness guard is hand-coded. A proposal is accepted only if two checks pass:
  - **Rebuild:** the operator, applied to the proposed sub-goal values, rebuilds the goal on every example.
  - **Kind:** the values have the **kernel's** declared argument kinds.

  Otherwise it is rejected and the search **continues**. Witnesses are indexed by output kind, and one-sided scans of
  the same pool are fused (Astra's findings 1–3).
- **Two fixes came from the diagnostic itself** (intermediate runs kept as `-run1` and `-run2`):
  - **run 1:** without the kind check on one-sided proposals, 13 programs rebuilt the raw values but failed the
    executor's type check.
  - **run 2:** checking the kinds the witness was *discovered on* instead of the kernel's kinds blocked the (number,
    number) `pair` witness from rebuilding pairs of lists (Wcf 76).
- **Name keying** (Astra's finding 4) is real in the code but did not affect v2, because only one `pair` signature
  was discovered. Discovery `--v3` now instantiates every kind combination for `*` arguments and keys decompositions by
  full typed signature. It has not been run yet.
- **PROP-0's own engine has the same defect class.** HAND never checks that a `d_cons` head is a number, so 51 of its
  147 returns are type-invalid. PROP-0's numbers are therefore a **lower bound** for hand-written witnesses.
- **Coverage.** On the corrected engine, acquired witnesses reach 106–107 against 110 for the hand-written ones. The
  residual gap is `concat` and `d_mul`, which have no expressible witness. The extra acquired one-sided list witnesses
  cost about 250× more operations for +1 task: acquired utility is not uniform.

**3. End-to-end follow-up (v3; labelled; the engine was changed after seeing v1, v2 and the parity diagnostic on these
same families).**
- **Setup:** the v2 witness archive unchanged, the corrected engine (`--v3`), and W20R at 10 s.
- **Arms:**
  - B: forward only
  - B+: B plus 1.03 s, the amortized discovery CPU
  - HAND: PROP-0's original engine
  - HAND-G: hand-written witnesses on the corrected engine
  - COSMOS: acquired certified witnesses
  - SHAM: random well-typed programs of matched size in the same slots

Two runs:

| arm | run 1 (18 workers, contended) | replicate (12 workers) | replicate vs B (gained / lost) |
|---|---|---|---|
| B | 98 | 144 | — |
| B+ | 105 | 145 | 1 / 0 |
| SHAM | 109 | 147 | 5 / 2 |
| HAND | 155 | 176 | 33 / 1 |
| **COSMOS** | **200** | **206** | **64 / 2** |
| HAND-G | 198 | 210 | 68 / 2 |

- **Replicate per family:** COSMOS − B = +28, +9, +25. COSMOS vs HAND: 33 gained, 3 lost. 107 of 108 backward
  solutions are valid on hidden cases.
- **Run 1 was contended.** B fell to 98, against 143–144 in every other run on these families, while single-process
  throughput afterwards was unchanged (about 57k candidates in 2 s). Contention hurts forward-only arms more than
  backward arms and inflated run 1's gains over B. Both runs are recorded; read the replicate.

**Reading (development).**
1. **The v1/v2 negatives were a deployment defect, not an acquisition failure.** Correctly deployed, the same 18
   acquired witnesses raise valid solves from 144 to 206 (+43 %) at 10 s, about as much as the hand-written witnesses
   on the same engine (210). They also beat PROP-0's hand engine (176).
2. **The control holds.** SHAM, with the same slots, the same engine and the same checks, gives +3, and the amortized
   discovery compute (B+) +1. The gain comes from what the witnesses compute.
3. **Not established:**
   - The engine correction was developed on these families, so a confirmation on fresh families under a frozen
     protocol is required before any claim.
   - Certification is on a small bounded domain; soundness at use time comes from per-use rebuild checks and final
     execution, not from the certificate.
   - The forms and the certification domain are ours. Witness functions and bidirectional search are reproduced
     machinery (FlashMeta/PROSE); the integration with autonomous acquisition is ours, with no novelty claim.
4. **Next steps.** PROP-1B stays on hold, as Astra asked, until this is confirmed. Then:
   - freeze a protocol on fresh families
   - run discovery `--v3` (mixed-kind `pair`)
   - route acquired witnesses through EX-0

Registry: PROP-1A-V12, PROP-1A-PAR, PROP-1A.

### PROP-0 — Deductive (backward) search changes what Genesis reaches (VOID/OUROBOROS; 2026-12-02; dev)
**Files:** `examples/prop0_bidir.py`, output `results/prop0-2026-12-02/` (run 1) and
`results/prop0-followup-2026-12-02/` (run 2). Development families CA2 seeds 1–3 (240 tasks); families 34–53 stay
spent. Fixed 10 s per task; accelerated profile; every assembled program is executed on the visible cases and
checked on hidden cases.

**Method.** Astra's PROP-0: before any witness mining, test whether *correct* hand-written witness functions, in a
different search architecture, change what is reachable.
- **Bidirectional search (FlashMeta-style, meet in the middle).** PULSAR forward enumeration builds a table of
  behaviour → program, taken from its cache at no extra cost. Backward search starts from the target outputs.
- **Witnesses:**
  - exact decompositions, applied recursively up to depth 3: `reverse`, `d_cons` (head/tail), `d_snoc`, `pair`
  - one-sided witnesses with a table scan: `add` (B = Y − A), `subtract`, `d_mul` (exact division), `concat`
    (A a prefix of Y)

| arm | valid (of 240) | visible-only | solved backward (valid) | gained / lost vs B | mean time to solution |
|---|---|---|---|---|---|
| B: accelerated forward | 143 (run 2: 144) | 3 | — | — | 2.8 s |
| D: B + OB2 laws | 143 | 3 | — | 0 / 0 | 2.7 s |
| W50: forward 50 %, then backward | 166 | 4 | 77 (75) | 33 / 10 | 2.7 s |
| W20: forward 20 %, then backward | 166 | 4 | 80 (78) | 33 / 10 | 1.3 s |
| **W20R:** forward 20 %, backward, forward resumes (run 2, labelled follow-up) | **173** | 4 | 80 (78) | **33 / 4** | 1.6 s |

**What happened.**
- **Every backward solution is beyond forward reach.** All are larger than the forward depth completed. The gains
  are programs of size 10–11, while forward search completes level 3 at 10 s. Example: `d_cons(subtract(head(x),
  4), delta(x))`, which backward search assembles from table entries.
- **Run 1's 10 losses** are tasks forward search alone solves only after 5–10 s, which the W arms had stopped
  forward search before. Resuming forward search in run 2 recovers 6 of them.
- **Run 2 is a follow-up arm added after seeing run 1.** It is labelled as such and used no new families.
- **Overfit stays low:** 2 of 80 backward solutions fit the visible cases only.
- **Cosmetic redundancy:** the backward programs carry `reverse(reverse(…))` wrappers because the decomposition
  order tries `reverse` first. OB2's mined law `reverse(reverse(X)) = X` removes them, a natural use for the laws.

**Reading (development).**
1. **This is the first architectural change that reaches computations outside the accelerated enumerator's
   practical reach,** at the same fixed time: +29 valid (+20 %) over PULSAR alone, with faster solutions.
2. **The deductive knowledge here was written by us** (8 witnesses). PROP-0 establishes the headroom Astra asked
   for, not autonomous acquisition.
3. **This is reproduced machinery** (FlashMeta/PROSE witness functions, meet-in-the-middle synthesis). The
   integration is ours; there is no novelty claim.
4. **Next is PROP-1:** can Cosmos discover such witnesses itself (exact and partial inverses, necessary conditions,
   ranges, relational and compositional constraints)? Only certified witnesses may prune. Every assembled program is
   verified by execution anyway, so an unsound witness costs time, not validity.

**Prior work checked against arXiv:**
- Yoon, Lee & Yi 2023, *Inductive Program Synthesis via Iterative Forward-Backward Abstract Interpretation*
  (preprint).
- Johnson, Krishnan, Reps & D'Antoni 2024, *Automating Pruning in Top-Down Enumeration for Program Synthesis
  Problems with Monotonic Semantics* (Moito; preprint). This is the closest prior work to PROP-1, because it
  automates abstraction-based pruning for monotonic semantics.

*Inductive Program Synthesis by Meta-Analysis-Guided Hole Filling* (doi 10.1145/3776694) could not be retrieved
(HTTP 403) and is unverified.

**Note (PROP-1A parity diagnostic, 2026-12-02):** the PROP-0 hand engine has no kernel type check (a `d_cons` head may be a list), so 51 of 147 backward returns are type-invalid. With the corrected engine, the same hand-written witnesses reach 110 instead of 75 in the parity diagnostic, and 210 instead of 176 end to end. PROP-0's gains are a lower bound.

Registry: PROP-0.

### OB2 × PULSAR factorial (2026-12-02; dev; protocol frozen before the run: docs/OB2_FACTORIAL_PROTOCOL.md)
**Files:** `examples/ob2_factorial.py`, output `results/ob2-factorial-2026-12-02/` (`rows.jsonl`, `summary.json`,
`laws.json`).

**Setup.**
- 10 never-used families (seeds 44–53) × 24 tasks, 10 s each, all on the count-built pool.
- 5,231 certified laws (136 CPU s to mine) applied as a hard skip before execution.

| arm | profile | laws | valid (of 240) | visible-only fits | executed | skipped by laws | law matching |
|---|---|---|---|---|---|---|---|
| A / A2 | reference | – | 63 / 63 | 5 / 5 | 2.94 M | 0 | – |
| B | accelerated | – | **107** | 7 | 13.65 M | 0 | – |
| C | reference | yes | 63 | 5 | 2.86 M | 242 k | 8 s |
| D | accelerated | yes | **108** | 7 | 12.26 M | 1.59 M | 34 s |

The mean completed level of unsolved tasks is 3.0 in every arm.

**Paired per family** (10 families, bootstrap 95 %):

| comparison | mean per family | 95 % CI | families |
|---|---|---|---|
| A2 − A (noise) | 0.0 | — | — |
| **B − A (PULSAR)** | **+4.4** | [3.1, 5.8] | 10/10 better |
| C − A (laws) | 0.0 | [0.0, 0.0] | — |
| D − B (laws given PULSAR) | +0.1 | [0.0, 0.3] | — |
| interaction (D − B) − (C − A) | +0.1 | [0.0, 0.3] | **not supported** (CI includes 0) |

**Reading (development).**
1. **PULSAR's fixed-time gain replicates on a second set of fresh families,** 63 → 107 (+4.4 per family). The
   first set gave +4.2. No task completes an extra level; the gain is coverage of the unfinished level.
2. **Cosmos's unary-chain laws do not help, even with fast execution.** In D they skip 11.5 % of candidates before
   execution, but the freed time is spent on the next candidates at the same level. That never changes which
   solutions are reached in 10 s.
3. **The interaction Astra asked about is absent.** Laws do not become valuable when execution is cheap, and
   PULSAR does not make them harmful.
4. **Consequence for OB2.** Skipping duplicates one by one is a constant factor. To matter, a law must remove whole
   families *together with their descendants* (VOID, witness functions; CONSTELLATION PROP-0), or it must change
   which programs are generated. Wider laws (binary, conditional) are worth mining only if they act at that level.
5. **The overfit counts are kept:** 5 visible-only fits for the reference arms and 7 for the accelerated arms.

Registry: OB2-F.

### PULSAR — behaviour-preserving execution acceleration (2026-12-02; merged into main)
Full report: `docs/PULSAR.md` (profile, mechanisms, equivalence evidence, quiet-machine timing); protocol for the
fixed-time test: `docs/PULSAR_FIXED_TIME_PROTOCOL.md`, committed before the run.

**Execution profiles** (`exnihilo.pulsar.profile`, env `GRAVITAL_PROFILE`):

| profile | pool | fast paths | use |
|---|---|---|---|
| `legacy` | historical, time-budgeted | none | library default; frozen runners are forced to it |
| `reference` | count-built (deterministic) | none | trusted evaluator |
| `accelerated` | count-built (deterministic) | M1 compositional evaluation from children's cached outputs, M3/M3b serialization and bounds, M5 incremental sleep corpus | default for new development |

`pulsar.stamp()` records commit, profile, mechanism versions, pool fingerprint, seed and budget.

**Quiet-machine, paired, identical fingerprints:**
- enumeration ×4.62 (3,815 → 17,647 candidates/s)
- Genesis wake ×5.40
- Cosmos sleep ×1.15 at 1,500 trials and ×1.48 at 10,000

**Fixed 10 s on fresh families 34–43** (240 tasks):

| profile | valid hidden-case solves | mean completed level |
|---|---|---|
| reference | 61 | 3.0 |
| accelerated | **103** | 3.0 |

Per family +4.2 (CI 2.8–5.6), 9/10 families better, **0 tasks lost**.

**Reading (development, one run).**
1. **Equivalent execution acceleration converts into coverage, not depth.** Neither profile completes level 4. The
   gain comes from covering about 4.8× more of the unfinished level, in the same generation order. That is why
   OB2-0's ~11 % skip changed nothing, while a ×4.8 change does.
2. **Overfit rises with coverage.** 5 accelerated solutions fit the visible cases but not the hidden ones. They are
   kept as evidence. Hypothesis discrimination and acquired constraints are the planned remedy.
3. **This is fixed wall time, not equal total compute.** It is an engineering result (registry PULSAR-FT,
   contribution: integration), not cognitive development.
4. **Scaling.** Changing the scaling of search (VOID, CONSTELLATION, EVENT HORIZON) remains necessary: each level
   is much more than 5× the previous one.

### OB2-0 — Cosmos-mined computational laws applied before execution (OUROBOROS route 2; 2026-12-02; dev)
**Files:** `examples/ob2_laws.py`, result `results/ob2-0-2026-12-02.json`.

**Mining.** Cosmos reproduces Ruler-style rewrite inference:
- It enumerates 7,410 unary chains (up to 3 operators) over X, fingerprints them on flat, pair and nested probe
  lists, and finds 872 behaviour classes.
- That gives 5,928 candidate laws of the form LHS → strictly smaller RHS.
- 5,257 hold on 400 random lists of every shape. 5,231 also hold exhaustively on the bounded certificate domain (all
  small flat, pair and ragged lists). That domain is a bounded certificate, **not a universal proof**.
- Mining cost: 147 CPU s.

During development, validating on task-like inputs only let `flatten(flatten(X)) = X` through. It is false when X is a
list of lists, so every list shape the enumerator produces is now validated.

**Headroom.** Plain search, 48 development tasks, 10 s: **65 % of executed candidates are observational-equivalence
duplicates**, executed and then discarded.

**Coverage (offline).**
- Certified laws match 36,519 candidates; human-written laws match 2,117.
- My offline count also included candidates the engine's redundancy rule (`render` under another operator) rejects
  *before* execution. That produced 60 apparent "false skips" from two true laws: `length(render(reverse X)) =
  length(render X)`, and the same with `sort`. Their right-hand sides are themselves rejected by the redundancy rule.
- In live search these candidates never reach the law check, so **no law caused a lost behaviour in deployment**.
- The offline coverage figures are upper bounds.

**Live, 10 never-used families (seeds 24–33) × 24 tasks, 10 s** (valid hidden-case solves):

| arm | valid | executed | skipped before execution | law matching |
|---|---|---|---|---|
| plain ×2 | 47 / 47 | 1.68 M / 1.66 M | 0 | — |
| human laws (13) | 47 | 1.68 M | 13,600 | 7.9 s |
| Cosmos certified laws | 46 | 1.61 M | **199,607 (≈ 11 % of executions)** | 12.5 s |
| Cosmos empirical laws | 49 | 1.62 M | 201,150 | 12.2 s |
| random skip at the certified laws' rate | **44** | 1.61 M | 122,216 | 3.4 s |

Per family:
- certified − plain −0.1 [−0.3, 0.0]
- empirical − plain +0.2 [0.0, 0.6]
- random − plain −0.3 [−0.8, 0.1]
- certified − random +0.2 [−0.2, 0.7]

**Reading (development).**
1. **Cosmos can discover sound computational laws about Genesis's substrate.** They are about 15× more productive
   than a hand-written law list (≈ 200 k vs 14 k skips) and lose nothing. Random skipping at a similar rate loses
   tasks.
2. **Avoiding ~11 % of executions does not change what is solved in 10 s.** Valid solves at a fixed time depend on
   completing the next level. Each level is many times larger than the last (mean completed level 2.1 in every
   arm), so a constant-factor saving far below the level growth factor buys nothing visible.
   The same caution applies to PULSAR's ~5.7×: it must be tested at fixed time on the outcome (solves, depth
   reached), not only throughput.
3. **Where the headroom is.** The remaining duplicate headroom (65 % of executions) needs laws beyond unary chains:
   binary operators, conditional laws, laws over the higher-order operators. And savings matter most where they
   compound across levels: skipping a candidate also removes everything that would be built from it.
4. **Status:** OB2-0 has no solve gain. The laws are a sound, reusable mechanism, registered as
   `laws.ob2-certified-equivalences` (validated, no measured solve benefit yet).
5. **Next for OB2:**
   - binary and conditional law mining
   - combining with PULSAR (cheaper execution plus fewer executions)
   - measuring the depth reached at a fixed time

   The bidirectional step (does a faster Genesis help Cosmos mine better laws?) comes after a gain exists in one
   direction.

Registry: OB2-0.

### OB1 (corrected) — learned search guidance from Genesis's own traces (2026-12-02; dev): **no benefit**
**Run.** `results/ob1-dev2-2026-12-02.json`, with every defect from the Codex review fixed. The setup:
- **Engine:** `examples/ob1_engine.py`. Mid-level release, cheapest-representative relocation, no re-execution on
  release and budget-charged catch-up. 6 regression tests.
- **S (logistic control):** sees the same features as E, including the operator. Its threshold is rate-matched on
  training data: 89.9 % deferral, against E's 89.9 %.
- **B2:** only prunes inside its certified ≤ 4-level space.
- **Tasks:** 10 never-used concept families (seeds 14–23) × 24 tasks.
- **Acquisition:** 7,588 CPU s of Genesis traces (93 solved), 2,504 CPU s of Cosmos exploration (82 solved), 245 CPU s
  of mining.

Valid hidden-case solves (of 240):

| budget | plain ×3 | D | D+ | E | S | B2 | E hard |
|---|---|---|---|---|---|---|---|
| 10 s wall | 52 / 51 / 49 | **45** | 52 | 51 | 51 | 51 | 53 |
| 9,000 executed candidates | 55 / 55 / 55 | 54 | 56 | 56 | 55 | 55 | 53 |

**Paired results** (per family, 10 families, bootstrap 95 %):
- **Repeat noise:** at 10 s the three plain repeats differ by up to 3 tasks in total (plain3 − plain1 −0.3 [−0.9, 0.4]).
- **Wall budget:**
  - D − plain −0.7 [−1.2, −0.1]: frequency mining **hurts**.
  - D+, E, S, B2 and E hard are all within ±0.1 of plain, with CIs containing 0.
  - E − D+ −0.1 [−0.7, 0.4]: **Cosmos's exploration traces add nothing over Genesis's own.**
- **Candidate budget:** every arm is within ±0.2 per family of plain.

**Saved computation vs evaluation cost** (Astra's question; candidate budget; 1.37 ms per executed candidate):

| arm | executions avoided | seconds saved | seconds spent evaluating rules | saved / cost |
|---|---|---|---|---|
| D | 58,727 | 80 | 193 | 0.42 |
| D+ | 84,425 | 116 | 204 | 0.57 |
| E | 82,608 | 113 | 209 | 0.54 |
| S | 123,522 | 169 | 253 | 0.67 |
| B2 | 1,610 | 2 | 354 | 0.01 |
| E hard | 83,677 | 115 | 452 | 0.25 |

Every mechanism costs about twice what it saves. Avoided executions also include tasks that stopped earlier, so
these ratios are upper bounds.

**Why the design limits it.**
- A rule that needs output features can only defer a candidate *after* executing it. It saves only the
  combinations built from that candidate until release.
- Release at 50 % of the budget then restores everything, so guidance shapes only the first half of each search.
- Structural rules that are checked *before* execution do avoid executions (E: 87,755 pre-deferrals), but too few to
  matter.

**Reading (development).**
1. With a sound fallback and fair costs, guidance learned from Genesis's own search traces gives **no measurable
   benefit** on fresh concept families. That holds for frequency cells, executable predicates (with or without
   Cosmos's traces), a matched logistic classifier, and certified type pruning.
2. **Level 1 of OUROBOROS is not shown.** The registry entry OB1 is now *not supported*.
3. **What would have to change:**
   - mechanisms that act *before* execution or across whole candidate families (VOID, EVENT HORIZON)
   - much cheaper rule evaluation (PULSAR: compiled, or computed from children's cached features)
   - guidance that changes *what is generated*, not only what is admitted

   OB1 does not test any of these.
4. **What carries forward:** the deferred-frontier engine with exact catch-up is a tested, reusable component.

### OB1 first run (superseded; kept for the record)
**no mechanism beats plain search** (first run)
**Codex review (2026-12-02, research/codex_outbox.md): this first OB1 run is NOT interpretable.** Verified defects:
- **S never deferred anything.** Its threshold equalled the clipped minimum score, so its rule removed nothing.
- **The AUCs were wrong.** The AUC function credited every tie to the positives. Correct values are E ≈ 0.90,
  D ≈ 0.67 and T ≈ 0.50, not 0.998 and 1.0.
- **Release rarely fired.** It happened only at level boundaries, and 129 of the 187 unsolved E runs never released,
  so in practice they were hard pruning.
- **Release was incomplete.**
  - It dropped a cheaper deferred representative once a costlier equivalent had been admitted. A new regression
    test reproduces this.
  - It re-executed post-deferred candidates without counting them.
  - The catch-up flag could stay set after a budget exception.
- **3 of the 10 "fresh" families (seeds 4–6) had already been used** for OB1-0's live evidence.
- **B2 pruned outside its certified ≤ 4-level space.**

All of these are fixed: `examples/ob1_engine.py`, `examples/ob1_run.py`, and `tests/test_ob1_engine.py`, which now has
6 tests covering mid-level release, interrupted release, cheapest-representative relocation and higher-order
operators. The corrected run uses unused families, seeds 14–23 (`results/ob1-dev2-2026-12-02.json`). The numbers
below are kept for the record only.

**Files:** `examples/ob1_run.py`, `examples/ob1_engine.py` (tests: `tests/test_ob1_engine.py`), and the result
`results/ob1-dev-2026-12-02.json`.

**Engine.** A single execution per candidate. Guidance uses a persistent deferred frontier with exact catch-up. Tests
show that release reaches the same behaviours as plain enumeration, after level 1 and after level 2. Structural rules
are checked before execution, and catch-up and release are charged to the budget.

**Acquisition.**
- Genesis traces: CA2 seeds 1–3, 91 solved tasks, 4,446 CPU s.
- Cosmos exploration: 120 self-generated synthetic tasks, 82 solved, 1,397 CPU s.
- Mining: 286 CPU s.

**Arms.**
- **D:** frequency cells.
- **D+:** predicate synthesis on Genesis traces.
- **E:** the same synthesis on Genesis + Cosmos traces.
- **S:** logistic, with its threshold rate-matched on training data to E's deferral rate (89.6 %).
- **B2:** the certified type rule (≤ 4 levels).
- **E hard:** diagnostic only.
- Learned arms run as guidance with fallback (release at 50 % of the budget or when the frontier stalls).

**Evaluation.** 10 fresh concept families (seeds 4–13) × 24 tasks. Plain is run 3 times.

Valid hidden-case solves (of 240):
| budget | plain ×3 | D | D+ | E | S | B2 | E hard |
|---|---|---|---|---|---|---|---|
| 10 s wall | 57 / 56 / 56 | 56 | 50 | 51 | 52 | 53 | 51 |
| 9,000 executed candidates | 54 / 54 / 54 | 54 | 54 | 54 | 54 | 54 | 50 |

**Results.**
- **Noise:** the three identical plain runs differ by at most 1 task.
- **Wall budget:** every learned guidance arm is at or below plain (−1 to −7). Rule evaluation costs 12–15 % of the
  time and saves about 15 % of executions.
- **Candidate budget:** every guided arm ties plain exactly (54). Hard pruning loses 4 tasks and gains none.
- **E vs D+:** E and D+ learn nearly identical rule sets from different data. Cosmos's exploration traces change
  almost nothing.

**Correction to OB1-0 (retracted).** OB1-0's diagnostic harness (`examples/ob1_diag.py`, `Pruned._try`) executed
every non-pruned candidate twice: once in its own check and again inside the core `_try`. Plain search therefore paid
about double per candidate, while candidates removed by a rule paid once. That bias explains most of the reported
33 → 49. The fair engine runs plain at 56–57 on comparable tasks. The OB1-0 offline statistics (81 % of useless
candidates removed, 1.2 % of needed ones lost) are unaffected. The live claim is withdrawn.

AB1-0's `Collect` has the same double execution, in both arms. Its candidate ratios (the primary AB1 metric) are
unaffected; its seconds ratios are overstated by up to 2×.

**Reading (development).**
1. Mined rules that look good offline (81 % of useless candidates removed; AUC ≈ 0.90 after the tie correction) do not shorten the search.
   Removing most useless candidates per level does not bring the first solution earlier at equal executions.
2. The AB1 oracle's ~60× came from keeping *only* the handful of solution behaviours. A rule that keeps ~19 % of
   useless candidates plus nearly all useful ones is far from that.
3. The 1.2 % of needed behaviours it loses are concentrated exactly in the deeper solutions it would otherwise
   accelerate.

So **Level 1 (acquired search guidance) is not shown.** The OB1-0 result that suggested it came from a measurement
artifact, caught by the repaired controls. The reserved Codex review checks this engine before any further
interpretation.

Registry: OB1 (OB1-0 corrected).

### OB1-0 — Mechanisms mined from Genesis's own search traces (OUROBOROS diagnostic; 2026-12-01; dev, CA2 families)
**RETRACTED (live result): see OB1 above. The harness double-executed non-pruned candidates.**
`examples/ob1_diag.py`, `results/ob1-0-2026-12-01.json`.

**Setup.**
- **Traces:** the AB1-style traces of the 93 tasks solved within 60 s (generator seeds 1–3). Every candidate below
  the solution level carries cheap observable features (root operator, output kind, level, constancy, identity,
  length ratio and element overlap with the *visible* targets). Its label is whether its behaviour lies on a solution.
- **Split:** train on seeds 1–2 (64 tasks), test on seed 3 (29 tasks, unseen concept families).
- **Mechanisms:**
  - D: frequency self-mining over (operator, kind) cells
  - E: executable predicate synthesis. Conjunctions of up to 2 tests that cover no training positive, greedy, 8 rules,
    for example "level ≥ 3 and length ratio ≤ 1", "zip", "level ≥ 2 and adjacent". In OB1-0 this one algorithm stands
    in for both D+ and E.
  - S: logistic classifier
  - T: a type rule certified for the declared space "programs of at most 4 levels, base + A3 + higher-order
    substrate"
- **Live test:** all 240 tasks of fresh seeds 4–6, 10 s each, jobs shuffled in one pool. Hard pruning versus guidance
  with fallback (pruned search for half the budget, then plain search).

**Offline, on the unseen-family test tasks:**
| mechanism | negatives removed | positives lost | tasks losing a needed behaviour | µs per candidate |
|---|---|---|---|---|
| D frequency | 34 % | 0 | 0/29 | 2.2 |
| **E predicates** | **81 %** | 1.2 % | 2/29 | 2.6 |
| S logistic | 0 % (threshold degenerate: calibration failure, see below) | 0 | 0 | 4.9 |
| T certified types | 0.3 % | 0 | 0 | 0.4 |

**Live, 240 fresh tasks, valid hidden-case solves (plain 33):**
| arm | valid | gained / lost vs plain | prediction time (share of total) |
|---|---|---|---|
| **E hard** | **49** | **19 / 3** | 591 s (28 %) |
| D hard | 38 | 11 / 6 | 435 s |
| S hard | 33 | 11 / 11 | 411 s |
| T hard | 29 | 8 / 12 | 402 s |
| guidance with fallback (D/E/S/T) | 28 / 27 / 17 / 16 | — | — |

**Reading (development, one run).**
1. **Executable predicates mined from traces generalize to unseen concept families.** Offline they remove 81 % of
   useless candidates while losing 1.2 % of needed ones (AUC 0.998). Live they raise valid solves from 33 to 49
   (+48 %; 19 gained vs 3 lost, two-sided sign test p ≈ 0.0009).
2. **Noise floor.** S and T prune almost nothing, yet they gain and lose 8–12 tasks against plain. That swing is the
   run-to-run timing noise at a 10 s budget. E's 19/3 is well outside it; D's 11/6 is not.
3. **Overhead.** Evaluating the predicates takes 28 % of E's search time, because features are recomputed from
   outputs in Python. They currently cost about as much as a quarter of the search they shape.
4. **Not certified.** E's rules are empirical heuristics; 2 of 29 test tasks lose a needed behaviour. The certified
   type rule (T) is sound for its declared bounds but removes 0.3 %: in this DSL almost every kind reaches every
   other in one operation. Certified pruning will need richer abstract domains (length, value ranges), not types.
5. **Guidance with fallback, as implemented (restart plain search after half the budget), is worse than plain for
   every mechanism.** The restart wastes the first half. The full OB1 needs a fallback that keeps the deferred
   candidates instead of restarting.
6. **S failed on calibration, not on the data.** The class-weighted logistic pushed positive scores toward 0, so the
   threshold "keep 99 % of training positives" kept everything. It must be re-run with a rate-matched threshold
   before S can stand in as the classifier control.

**Against Astra's levels.** This is Level 1 evidence (acquired search guidance, applied as hard pruning), on
development data, in one run. Mined predicates capture a real but partial share of the AB1 ceiling: 81 % negatives
removed per level, against the oracle's ~98 %. Level 2 (certified deduction) is not shown.

**Next (full OB1):**
- fix S's threshold
- a deferred-queue fallback
- cheaper incremental features
- the D vs D+ vs E attribution arms with real Cosmos exploratory construction
- abstract-interpretation pruning (B2)
- fresh and sealed task families
- the reserved Codex review before interpretation

Registry: OB1-0.

### EH1-0 — Representational headroom, oracle diagnostic (EVENT HORIZON; 2026-12-01; dev, CA2 families)
`examples/eh1_headroom.py`, `results/eh1-headroom-2026-12-01.json`.

- **Tasks:** CA2 seeds 1–3, 120 related and 120 unrelated tasks.
- **Budget:** 10 s per arm; the endpoint is hidden-case validity.
- **Representation:** an input encoding E (decoder = identity). Genesis searches g on E(x), and E is applied once, at
  the leaves.
- **Oracle E of a task:** the largest proper subtree of the generator's reference program such that every input lies
  inside a copy of it.
- **Matched macro arm:** the identical E, but usable anywhere in the tree. Within one DSL, this positional restriction
  is the only difference between a coordinate system and a building block.

**Valid held-out solves:**
| family | plain 10 s | plain 30 s | macro (task's E) | **representation (task's E)** | macros (8 family concepts) | representation (each concept tried, 10/8 s each) |
|---|---|---|---|---|---|---|
| related (of 120) | 26 | 31 | 80 | **114** | 110 | 45 |
| unrelated (of 120; 31 have an encoding) | 53 | 60 | 70 | 71 | 36 | 26 |
Of the 161 tasks plain enumeration fails, the following rescue: plain 30 s 12, task macro 71, **task representation
109**, family macros 97, family representations tried in turn 40.

**Reading (development, oracle).**
1. **There is large representational headroom, and it exceeds what the same knowledge gives as a macro.** With the
   right coordinate system, 114/120 related tasks are solved, against 80 when the identical piece is a free macro
   (+34) and 26 with plain search. Fixing *where* knowledge applies removes branching that the same knowledge adds
   when it may apply anywhere (cf. H28, HD1, RS2).
2. **The gain depends on choosing the right coordinates.** Trying the family's eight concepts as coordinates one
   after another (no task knowledge) reaches only 45; the free macro library reaches 110. The open problem is
   therefore selection or retrieval of the representation, not its existence.
3. On unrelated tasks, representation and macro are equal (71 vs 70) and a foreign library hurts (36 vs 53 plain).

**Caveats.**
- The oracle reads the reference program.
- E is a subtree of a single witness.
- D = identity (no output decoding tested yet).
- CA2 related tasks are compositions by construction, so a "coordinate" exists there by design.

**Next (EH1-A):** acquire coordinates and a cheap selector without the oracle, at matched compute against free macro
libraries.

### AB1-0 — Sound deductive-pruning headroom, oracle diagnostic (EVENT HORIZON; 2026-12-01; dev, CA2 families)
`examples/ab1_headroom.py`, `results/ab1-headroom-2026-12-01.json`.

**Method.**
1. Plain enumeration (OE on the visible inputs, 60 s) runs to the first level L* with a solution. It finishes that
   level and collects every solution there.
2. The kept behaviours are those of every subtree of those solutions ("keep-all") or of the first solution
   ("keep-one").
3. The same enumerator re-runs, discarding every candidate below L* whose behaviour is not kept.

Because the kept set comes from complete solutions, any subtree that a parent operation needs is kept even if its
output looks unlike the answer. The resulting oracle is sound by construction, and is verified: all 93 solved tasks
are re-found, with the same hidden validity (91/93; the 2 invalid were already invalid under plain search).

**Results (93 of 240 tasks solved within 60 s; 32 related, 61 unrelated; levels 1–4).**
- Candidates to the first solution, plain/pruned, median: **59.5×** (keep-all; 10–90 % range 1.9–76×) and 59.8×
  (keep-one).
- By solution level: 1.0× at level 1, 9.1× at 2, **61.9×** at 3, **75.0×** at 4.
- Seconds: median ratio ~100×; totals 1,143 s plain vs 22.7 s (keep-all) and 10.2 s (keep-one).
- Unrelated tasks gain more than related ones (median 63× vs 17×), because pruning needs no shared knowledge.

**Reading (development, oracle).** Behaviour-level pruning has 1–2 orders of magnitude of headroom on the tasks
Genesis can already solve, and the headroom grows with depth. This number is the ceiling of knowing exactly which
behaviours the answer needs. A deployable rule (invariant, witness function, mined law) must decide from observable
features without the answer, and will capture an unknown fraction.

**Comparison with EH1-0.** EH1's headroom requires shared structure (related tasks) and correct coordinate selection.
AB1's applies to unrelated tasks too and is larger in deep searches. Both diagnostics clear Astra's "change the
environment" bar.

**Next:** AB1-A/OUROBOROS OB1 (docs/OUROBOROS.md). Measure how much of this ceiling can be captured by laws mined from
traces, validated for soundness on held-out traces, against hand-written shape rules, random laws at matched pruning
rate, and self-mining.

**Caveats.**
- Only tasks already solvable within 60 s are measured, so the headroom on harder tasks is unknown.
- Candidate counts include the cost of computing behaviours in both arms.

### SC-1: semantic cognition peers on fresh list functions (2026-12-07; branch `explore/semantic-cognition`; docs/SEMANTIC_COGNITION.md; development evidence only)
- **Material.** 40 fresh development tasks, written by Claude as plain Python. No Rule et al. task was opened. Claude
  also wrote the curriculum, which is a disclosed confound. C = 200,000, one local run, 12 arms.
- **Plain search, P:** 11.
- **probe-v1 (Probe's in-task learning):** 11, the same as its random-cost sham, so **negative**. Its contextual
  variant solves 12.
- **MAC/FAC retrieval:** 12, against 13 for the full-scan memory, at about 1/70 of the activation executions. A random
  shortlist solves 9.
- **Typed concept graph:** **15** (+4 / −0, sign test p = 0.125). Its unique gain (f15) composes two remembered
  lessons. All six gained tasks are out of plain reach at 4C.
- **Not shown:**
  - significance;
  - gains independent of the curriculum.
- **Diagnostic on the same 40 tasks, readings fixed before it ran** (`results/sc2-diagnostic-2026-12-07`):
  - **type guidance: not met.** The graph without the consistency filter and score also solves 15;
  - **longer compositions explain most of the gain.** A behavioural beam over the same concepts, with no graph, solves
    14 and also gets f15;
  - **wrong qualifiers hurt:** shuffled relations solve 11;
  - **MAC/FAC feeding the graph** solves 15 at lower total cost.
  - **Corrected reading:** the gain comes mainly from trying short, checked chains of known concepts before search.
- **Substrate limitation recorded:** REI's `sort` orders by serialized form (`[10, 2]` is unchanged). It is not fixed
  (EXT-1 untouched) and is kept as a MIRROR candidate.

### SC-2: chaining known concepts on externally authored tasks (2026-12-07; `PREREG_SC2.md`; `results/sc2-2026-12-07`)
- **Material.** 120 integer-sequence tasks written by Kimi (`kimi-k3-1-pro`) in isolated calls. The protocol was frozen
  before any task existed. C = 200,000, 7 arms, 118 clean tasks.
- **Primary, KG against P: not supported** (2 / 0, p = 0.5). No Holm secondary is supported.
- **Reliability: failed.** KG has 8 visible-only fits against P's 4. Most are `d_even(...)` programs on boolean tasks.
- **Uninformative at the floor.** Plain search solves 2 of 120, and no arm solves more than 4. The protocol lacked a
  headroom gate.
- **Capability finding.** REI reaches 2–4 % of independently written integer-sequence tasks (negative and multi-digit
  values, conditional and stateful rules) at 200,000 candidates.

### EXT-2: canonical REI (checkpoint 14) against qwen3:4b on fresh Kimi-written tasks (2026-12-07; `PREREG_EXT2.md`; `results/ext2-2026-12-07`)
- **Material.** Round 2's 120 evaluation tasks (Kimi `kimi-k3-1-pro`). They were untouched before the run, and
  hash-checked on both machines.
- **Systems.**
  - REI: lineage checkpoint 14 with `rei-best-d-v1`, in-stream memory on per Frank; 20 s per task on Verda CPU,
    source `892a425ed`.
  - qwen3:4b: the EXT-1 protocol, 3 attempts with feedback; digest verified; Verda L40S. The A6000 named in the
    preregistration was unavailable; this hardware deviation was recorded before any outcome.

| system | solved / 120 | visible-only | cost |
|---|---|---|---|
| plain search P | 14 | 8 | 2,028 CPU s |
| scheduled-best | 27 | 6 | 1,819 CPU s |
| decompose-v1 | 35 | 5 | 1,220 CPU s |
| **REI (rei-best-d-v1)** | **38** | 9 | 1,368 CPU s |
| REI without in-stream memory | 37 | 10 | 1,354 CPU s |
| **qwen3:4b** | **53** | 1 | 15,458 GPU-wall s summed, 0.99 M tokens |

- **R1, REI against Qwen.** Qwen is ahead, 53 to 38.
  - Both solve 30; REI alone solves 8; Qwen alone solves 23.
  - Union 61; exact McNemar p = 0.011.
  - REI-only tasks: J15, J22, J31, K02, K11, M13, M24, N02.
- **R2, REI against plain search: supported.** 24 gains, 0 losses, p = 1.2e-7.
- **R3, in-stream memory:** +1 (M02), 0 losses.
- **R4, by tier** (REI / Qwen):
  - lower 24/29;
  - middle 12/20;
  - upper 2/4.
- **R4, by family:**
  - REI equals Qwen on aggregation (9/9) and arithmetic (7/7);
  - it trails on conditional (1/4), combinatorial (1/4), state-dependent (2/5) and sequence transformations (7/10).
- **R5, reliability.**
  - REI makes 9 visible-only fits against Qwen's 1.
  - REI's evidence-guard flag separates them: of confident answers 35 were right and 2 wrong; of unconfident
    answers 3 right and 7 wrong.
  - Answering only when confident would give 37 answers at 95 % precision.
- **Against EXT-1** (different tasks, so indicative only): the gap shrank from 98 vs 61 of 200 (18.5 points) to 53 vs
  38 of 120 (12.5 points).
- **Limits.**
  - Compute is unmatched.
  - Round 1 of the same generator shaped REI-best.
  - One run.
  - Qwen may know classic functions.
  - REI's tools are taught, not developed.

### COMP-1: goal-directed decomposition on untouched compositional-competence material (2026-12-07; `PREREG_COMP1.md`; `results/comp1-2026-12-07`)
- **Material.** 240 tasks from the competence suite's judging seed 6909. Python references are independent of REI's
  kernel; size, shape and outcomes were unseen before the run. Material hashes were checked on the machine.
- **Run.** 10 s per task, one stream per arm, a dedicated Verda 16 vCPU machine, source `54022ce12`.

| arm | solved | visible-only | CPU s |
|---|---|---|---|
| P | 125 | 18 | 1,092 |
| ST-v2 | 137 | 21 | 933 |
| **DEC-v2** | 156 | 23 | 798 |
| DEC-v2-p2 | 159 | 23 | 769 |
| BEST-v2 | 153 | 22 | 849 |
| **BESTD-v2** | **164** | 25 | 794 |

- **H1 supported:** DEC-v2 > ST-v2, 27 gains against 8 losses, exact McNemar p = 0.0019 (Holm 0.0038).
- **H2 supported:** BESTD-v2 > BEST-v2, 16 against 5, p = 0.027 (Holm 0.027).
- **Descriptive:**
  - H3: DEC-v2 against BESTD-v2, 6 against 14 (p = 0.12);
  - H4: pool v2 on top of decomposition, 4 against 1 (p = 0.38).
- **Where the gains are.** DEC-v2 gains most in the 7–9 band (33 → 40) and the 10–13 band (17 → 26). 36 of its 156
  solves came through decomposition.
- **Preregistered configuration rule:** BESTD-v2 chosen for EXT-2 (190 against 185 over this run plus EXT-2 round 1).
- **Limits.**
  - The suite uses REI's own vocabulary, so it measures accessibility, not breadth.
  - One seed.
  - Visible-only fits rise slightly with decomposition (21 → 23 → 25).
  - decompose-v1 is engineered by Claude, so this is not evidence of autonomous development.
  - BESTD's lead over DEC on this suite comes from in-stream memory (MAC/FAC solved 120 by retrieval on a suite whose
    tasks share parts). EXT-2's preregistration must state whether in-stream memory is on.

## Idea machine (Devpost data)

### I-J — Judge (PREREG_JUDGE.md)
1,500 sealed events. Within-event AUC vs prize: description length 0.639, number of tags 0.614, tag atypicality 0.587 raw /
**0.517 [0.502, 0.531]** with effort and tag count fixed (H1 confirmed, tiny), text novelty vs all earlier projects 0.526 raw /
0.500 controlled, distinctness from rivals 0.487.

### I-G — Generator (PREREG_GENERATOR.md)
K = 50 pairs per event, MH RR stratified by event × tag count: adjacent (rising + under-combined) 1.097 [0.994, 1.209] (G1 not
confirmed; dev 1.30); adjacent − popular +0.157 [0.049, 0.273] (G2 confirmed); popular 0.940 and resampled 0.859 (G3
confirmed: winners use conventional combinations less).

### I-T — LLM proposes, engine certifies: TreeHacks 2026 (PREREG_TREEHACKS.md, PREREG_REPLICATION.md)
364 projects, 62 winners. Closeness AUC: LLM-only 0.468, past winners 0.459, engine-only pairs 0.474, **LLM + certifier 0.549**.
T1 +0.081 [0.004, 0.159] confirmed; T2, T3 not. Replication over 5 generations per arm: +0.081, +0.081, +0.101, +0.052,
+0.095; mean **+0.082 [0.017, 0.146]** (R1 confirmed). Contamination possible (event before the model cutoff), shared by arms.

### I-F — Fresh events after the model cutoff (PREREG_FRESH.md)
Cal Hacks 13.0 (651/92) and HackGT 13 (268/31), user-exported. Pooled +0.052 [−0.012, 0.112] (F1 not confirmed); Cal Hacks
+0.021, HackGT +0.083; positive in 6/6 paired generations. Certifier ideas ≈ last year's winners (−0.006).

### I-I — Imagination engine backtest (PREREG_IMAGINE.md)
Typed capabilities (20 roles), 16 domains; skeletons unbuilt before cutoff T; outcomes in [T, T+2y). Sealed cutoffs 2019–2022,
new salt. Adjacent (each established in the domain, never combined anywhere): winners build them **2.70× [1.19, 7.80]** as often
as comparable non-winners (strata: event × tags × capabilities × domains). Portfolio realized vs frequency control:
0.300 vs 0.163, 0.312 vs 0.106, 0.078 vs 0.075, 0.263 vs 0.091 (**4/4**). Exaptation 0.965 (its dev 1.4× was ingredient count).

### I-S — Situation-level loops and fresh-year replication (PREREG_SITUATIONS.md)
Closing any sense→act loop is winner-associated (dev, even for random loops) → adversary. With it: role-new loops RR 1.0 (dev).
Sealed 2024: pairs_adjacent 6.3× [0.90, 11.6] (P1 not confirmed, underpowered), loops undefined, role-new realized less than
control. Representation lesson: hand-typed roles are too coarse; see ROADMAP.

### T-V — Tunnel vision (measurement, `results/tunnel_vision.json`)
| event | arm | already built | titles repeated across runs | distinct skeletons / run |
|---|---|---|---|---|
| TreeHacks 2026 | LLM only | 0.689 | 0.427 | 49.4 |
| | LLM + certifier | 0.304 | 0.307 | 61.2 |
| Cal Hacks 13.0 | LLM only | 0.725 | 0.278 | 46.7 |
| | LLM + certifier | 0.297 | 0.222 | 60.3 |
| HackGT 13 | LLM only | 0.761 | 0.322 | 51.3 |
| | LLM + certifier | 0.262 | 0.111 | 62.0 |

## What has been learned overall
1. Accumulation + compression + the adjacent possible is the mechanism with the best evidence (E1, E2, I-I).
2. Representation decides what can be discovered (E5, E6/E7, I-S).
3. Every measure gets gamed; adversaries are essential and must themselves be tested (E6).
4. Dev effects shrink on fresh data; only sealed tests count (E3, E4, I-G, I-F).
5. For ideas: effort predicts prizes; the engine's value is pointing at unbuilt, buildable combinations and pulling an LLM out
   of the familiar, not predicting winners.
