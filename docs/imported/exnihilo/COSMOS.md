# COSMOS — research track (2026-12-01; audit and proposals, no claims)

**Roles.** Genesis is the intelligence (learns how to solve problems; scorecard: cognitive development). Cosmos is the
imagination and discovery engine (discovers possibilities nobody asked about; scorecard: expansion of *functional*
possibilities). EX NIHILO is the whole system, including the loop between them. The tracks converge only through
experimentally validated cognitive inventions, not premature architectural integration (Astra, 2026-12-01).

Recent work (memory, libenum, H28, list_functions) was almost all Genesis. This document restarts Cosmos. H28 and SI1 are
unchanged.

## 1. Audit: what already exists for each direction

| # | Direction (Astra) | Existing machinery | Evidence so far | Gap |
|---|---|---|---|---|
| A | Action-affordance discovery (new reachable state transitions) | `laboratory.py` (intervention worlds, controllable effects, codebooks, derived/composed worlds), `affordances.py` (availability vs lineage, measured by new rollouts) | organism run: 122 purpose-free capabilities, 35 worlds (AUDIT_CURRENT); no comparison against a baseline on *reachable states* | Measure reachable-state expansion and cost, not output distinctions |
| B | Instrument invention | `instruments.py` (hidden-physics family, label-free orthogonal factor basis, calibration only for evaluation), `realdata.py`/`domains.py` (dimensions incumbent metrics lump), E5 | E5 confirmed on PowerCons (representation drives discovery); instruments recover gain/delay only with exhaustive observers; consilience-by-action failed | Strong baselines (plain enumeration, feature libraries), independent real-world validation |
| C | Failure-driven capability discovery | organism archives negatives; `laboratory.discover` archives failures | not studied | Characterise what failed inventions actually *do* (behavioural signature + transfer probe) |
| D | Cross-universe transplantation | `connectors.py` (cross-organism transfer with re-execution), lab `transform` laws ("cross-engine physics" +4.8 codebooks, n = 6), memory transfer value | dev pilots only | Structural (not surface) criteria for transferability |
| E | Counterfactual invention histories | `memory.py` lineages, `market_exchange.py`, LA (remembered > matched non-remembered libraries +0.75) | value is visible at library level (LA), not per entry (CF-R) | Independent populations + whole-library exchange as the credit design |
| F | Hidden technological dependencies | none | — | **First experiment (HD1, §3)** |
| G | Endogenous universes | `laboratory.mutate_world/compose_world/derived_world` (bounded families: schedule, permutation, table; depth ≤ 3) | composed worlds exist; no test of whether they yield transferable discoveries | Universe generator inside an immutable kernel + transfer test |
| H | Retrospective application discovery | `arena.py` (frozen external challenges never update search), organism invented objectives, `imagination.py`/`situations.py` (idea level) | 3 fresh challenges passed technical gates | Characterise first, then expose to unrelated application environments |

Reading: Cosmos already has most of the *machinery* (purpose-free archives, worlds, instruments, frozen arenas). What it
lacks is **experiments with strong baselines that measure functional capability**, the same gap Genesis had before BC.

## 2. Cosmos scorecard (separate from Genesis)
* Primary: independently validated functional capabilities discovered (designer-hidden targets reached, reachable-state
  expansion, instruments that predict something held out), and their **depth** (how many prior inventions they need).
* Secondary: exploration cost (wall-clock, all costs charged), transfer to unrelated environments, later value of
  initially low-value discoveries.
* Never: program counts or serialized-output novelty as invention (AGENTS.md).
* Baselines always include random combination and the strongest plain method (exhaustive enumeration where feasible).

## 3. First experiment: HD1 — hidden technological dependencies

**Question.** When valuable capabilities need combinations of individually valueless intermediates, does purpose-free,
affordance-driven discovery reach more of them, and deeper, than immediate usefulness, novelty or compression, at equal
compute?

**Prior art (verified 2026-12-01).** Arthur & Polak, "The evolution of technology within a simple computer model",
*Complexity* 11(5):23–31, 2006: technologies built by randomly wiring NAND circuits and testing them against a list of
*needs*; complex circuits appear only via intermediates, and removing key intermediate needs traps the system. Lenski,
Ofria, Pennock & Adami, "The evolutionary origin of complex features", *Nature* 423:139–144, 2003 (Avida): EQU evolved in
about half the populations when simpler functions were rewarded, and in none when they were not. Both systems need the
intermediate purposes to be *rewarded*. **HD1's question is whether purpose-free discovery can replace those intermediate
rewards.** That would be the original EX NIHILO claim in a controlled form.

**Universe (v1).** Arthur–Polak style: capabilities are Boolean functions of n ≤ 4 input bits (truth tables), built from a
primitive (NAND) by wiring existing capabilities together. Hidden targets: a designer list of functions with a dependency
structure (e.g. AND/OR/XOR → half adder → full adder → 2-bit adder; equality, comparators, majority, parity). Dev pilot may
use a list modelled on Arthur–Polak's published needs (external designer); the confirmatory families are authored by an
isolated author (`orchestrator.py author --isolated`) and sealed. Arms never see targets except where stated.

| Arm | Selection principle | Sees targets? |
|---|---|---|
| A random | random wiring; archive everything | no |
| B immediate usefulness | keeps only what matches a target exactly (Lenski "no subfunction reward" analogue) | final targets only |
| B+ needs-visible | Arthur–Polak: every listed need rewarded (ceiling reference, not a competitor) | all |
| C novelty | keeps any new truth table | no |
| D compression | keeps components that shorten many archived circuits | no |
| E library affordance | keeps components by how many new truth tables they open one combination away (adjacent possible) | no |
| F EX NIHILO | the Cosmos portfolio (bandit, sleep, adversaries) on the same primitive | no |

Equal wall-clock per arm, all costs charged; plain exhaustive enumeration of circuits by size is reported as the strong
baseline. **Outcomes:** targets reached (hidden-case verified), depth reached, time to each target, archive size, and how
often a target's circuit uses intermediates that had no value when archived. Pre-registered falsifier: E/F do not reach
more targets (or deeper) than C and A at equal compute.

### HD1 revisions after Codex critique (2026-12-01, codex_outbox 03:42) — supersede the table above where they differ
1. **Boolean-specific implementation, not the current Cosmos kernel.** Sleep only evaluates unary extensions and the
   adversary rejects `NAND(x, x)` (= NOT), so the portfolio cannot run as is. Arm F = Cosmos *principles* (bandit over
   selectors, adjacent-possible consolidation) re-implemented on circuits, with legitimacy tests frozen before any arm runs.
2. **Functional identity = exact ordered truth table** (multi-output: tuple of tables). Never partitions (they merge
   AND/NAND, XOR/XNOR); constants and complements kept and tested explicitly.
3. **Target-aware controls are fair and labelled as such:** B1 exact-match only; B2 Arthur–Polak (partial truth-table match
   improvement + cheaper equivalents retained); B+ needs-visible ceiling. Purpose-free arms are compared with B2, not B1.
4. **Depth ≠ construction history.** Report expanded gate count, circuit depth and historical reuse separately. Necessity of
   an intermediate is measured by availability ablation (remove it from the archive, keep descendants executable), as
   `affordances.py` already distinguishes availability from lineage.
5. **Falsifier includes semantic-deduplicated exhaustive enumeration** with matched wiring, fan-out, archive capacity and
   proposal budget. If enumeration reaches every target, the universe is a diagnostic, not a test.
6. **Size:** keep n ≤ 4 as the diagnostic universe; enlarge only after measuring saturation of enumeration, never merely to
   defeat it (2^(m·2^n) functions; 6–8 inputs are still cheap to verify).
7. **Prior art:** selecting for offspring diversity = Evolvability Search (Mengistu, Lehman & Clune 2016); HD1's selector E
   is not new. "Purpose-free" still uses designer-chosen intrinsic rewards; say so.
8. **Statistics:** one preregistered primary endpoint (hidden targets reached at equal wall-clock), family-level uncertainty
   (several independently authored target families), censored time-to-target, matched-selector ablations (a portfolio win
   alone does not identify affordance selection as the cause).

## 4. Later directions (order, gated on HD1)
1. **A + G**: reachable-state expansion in laboratory worlds; then bounded universe generation judged by transfer.
2. **B**: instrument invention with plain-enumeration baselines on a fresh real dataset (independent validation).
3. **E**: independent populations, whole-library exchange (uses LA's finding).
4. **C, H**: characterise-first archive; retrospective application discovery against frozen arenas.
5. **Technological dependency learning** (education for Cosmos): learn recurring *enabling* relations from executable
   invention histories (e.g. HD1 histories), then test whether they guide discovery in a structurally different universe.
   Separate from Genesis's curricula.

Hypothesis ids for these are assigned only after the HD1 design is reviewed (CS-prefix reserved).

## 5. Commercial note
Cosmos may be the faster route to a product (a validated instrument, algorithm or diagnostic) than Genesis. Any such claim
needs a reproducible implementation, independent benchmarks, comparison with incumbent methods and documented limitations
(see docs/FUNDING.md). None exists yet.
