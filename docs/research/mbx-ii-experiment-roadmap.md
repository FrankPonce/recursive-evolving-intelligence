# MBX II experiment roadmap (DRAFT, 2026-12-19; amended after Astra's review; Gate 2 in progress, no experiment run)

These are the gates and experiments from the owner's specification §27, with proposed preregistration content. Every
experiment follows `docs/methodology.md`:
- a PREREG committed with the exact runner before the reporting run;
- one reporting run, with negatives kept;
- the ledger and HANDOFF updated;
- nothing tuned on sealed material, and no criterion weakened after results.

Numbers below are **proposals**. The owner fixes them at each freeze, after a smoke has measured costs and noise.
Companions: [proposal](mbx-ii-proposal.md), [feature schema](mbx-ii-feature-schema.md),
[learning contract](mbx-ii-learning-contract.md).

## Gate 0: integrity (main session; blocks every confirmatory result)

- **Fix:** the CTX-1b divergence in budget counters between processes with different histories (the candidate cause
  is the concept memo), and allowance overshoots (up to 0.17 s).
- **Verify:** determinism across processes *with different histories*, at the full 10-reference-second allowance.
- **Then add the `mbx_*` counters** (learning contract §12) as a separate, versioned accounting migration, after
  the corrected accounting version is validated. Confirm unchanged behavior with MBX disabled. Calibrate every counter
  (no zero-cost operations), and record online learning costs for full-trajectory comparisons. Optimizations, all
  implemented in the reference learner: shared task-only projection contributions, cached pure structural features
  charged as if uncached, deterministic top-k.
- **May proceed in parallel:** design documents (these), isolated unit tests, and the synthetic-feedback learner tests
  of Gate 2.

## Gate 1: MBX-A0, activation headroom (diagnostic)

| item | proposal |
|---|---|
| question | Can better selection of already stored, executable memories recover solves at the same allowance, and what blocks the rest? |
| material | spent CTX-1b F0-F7 (checkpoints and hidden scoring by the custodian), and development S0-S3 and ORACLE-1 families; never the next confirmatory families |
| sample | 240 F-tasks + 60 development tasks, drawn by a seeded stratified sampler (phase × returning/new × historical ACT outcome × family) **before any intervention runs**; ≥ 50 % previously unsolved |
| branching | restore the pre-task state; freeze pool and knowledge; each intervention in its own exam; no branch learns or shares search; caches transparent |
| interventions (fixed per task) | ACT (reproduction check), NONE, 8 random 4-sets, SLOT-4 (top 3 + each of ranks 4..23), PAIR (top 2 + pairs from the 3 best SLOT-4 replacements; adaptive, optimistic), OUTSIDE (4 sets with one memory from beyond the shortlist), ACT×4 (supplementary reach probe) |
| measures | headroom vs ACT and vs NONE; slot-4 headroom; activation losses; failure taxonomy (retrieval, ranking, combination, search, acquisition, expressibility, unknown); paired single-slot labels vs ACT's fourth (beneficial, harmful, neutral) and separate participation labels; losses next to headroom; binding-task denominator; stratum-weighted extrapolation; feature sufficiency by within-task ranking, pairwise accuracy, beneficial-replacement recall and activation regret (leave-one-family-out, no training on trajectories containing the held-out family); AUROC supplementary; expressibility sub-labels (proven, bounded-search failure, reference-decomposition mismatch, unknown) from analyst-side references (spent and development material only) |
| integrity (all 0) | ACT reproduction mismatches; exam state changes; determinism differences (1 replicated stratum); budget violations; missing dependencies |
| cost estimate | ≤ 41 allowance units per task, about 34 CPU hours, about $1 at CTX-1b pricing, plus a smoke; one instance type and CPU model |
| reconstruction | custodian-run. Within-session deterministic replay is approved. *Historical* reconstruction (original frozen backend) is used only to understand CTX-1b. *Corrected* reconstruction (validated accounting) is used for every A0 comparison. A corrected ACT baseline replaces the historical one if the fixes change the trajectory. Every branch starts from the same verified pre-task state. States from different accounting versions are never mixed unlabeled |
| decision rule (development hypotheses, frozen before outcomes) | **advance** if net slot-4 headroom ≥ 8 and headroom vs ACT ≥ 12 hidden-valid binding tasks, slot-4 headroom > 0 in ≥ 4 families with none > 50 %, a feature ranker beats CTX's ranking on within-task beneficial-replacement recall at 1 and on pairwise accuracy, and integrity holds. Otherwise **redirect** by the dominant failure class: combination → sequential full-set design; search → MBX-S0 or speed; acquisition or expressibility → knowledge acquisition and representation (studying, multi-hole abstractions, indexed joins). "Unknown" above 50 % → refine the diagnostic before any learner. MBX as a whole is not contingent on A0: small headroom from missing knowledge moves the work to MBX-S0 and strategy-guided acquisition |
| label | the best tested set is an *optimistic ceiling over tested sets*, not a policy or a global oracle |

## Gate 2: sparse reference learner (implementation, synthetic feedback)

- Build `rei/mbx/` per the learning contract: features (registry v0), projection, code, heads, updates, exploration,
  state, telemetry, plus the baselines B2-B5 under one interface.
- **Representation diagnostics** on development observations, before any reasoning result:
  - active-count distribution and utilization;
  - overlap for similar vs dissimilar observations;
  - collisions;
  - perturbation sensitivity;
  - repeat stability;
  - encoding cost.
- **Controlled synthetic feedback.** A planted rule ("memories with property P are used on tasks with property Q")
  must be learned, and a permuted-reward control must not be. Also: learning curves per head; events needed to reach
  a given precision.
- **All mandatory tests** in the learning contract §14 pass, including the full 10-reference-second determinism
  trajectory.
- **Exit criterion:** the tests pass; the synthetic rule is learned (within-task ranking); the sham does not change
  decisions; and inference stays < 2 % of the allowance at development store sizes (or the measured tradeoff is
  accepted by the owner).
- **Status (2026-12-19):** reference learner implemented in `rei/mbx/`, isolated from the living solver.
  - Tests: `tests/test_mbx_core.py` (19) and `tests/test_mbx_controller.py` (19) pass; the full suite is 86 tests, OK.
  - Implemented: RAW and ADV targets (CF as a development diagnostic), the use head as auxiliary, fallback vs
    executed decisions, exactly-once resolution, read-only exams.
  - First synthetic findings: learning contract §15. Within-task ranking is learned, but at the default α and η the
    learned margin is too small to change decisions after 200-600 events.
  - Open: the inference-cost measurement against a real 10-reference-second allowance waits for the `mbx_*` counters
    and calibration.
- **Second review (Astra, Gate 2 at 8e9402a): approved as a reference prototype; not integrated.** Follow-up done:
  - implementation fixes (learnable sources, executable identities, explicit activation sets, a minimal ACT path,
    preflighted budgets, top-k and feature cost models, documented LinUCB float exception);
  - encoders M1-M3; support and prior modes;
  - synthetic world v2 with nulls;
  - the MBX-G2 development diagnostics (`experiments/MBX-G2-diagnostics/RESULT.md`): M3 is the candidate encoder,
    baselines must be screened on α too, and the permutation null is the reference;
  - tests: 56 MBX, full suite 107, OK.
- **Counters and harness (coordinated with the main session):** names, units and charge points are in
  `docs/research/mbx-harness-and-counter-requirements.md`. The main session adds them as accounting v7 after Gate 0.
  A0 and S0 run on the shared harness `rei/intervene.py` (main `104acf4`: allowance override, `inspect`, full
  programs, transitive knowledge, logical deltas). No MBX-specific intervention infrastructure is built.

## Gate 3: conservative activation on development material

- **Arms:** B0 ACT, B1 matched random slot, B2 historical utility, B3 kNN, B4 LinUCB, B5 dense linear, B6 HEUR+
  (addition), M1 MBX-A1. The CTX RAND policy is a separate historical baseline.
- **Targets:** RAW and ADV for M1 and B5, plus the CF diagnostic from matched branches, given to every compared arm
  alike. The online target is chosen by within-task selection quality (ranking, pairwise accuracy,
  beneficial-replacement recall, regret) and frozen before confirmation.
- **Event density, measured first:** eligible decisions, exploration coverage, participation events, reward
  informativeness, learning curves and overhead. If too low, use longer recurring-context trajectories with
  interleaved distractors and multiple returns. Never more learned slots just to get labels.
- **Screening:** α, η and the support gate are screened against the measured event density (contract §15 shows the
  defaults are conservative), together with the within-task code-overlap diagnostic.
  - **The baselines (kNN, LinUCB, dense) get the same prior-weight screen as MBX** (MBX-G2 §4).
  - Encoders: M0 (reference) and M3 (candidate).
  - Support-dependent priors at α ≥ 1 with `specific` support.
  - Every learning claim is judged against the constant, online-randomized and permutation nulls together, with the
    matched-delay control (MBX-G2b; the permutation null alone is not enough).
  - MBX-G2b's development finding: LinUCB was strongest on stationary decisions, kNN on adaptation and context, and
    M3-RAW competitive and pool-stable. A1's parsimony rule stays decisive.
  - Synthetic tuning stops until A0 and S0 measure real headroom.
- **Material:** spent and development streams. Development seeds: 5 projection × exploration combinations.
- **Reported:**
  - learning events per head per session;
  - slot precision;
  - solves (returning, new, controls);
  - controller share;
  - the activation-regret curve against A0's tested ceiling;
  - ablations X1-X12 (proposal §9).
- **Freeze outputs:**
  - registry v1;
  - learning rules and hyperparameters (s_min, α, ε, η);
  - **the strongest non-MBX baseline** (by returning solves on development, ties to the cheapest);
  - adoption thresholds;
  - the stream design and the number of families and seeds.

## Gate 4: MBX-A1 confirmatory

| item | proposal |
|---|---|
| question | Does learned usefulness for the fourth activation slot beat the strongest simple selector and ACT on returning contexts, without harm? |
| material | 12-16 new, independently authored, sealed families (custodian; the count is fixed at the freeze from development power estimates), in longer recurring-context trajectories with interleaved distractors and multiple later returns; multiple prespecified stream orders (counterbalanced orders and repeated seeds are not new families) |
| seeds | ≥ 5 projection/exploration combinations (algorithmic variation); a repeated seed is an integrity test only |
| arms | B0, B1, the frozen strongest baseline, M1 (others from Gate 3 optional, if compute allows) |
| primary | hidden-valid L1-L3 on returning contexts (no double counting of cold-start and learning tasks); **M1 vs the strongest non-MBX baseline**; M1 vs ACT also reported |
| adoption (all required) | (1) aggregate gain > 0 over the primary baseline; (2) gain in a majority of families and more positive than negative family effects; (3) ≥ 10 % relative gain, or ≥ +4 tasks over the experiment when the baseline is below 40; (4) new contexts ≥ −0.25 per block and controls ≥ −2 per stream; (5) zero unresolved integrity failures (6-component exam fingerprint, cross-process determinism with different histories, budget violations, hidden-field test); (6) controller < 2 % of the allowance, or an accepted measured tradeoff; (7) manipulation: M1's selection ≠ ACT's fourth memory on ≥ 20 % of eligible decisions |
| parsimony | if a baseline satisfies (1)-(6) and M1 does not beat it, recommend the baseline; MBX is recorded as negative |
| statistics | effects by family, stream and seed; paired family-block analyses; family- and trajectory-aware uncertainty (block bootstrap over families); tasks are not independent samples |
| lineage | a pass permits new forks; `lineage/rei/` changes only by a separate approved decision |

## Gate 5: mechanism attribution

- Ablate sparse coding (B5, X1-X5), exploration (X10), the prior (X9) and the learning rule (X6-X8) on development
  material, and confirmatorily only if the owner preregisters it.
- **If the dense learner or LinUCB is better, keep that conclusion and adopt the better mechanism.**

## Gate 6: extended cognitive control, one step at a time

- **MBX-A2 (timescales).** Fast/slow compartments (learning contract §8) against the single-timescale M1. Measures:
  - forgetting index;
  - recovery after interference;
  - adaptation after context switches;
  - negative transfer on distractor streams.

  Variants: no decay, fast decay, context suppression. The rule mirrors Gate 4, with M1 as the baseline.
- **MBX-A3 (delayed credit).** Eligibility traces through memory dependencies, bounded and non-repeating, against A2
  or M1. Separately ablated.
- **Multiple learned slots.** Two slots, then sequential full-set selection conditioned on already selected memories.
  This comes only after the single-slot result is understood, and only if A0 showed combination headroom.
- **MBX-S0 (strategy headroom oracle).** Drafted now, independent of A0, and run as soon as Gate 0 allows:
  [`mbx-s0-strategy-headroom.md`](mbx-s0-strategy-headroom.md). It covers 6 frozen schedules, static per-task
  headroom and an optimistic cascade-trajectory oracle. If A0 shows that concepts are mostly absent, S0 and
  strategy-guided acquisition come first.
- **MBX-S1 (schedule selection).** Only after S0 shows headroom and A1's interface is validated:
  - 3-6 frozen schedules (the existing fixed REI schedule; deduction-, forward-, backward-, memory- and
    decomposition-heavy), each summing to the same allowance;
  - the same encoder, an independent strategy head, and the same reward;
  - baselines: the fixed schedule, per-instance regression selection (SATzilla-style), LinUCB.
- **MBX-S2 (adaptive reasoning slices).** Only with genuinely resumable stage state; 5 % work quanta; progress proxies
  validated against final outcomes. Witness scheduling waits until backward-search coverage is understood (CARRY-1).

## Gate 7: context, novelty, studying, valuation (each alone, each with its own headroom check)

| module | first experiment | key controls |
|---|---|---|
| MBX-C | session boundary supplied, identity hidden; prototypes over codes | no inference, existing CTX retrieval, nearest prototype, identity oracle (ceiling only); success = better downstream decisions, not label agreement |
| MBX-N | separate familiarity, uncertainty, expected success, prediction error, difficulty | distance-based novelty, count-based confidence; behavior: high uncertainty → fall back toward the baseline, keep exploring |
| MBX-L | choose unresolved items to study within a separate allowance | no study, equal inline reasoning, random, difficulty-based, recurrence-based; matched study computation; reward only for downstream use (STUDY-1's lesson) |
| MBX-V | shadow valuation only: predictions vs later observed utility; separate immediate, general, context-specific, compression and reliability values | no influence on admission, retention or deletion until predictive value is shown, and then only in a separate experiment |

## Gate 8: recursive improvement

- **Arms:**
  - symbolic learning only;
  - controller with acquisition disabled;
  - controller frozen after initial training;
  - combined ongoing learning;
  - combined learning with selected feedback links disabled.

  Opportunities and computation are equal across arms.
- **Measures:**
  - acquisition rate per stage;
  - reusable discoveries and their transfer;
  - reasoning and learning efficiency;
  - persistence across switches;
  - the controller's contribution beyond a frozen policy;
  - generalization to unfamiliar domains.
- **Claims are graded:**
  1. more knowledge;
  2. a better fixed policy;
  3. more efficient acquisition;
  4. repeated improvement in learning ability over multiple cycles.

  Only (4), with credible controls, supports a recursive-improvement claim. A positive learning curve alone is never
  called recursive self-improvement.

## Deliverables per phase

- a design document;
- source code and exact configuration;
- the feature and state schema;
- tests and a reproducible runner;
- a frozen PREREG where applicable;
- results with negatives preserved;
- a work-accounting report;
- a baseline comparison and failure analysis;
- a HANDOFF update;
- an adoption or rejection decision.


## Status after A0 and static S0 (2026-12-20)

- **Gate 1 (A0): ran** as a labelled diagnostic on development and spent F material (`experiments/MBX-A0-S0-diagnostics/RESULT.md`).
  - Selection headroom: 0 on development; 8 of 235 on F, mostly controls and unpredictable from features.
  - **Does not advance to A1.** MBX-A1 is deferred.
- **Static MBX-S0: ran.** Headroom 7 (F) and 4 (development), led by DECOMPOSE.
- **Cascade:** its development run is in progress.
- **Analyst taxonomy:** in progress.
- **Next priority:** strategy allocation during acquisition, if the cascade is positive; otherwise symbolic
  acquisition, parameterized abstraction and compositional expressibility.
