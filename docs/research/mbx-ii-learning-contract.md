# MBX II learning contract (DRAFT, 2026-12-19; Gate 2 reference implementation in `rei/mbx/`, isolated)

**Implementation map:**
- `fixedpoint.py` (§3), `rng.py` (§3), `types.py` (§1-2);
- `features.py` with `domains/integer_lists.py` (the registry);
- `sparse.py` (§4), `plasticity.py` (§5, §7), `credit.py` (§7), `state.py` (§10), `budget.py` (§12);
- `controller.py` (§6-7, §11, §13), `compartments/activation.py` (MBX-A heads), `compartments/*` (reserved);
- `baselines/*` (B0-B5), `synthetic.py` (Gate 2 feedback);
- tests: `tests/test_mbx_core.py`, `tests/test_mbx_controller.py`.

MBX is not active in the living solver: no file in `rei/solver.py`, `rei/context.py` or `rei/work.py` imports it,
which is tested.

What MBX may see, compute, learn and change, and with what exact numerics. It implements the owner's specification
§§3, 5, 7-8, 10-11, 13-15 and 25 for MBX-A1 and reserves the interfaces of the other compartments. The features are
in [`mbx-ii-feature-schema.md`](mbx-ii-feature-schema.md). The rationale is in [`mbx-ii-proposal.md`](mbx-ii-proposal.md).

## 1. Typed observations and events (immutable, versioned)

Each type carries `schema_version` and is a frozen dataclass in `rei/mbx/types.py`. Digests are SHA-256 over a
canonical serialization: sorted keys and integers only, with Q12 values as integers.

| type | fields (A1 subset in bold) |
|---|---|
| `TaskObservation` | **visible_cases**, **input_type**, **output_type**, **features[0:64]**, **validity[224:236]** |
| `KnowledgeObservation` | **memory_ref** (lookup only), **input_kind**, **output_kind**, **program_structure** (features 64-118), **dependency_summary**, **historical counters**, **execution cost** |
| `RelationObservation` | **features[128:175]**, computed from recall's existing outputs |
| `ReasoningObservation` | **budget_left**, operator and dependency counts, anchor summaries, recent outcomes (features 192-207); later: phase, strategy, counters, best visible fit, progress |
| `ContextObservation` | reserved (MBX-C): recent observation codes, strategy outcomes, boundary_observed |
| `CognitiveDecision` | **decision_id**, **compartment**, **mode** (learn, exam), **source** (`greedy`: executed learned decision; `explore`: exploratory draw; `fallback`: ACT's own fourth memory, chosen because the observation was invalid or the controller budget ran out; `forced`: no choice, 4 or fewer candidates), **candidate_refs**, **anchors**, **greedy**, **selected**, **explored**, **propensity** (exact rational), **predicted (ref, q_util, q_use, support, score)**, **fallback_reason**, **decision_work**, **observation_digest** |
| `CognitiveOutcome` | **decision_id**, **visible_verification** (accepted or not), **solution_dependencies** (operator names the accepted program calls, transitively), **work_consumed**, **allowance**, **execution_failures**, **evidence_source** ∈ {visible, external}, **available** (bool) |

## 2. Information restrictions

- **The learner-facing view** (`LearnerTask`) is built by an allow-list constructor from `task['cases']` only. The
  full task object never reaches `rei/mbx/`.
- **Allowed:** visible cases; REI's own reasoning statistics; acquired programs; earlier observable outcomes; genuine
  external feedback, when an experiment defines it.
- **Never allowed:**
  - hidden cases or verdicts;
  - reference solutions, concept identities, family labels, curriculum levels;
  - task ids, future tasks;
  - oracle choices from confirmatory runs;
  - evaluation-only metrics;
  - context identity, unless an experiment defines an oracle control.
- **Memory references** are for lookup, logging and tie-breaking only. No feature is a function of a memory's id.
- **Regression test:** a task carrying `hidden`, `id`, `family`, `level` and `reference` fields, with random contents,
  must produce identical observations, codes, predictions, rewards and learning state as the same task without them.

## 3. Numerics

- **Fixed point.** Features, weights, predictions, targets and δ are integers in Q12 (1.0 = 4096). Intermediate sums
  are 64-bit.
- **Rounding.** `rhaz(n, d)` is round half away from zero of n/d for d > 0:
  `sign(n) · ((2|n| + d) // (2d))`. Every division in this contract uses `rhaz`. Python's `//` on non-negative
  operands and Rust's `u64` division agree.
- **Clamp.** `clamp(v, lo, hi)` on integers.
- **RNG.** SplitMix64 (64-bit state, the standard constants 0x9E3779B97F4A7C15, 0xBF58476D1CE4E5B9,
  0x94D049BB133111EB). There are two independent streams:
  - the **projection stream**, seeded once by `projection_seed`;
  - the **exploration stream**, seeded per REI by `exploration_seed`, whose state is in the checkpoint.

  There is no global RNG, no Python `random` and no `hash()`. A uniform integer in [0, m) uses rejection sampling: draw
  u, and accept if u < 2^64 − (2^64 mod m), returning u mod m.

## 4. Projection and code (shared; fixed)

- **Construction.** For cell j = 0..4095, draw 12 distinct indices in [0, 256) with the projection stream (rejecting
  duplicates within the cell, in draw order), then one sign per connection from the top bit of the next draw. Store the
  `(idx, sign)` arrays and a SHA-256 checksum, plus the construction spec (`projection_version = 1`). On reload the
  arrays are regenerated and compared with the checksum, and a mismatch refuses the checkpoint.
- **Drive.** h_j = Σ_i sign_{j,i} · x[idx_{j,i}] (exact integer).
- **Code.** K = the cells with h_j > 0, sorted by (−h_j, j), truncated to 128. If K is empty, or x has no valid task
  group, MBX **abstains**: the decision is the baseline's.
- **Ablation hooks** (development only): dense code (all positive cells); adaptive threshold (the smallest θ with
  |{j : h_j ≥ θ}| ≤ 128, which is tie-free); all-positive signs; k and fan-in variants. Each is a separate
  `projection_version` or `code_version`.

## 5. Heads and prediction

- Heads in A1: `util`, `use` and `value`. Each has w ∈ Q12^4096 with values in [−2, 2] (that is,
  [−8192, 8192]), initialized to 0, and a bias fixed at 0.
  - **`util` is the only head that influences selection.**
  - **`use` is auxiliary in A1.** It is learned and reported, but never read by a decision. If a later stage lets it
    influence decisions, that contribution is ablated.
  - **`value`** is V(task) on the task-only code (task features + task validity bits). It is the ADV baseline,
    predicted at decision time, which is before any update on that outcome.
- **Prediction:** q_h = clamp(rhaz(Σ_{j∈K} w_h[j], |K|), −4096, 4096).
- **Support:** n[j] ∈ [0, 2^31 − 1] counts updates of cell j, for any head, saturating.
  support = rhaz(Σ_{j∈K} n[j], |K|).
- Reserved heads (`strategy`, `novelty`, `study`, `value_*`) are not read by any decision until their experiment
  enables them.

## 6. Decision: three anchors, one learned slot

Inputs:
- the ranked shortlist R (top 24 executable memories by CTX's existing order);
- the anchors A = R[0:3];
- the candidates C = R[3:N].

Steps:
1. If N ≤ 4 or an exact-fit recall exists: no decision object is created. Activate R (or use recall), as today.
2. For each a ∈ C, in rank order: build x(t, a), its code K_a and q_util(a), and support(a).
3. baseline(a) = rhaz(4096 · (N − 1 − rank(a)), N − 1).
   learned(a) = q_util(a) if support(a) ≥ s_min, else 0 (also 0 when abstaining).
   score(a) = baseline(a) + rhaz(α_num · learned(a), α_den), with α = 1/2.
4. greedy = argmax score, ties broken by rank, then by memory reference.
5. **Learning mode:** draw u from the exploration stream. If u < ⌊2^64 · 1/5⌋ (an exact-probability Bernoulli),
   select a uniform a ∈ C (a second, rejection-sampled draw); otherwise select greedy. Record the nominal propensity:
   P(greedy) = 1 − ε + ε/M, P(other) = ε/M, with M = |C|. Exceptions:
   - **B0 (historical ACT) never explores.**
   - **B1 (random slot)** draws uniformly in learning mode. In exams it uses a read-only draw seeded by the
     observation digest.
   - **Fallback decisions** draw nothing.
6. **Exam mode:** select greedy. No draws, no updates, no history writes.
7. Return `CognitiveDecision`. The runtime validates that the selected reference is in C, the kinds are compatible,
   the cardinality is 4, dependencies are complete, and the budget is sufficient. Anything else falls back to ACT's
   fourth memory, and the fallback is logged.

## 7. Outcome and updates (learning mode only)

The outcome event is emitted by the runner after every learning-phase solve, solved or unsolved. It is never emitted
from inside `solve`, and never in exams.

- `available = False` on infrastructure errors, invalid state or missing feedback. Then there is no update.
- **Resolution, exactly once.** Every learning-mode decision is registered as pending and must be resolved by one
  `observe` call, solved or not. A second call raises. Exam decisions are never registered, and learning from one
  raises. A runner checks `pending_count() == 0` between tasks.
- **What updates the scorer.** Only a learning-mode decision with source `greedy` or `explore`, an available outcome,
  and `executed_ref == selected`. Fallback decisions and actions that were not executed are resolved, and they update
  only the observable per-memory counters and history, never weights.
- **Use target:** u = 4096 if the selected memory's operator name is among `solution_dependencies` (direct, or through
  a dependency closure); otherwise 0. This is participation, not causal necessity.
- **Utility reward (RAW):** success ∈ {0, 1}; cost = min(1, work_consumed / allowance); reward = success − cost/10.
  Everything is exact rationals, converted to Q12 once.
- **ADV:** the util target is reward − V(task), with V predicted at decision time. The value head then learns the RAW
  reward.
- **CF (development-only diagnostic):** the util target is reward − reward(ACT's fourth) from a matched counterfactual
  branch (`cf_baseline_reward`). Without one, the util target is unavailable, and only the use head learns. CF
  feedback is never given to MBX alone: any arm compared under CF receives the same branches.
- The online target is chosen on development material by within-task selection quality, then frozen before
  confirmation.
- **Update**, for each head h ∈ {use, utility} with target r_h, for the selected action only:
  δ = r_h − q_h (computed before any change);
  for each j ∈ K_selected in ascending j: w_h[j] = clamp(w_h[j] + rhaz(δ, 20), −8192, 8192);
  afterwards, n[j] += 1 for j ∈ K_selected (the value head updates on K_task instead).
  (η = 1/20 = 0.05: each update moves the unclipped mean prediction by η·δ, independently of |K|.)
- **Logged, not learned:** the anchors' participation, exploration vs exploitation outcomes, propensities.
  Inverse-propensity estimates, if reported, give their effective sample size.
- A decision is resolved **once**. A second outcome for the same `decision_id` raises an error.

## 8. Later mechanisms (reserved; each ablated separately)

- **A2, fast/slow:**
  - W_fast and W_slow per head, η_fast = 0.10, η_slow = 0.005, q = 0.7·q_fast + 0.3·q_slow (all as rationals with
    `rhaz`).
  - Slow updates come from observed outcomes, gated by support from at least 3 *distinct* experiences (distinct by
    observation digest).
  - Decay is lazy and counted in logical experience steps (a per-cell last-touched step), never in wall time.
  - Variants: no decay, fast decay, context suppression without deletion.
- **A3, delayed credit:**
  - a memory-keyed event log: activation → acquired solution → consolidated abstraction → later reuse;
  - decaying credit in logical steps, bounded per outcome (total credit ≤ 1 regardless of the number of ancestors);
  - each historical event is rewarded at most once.
- **Teacher-student:** a slow prior to the fast compartment. No update without an independently observed outcome.

## 9. Cross-compartment event bus (reserved)

No compartment reads another's weights. Every event type declares:
- origin and destination;
- the observation;
- the available evidence;
- the allowed update;
- the work cost;
- persistence.

A prediction is never treated as verified evidence. No cross-compartment events in single-compartment experiments.

## 10. State, ownership, checkpoints

- **Ownership.** State lives in `rei.ctx['mbx']` of one REI instance. No module-level singletons. Two REIs in one
  process cannot share state (tested).
- **Persisted:**
  - architecture, feature-schema, projection and code versions;
  - the projection seed and checksum;
  - the plasticity configuration;
  - all weights and support counters;
  - the logical step counter;
  - the exploration RNG state;
  - the bounded history used by features 200-205;
  - per-memory counters (99-104);
  - pending decisions (always empty at a checkpoint between tasks);
  - provenance metadata.
- **Memory references.** These are a dependency-complete executable identity: SHA-256 of the program *and* its
  dependency bodies. A bare AST hash is not enough. The program id, the behavioral signature and the episodic source
  are recorded separately. Memories are never merged because they agree on probes.
- **FRESH vs lifelong.** FRESH arms start each session from the declared initial state. Lifelong arms carry it
  forward. No arm receives weights from another.
- **Checkpoint tests:**
  - save/reload;
  - resume mid-trajectory;
  - restore in a new process;
  - interleave two REIs;
  - restore on another supported platform;
  - reject incompatible versions.

  The next decision after a restore must equal the next decision without one.

## 11. Exams

Inside `Rei.exam()`, MBX is in exam mode. The following must not change:
- weights, support, the RNG state, history and per-memory counters;
- pending events, traces and knowledge values.

The experiments' fingerprint gains a 6th component, `mbx state`: a SHA-256 of the canonical serialization. Temporary
locals are allowed. Any cache must be semantically transparent, independent of process history, and unable to change
a budget charge.

## 12. Budget

- **Counters** (added to `rei/work.py` by migration after Gate 0; versioned):
  - `mbx_features` (predicate evaluations + elements scanned);
  - `mbx_project` (signed additions);
  - `mbx_select` (comparisons in top-k);
  - `mbx_score` (weight reads);
  - `mbx_rank` (candidate comparisons);
  - recorded only: `mbx_learn` (weight writes in updates).

  Extra executions use `executions` and `visits_logical`.
- **One allowance.** MBX inference is charged inside the task's allowance, before search. When the remaining work
  cannot cover the decision: stop optional features, fall back to ACT's choice if possible, and otherwise follow the
  standard solver rules. Nothing found beyond the allowance is returned. Cutoffs are deterministic.
- **Learning cost** is recorded per trajectory and included in full-trajectory comparisons.
- **Reporting:** both tracks, matched deterministic work and matched wall clock. Controller time, total solve and
  trajectory time, peak RAM, and all counters are reported. The target is MBX inference < 2 % of the reference
  allowance.

## 13. API

```python
controller = MBXController(config, initial_state)          # rei/mbx/controller.py
decision = controller.choose_activation(task_obs, candidate_obs, anchors, budget, mode)   # mode: 'learn' | 'exam'
controller.observe(decision, outcome, learning_enabled)    # runner event after the solve; no-op in exams
state = controller.export_state()                          # canonical, versioned, hashable
```

The controller cannot:
- create references outside the pool;
- touch `cosmos.OPS`;
- install private dependencies into W_search;
- call the evaluator;
- change a solve's result after the fact.

The integration sequence is the specification's §15.

## 14. Mandatory tests before any confirmatory run

From the specification §25, grouped. Each is a named test in `rei/mbx/tests/` or `tests/test_mbx_*.py`.
- **Representation:**
  - fixed x gives an identical code (in-process, cross-process, after reload);
  - ties broken by index;
  - empty or missing observations abstain;
  - |K| ≤ 128;
  - new memories need no new dimensions.
- **Learning:**
  - δ > 0 raises the active weights and δ < 0 lowers them;
  - inactive weights are unchanged;
  - unavailable feedback gives no update;
  - clipping and rounding are exact;
  - the exploration frequencies match the propensities over a seeded run;
  - a double resolution raises;
  - two REIs do not share state.
- **Integration:**
  - MBX off reproduces the solver exactly;
  - zero-weight MBX equals ACT outside exploration;
  - exact-fit recall is unchanged;
  - the selection is in the pool and the cardinality is 4;
  - private dependencies stay private;
  - temporary operators are removed;
  - a missing memory definition fails safely;
  - fuel is unchanged.
- **Integrity:**
  - the hidden-field injection test;
  - the exam state hash is unchanged;
  - exact checkpoint resume;
  - different process histories give identical decisions and counters;
  - a full 10-reference-second learning trajectory is deterministic;
  - no solution is returned beyond the allowance;
  - failed executions consume work;
  - controller work is charged;
  - Python and Rust agree (once native exists).
- **Adversarial:** large libraries; many similar but useless memories; abrupt context changes; contradictory
  associations; a new useful memory with no history; missing features; costly nested abstractions; an exhausted
  controller budget; no valid opportunity; combination-dependent utility. These run at the real 10-reference-second
  configuration, not only at smoke budgets.

## 15. Gate 2 status and first findings (development; synthetic feedback only)

These come from the reference implementation on `rei/mbx/synthetic.py`: a planted rule, fresh memory references on
every task, 7 candidates, and ACT right on about 25-35 % of tasks. They are numbers from a development tool, not
results.

- **Learning works within task.** After 200 learning events at the specification defaults (η = 0.05, α = 1/2,
  k = 128 of 4096, ε = 0.2), the util head ranks the planted memory above every other candidate on 100 % of pairs in
  60 fresh tasks (`test_planted_rule_is_learned_within_task`).
- **The defaults barely change decisions.**
  - **Margin.** The mean learned margin between the planted memory and the best other candidate is 0.08 after 200
    events and 0.20 after 600. The rank prior can differ by up to 0.5 between shortlist positions, so greedy decisions
    stay at ACT's accuracy (0.35 on the evaluation tasks).
  - **Why.** Candidates of one task share about 75 % of their active cells, because task and context features dominate
    the drive. The mean readout dilutes the candidate-specific signal.
  - **Larger prior weight.** With α = 4 (a test-only value), greedy accuracy reaches 0.73-0.77, against ACT's 0.35.
- **Dense vs sparse.** The dense learner (B5) also ranks within task perfectly, but its margin grows about 2.6×
  slower (0.077 after 600 events).
- **RAW vs ADV.** They are indistinguishable on this world, where all tasks are equally hard.
- **Sham control.** With rewards independent of the selection, decisions stay at ACT's level (0.35-0.37). The raw
  within-task pairwise accuracy is 0.63-0.72, not 0.5, under both RAW and ADV. The likely cause is a consistency
  artifact: the planted memory's codes recur across tasks, so they absorb the early positive-mean updates in the same
  cells. Sham criteria are therefore stated on *decisions* (no more than ACT + 0.1), not on raw pairwise accuracy.
- **Implications for development screening** (Gate 3; for the owner, not decided here):
  - α, η and the support gate need screening against the real event density before they are frozen;
  - the code overlap between candidates is a representation diagnostic to report. Candidate-specific cells, or
    subtracting the task-only drive, are possible changes, each a separate `code_version`;
  - longer trajectories (amendment 7) matter more than first thought.

## 16. Gate 2 review follow-up (Astra, 2026-12-19): fixes, encoder ablations, cost model

**Implementation fixes:**
- **`learnable`:** `CognitiveDecision.learnable` now checks the sources the controller emits (`greedy`, `explore`).
- **Memory identity:** `MemoryRecord.ref` is the dependency-complete executable identity: SHA-256 of the canonical
  program and every private dependency body (`types.executable_identity`). CTX's historical id (which hashes the
  program text alone) is kept as `ctx_id` for logging, and the activation operator name still derives from it.
  Per-memory statistics are keyed by the executable identity.
- **Explicit activation set:** every decision carries `activation_set`, the complete set to install. Forced decisions
  (4 or fewer candidates) list every candidate; others list the anchors plus the learned slot.
- **Minimal path:** B0 (ACT), B1 (random) and B2 (frequency) need no features and take a minimal deployment path
  (`decision.path = 'deployment'`; no `mbx_features` charge). `diagnostic_features=True` computes features anyway
  for shared-interface development controls (`path = 'shared-interface'`). Only deployment-path numbers are cost
  comparisons.
- **Top-k cost:** `mbx_select` charges a deterministic **cost proxy**, not an exact operation count. It is a model of
  bounded-heap selection: a scan of every cell, about log2(k) comparisons per positive cell, and the final sort of the
  winners (`budget.topk_units`). The implementation actually sorts all positive cells (stable and deterministic), so
  the charge describes a cheaper algorithm than the one run. Like every counter it is priced by calibration against
  measured time. Determinism of a charge is not a claim of exact operation accounting (third review, item 5).
- **Feature cost:** `mbx_features` is now an explicit operation-count *model* (a calibrated proxy, not instrumented
  counts): per-case evaluation counts of each
  extractor (task 48, relation 64, anchor 4 per anchor, structure 8 passes per node) times the elements each
  evaluation scans (`features.task_cost`, `candidate_cost`). These constants are updated with the extractors and
  calibrated against time like every counter.
- **Preflight:** every expensive step (features, each drive, each selection, scoring, ranking) checks its exact
  operation count first, against the controller limit and, once `rei/work.py` prices the MBX counters, against the
  remaining task allowance (`meter.limit − meter.units()`). The work is never done and only afterwards found to exceed
  the budget. Exhaustion yields a fallback to ACT's fourth memory, resolved without learning (tested at several
  limits and with a pricing meter).
- **Drive groups:** relation validity bits 242 and 244-246 had fallen into neither the shared nor the candidate drive.
  The dimensions are now partitioned into SITUATION, MEMORY and RELATION (`sparse.py`), and every dimension reaches a
  drive (tested).
- **LinUCB** keeps IEEE doubles, the one documented exception to the integer contract. Its trajectory is identical
  across processes with different hash seeds on one platform and Python build (tested). It is not part of the
  bit-exact native contract, and results on another platform or build must be re-verified, not assumed.
- **Preserved:** the unsuccessful-attempt path. The utility head updates whenever the selected memory was installed
  and the outcome is available, accepted or not. Activation, execution and participation stay distinct.

**Encoder ablations** (development only; `config.encoder`; all keep 4096 cells and at most 128 active, and the same
learning opportunities):

| encoder | connectivity | code | prediction and update |
|---|---|---|---|
| M0 (reference) | 4096 cells × 12 inputs, uniform over all 256 dimensions, signs ±1 | top-128 | q = mean of w over K; local delta rule |
| M1 balanced | every cell: 4 situation, 4 memory, 4 relation inputs | top-128 | as M0 |
| M2 compartmentalized | situation cells 0-1023 (12 situation inputs); action cells 1024-2047 (12 memory inputs); interaction cells 2048-4095 (4/4/4) | top-32 situation, top-32 action, top-64 interaction | q = clamp(S + A): S = mean of w over the situation code (shared by the decision's candidates), A = mean over the candidate's action and interaction cells. Update: situation cells toward the target (δ_S = r − S); action and interaction cells toward the residual (δ_A = r − S − A, with S taken before the update). The use head reads the action and interaction cells only |
| M3 centered | M0's projection | top-128 of h_a − mean_b h_b (rhaz per cell) over the decision's eligible candidates | as M0; codes depend on the candidate pool; by linearity equal to driving x_a − mean_b x_b |

Unselected candidates are never updated and never treated as failures, under every encoder.

**Support and prior modes:**
- **Support** is the mean update count over the candidate's cells (`mean`), or over its cells not active for every
  eligible candidate of the decision (`specific`), so task-common cells cannot inflate it. It is a proxy, not
  calibrated confidence.
- **Prior:**
  - `gate` (the specification's rule): learned counts once support ≥ s_min;
  - `support`: learned × s/(s + s_half), so learned predictions gain influence as candidate-relevant evidence
    accumulates.

## 17. Development diagnostics after the review (MBX-G2; synthetic world v2)

Full record: `experiments/MBX-G2-diagnostics/RESULT.md`: 407 deterministic jobs and two follow-up diagnostics, on
development material only.
- **M3 removes the within-task interference.** Centering the drive cuts within-task code overlap from 0.69 to 0.12,
  keeps same-operator overlap across tasks at 0.47, triples margin growth per update, and generalizes best to unseen
  structure (0.95).
- **M1 does not help, and M2 as configured is worse.**
- **The learned ranking is good across most α and η** (no-prior accuracy 0.73-1.00, mostly ≥ 0.85). Whether it acts
  depends on α·η relative to the rank prior's spacing.
- **At the defaults, kNN and LinUCB change decisions and MBX does not.** LinUCB ranks best on this world, at 2.3× the
  work. Baselines need the same prior-weight screen before any arm is preferred.
- **The sham excess is a visitation × reward-sign artifact of the mean readout.** With constant, information-free
  rewards, operator orderings flip with the reward's sign. The permutation null is the reference null from now on,
  and its distribution is always reported.
- **Mean support is inflated by task-common cells** (M0 about 170, M3 about 50 after identical training).

## 18. Contrastive plasticity, nulls and pool stability (Astra's third review; development only)

**Contrastive rule** (`config.rule = 'contrastive'`, version `contrastive-1`; M0, M1 or M3 sparse, or dense; RAW
reward):
- **Representation.** For each eligible action a, z_a has entries 1/|K_a| on its active cells; z_mean is the mean of
  the z_a over the decision's eligible actions, and d_a = z_a − z_mean (exact rationals).
- **Update, on explicitly uniform exploration draws only** (the ε branch of ε-greedy, which samples uniformly over the
  eligible pool): Δw = η · s · (r − b) · d_selected, with s = k_active.
  - b is the value head's V(task) prediction from the situation code. It is action-independent and computed at
    decision time, before the outcome.
  - Weights are kept at Q24, so the small negative corrections on other candidates' cells are not rounded away
    (tested with r − b = 5/4096).
  - A selected candidate whose cells no other candidate shares moves by about η(r − b)(1 − 1/M).
- **Zero-expectation property.** Under uniform selection and action-independent reward, the expected update is zero:
  Σ over actions of d_a = 0, exact up to per-cell rounding of at most M units at Q24 (tested). Information-free
  visitation can therefore not build a systematic preference, only a random walk.
- **Not a zero-sum over predictions.** Mean readouts of overlapping codes leave a small residual in Σ_a q_a.
- **Greedy decisions** update only the value head (raw reward) and the use head (auxiliary). The utility weights are
  untouched, because the uniform-sampling derivation does not hold for them. A policy-aware variant would need its own
  derivation and tests.
- **Unselected candidates** are never labeled failures. The update is a relative preference.
- **Dense contrastive baseline:** Δw = η (r − b) d / |d|², with d = x_selected − mean_a x_a, weights at Q24. The
  selected candidate's score relative to the decision mean moves by exactly η(r − b) (tested). It separates the
  rule's contribution from the sparse encoding's.
- **Sample-efficiency cost:** only the exploration draws (about ε = 20 % of learning decisions) update the utility
  weights. Measured in MBX-G2b.

**Null and control additions** (`synthetic2`):
- constant positive and negative rewards (exactly +0.97 or −0.1);
- online randomized and zero-mean nulls;
- the block permutation null;
- **a matched-delay real-feedback control:** real outcomes in their own order, delivered after each block of 50
  decisions, matching the permutation null's timing.

The permutation null is no longer the only reference. Each mechanism is read against the constant, online and
permutation nulls together, using the operator win-rate spread (visitation bias) alongside ranking, decisions and
regret.

**Pool perturbations** (`synthetic2.perturb`, `stability`): add an irrelevant candidate; remove an unrelated one;
insert a near-duplicate of the useful memory; reorder; shrink to 4 eligible; grow by 3. Each memory keeps its
reference, so stability is measured for the same memory across pools:
- mean |Δq|;
- unchanged greedy and learned-only choices;
- for sparse encoders, code overlap of the same memory.

Context dependence under M3's centering is read from the context world, split by regime (the operator's usefulness
flips between regimes while observations stay alike).

## 19. Focused comparison after the third review (MBX-G2b; development)

Full record: `experiments/MBX-G2b-focused/RESULT.md`. Seven arms with equal tuning budgets, 5 seeds of real feedback,
3 seeds per null.
- **LinUCB** is the strongest stationary learner (greedy 0.99), at 2.2× the work. **kNN** adapts fastest and handles
  the context rule best. **M3-RAW** is competitive (greedy 0.91, level with kNN; unseen structure 0.95) and stable
  under candidate-pool perturbations, but adapts slowly after reversal (0.49) and loses some context dependence
  (0.68 vs M0's 0.78 in the regime where the rule differs).
- **Contrastive plasticity** removes the constant-reward bias as derived, but at this budget it is sample-inefficient
  (64 utility updates against 300) and noisy, and the dense version behaves the same.
- **Visitation × reward-sign bias depends on the estimator:**
  - kNN is immune (exact ties under constant rewards);
  - M0 is strongly affected; M3 mostly not;
  - LinUCB's greedy mean also drifts with the sign.
- **The matched-delay control** learns as well as online feedback.
- **Baseline correction:** LinUCB's optimism bonus is now off in exams (greedy). The original rows are preserved.
