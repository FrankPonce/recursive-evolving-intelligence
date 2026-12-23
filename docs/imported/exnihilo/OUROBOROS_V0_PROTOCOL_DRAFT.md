# OUROBOROS v0: protocol draft (2026-12-03; NOT FROZEN; the gates below must pass first)

> **Status after development round 2** (RESULTS OURO-DEV2): link 1 (acquisition) strongly positive at matched CPU
> (92 vs 36 certified); H1 oracle headroom 5.6 % fails on the deep-composition generator; B − D = 0. Per the rule
> committed before that round, the witness route does not reach the downstream link with the current substrate.
> Astra's refinements (H1 on the pooled endpoint, power from between-operator variation, CPU-matched D,
> 'causal' vs 'computationally beneficial' verdicts) are adopted for any future freeze.

**Hypothesis (Astra).** Previously acquired cognitive mechanisms improve subsequent mechanism discovery, and the
mechanisms obtained through that feedback produce downstream cognitive utility beyond what equivalent discovery
without feedback achieves.

**Claim scope if every link passes:** a bounded causal cognitive-development cycle inside the supplied architecture
(witness forms, engine, validation, scheduler, index are ours). Not unrestricted recursive self-improvement, not
autonomous invention of the architecture, not general intelligence.

## 1. Frozen deployment architecture (identical for every downstream arm)
- Genesis persistent organism; witnesses admitted through EX-0 with receiver re-certification (`exnihilo/witnesses.py`).
- Reasoning: `Genesis.reason(policy='scheduled', plan='P20-50-30', selector='sel1gi')`:
  - **Forward:** exactly resumable forward search (`exnihilo/schedule.py`).
  - **Backward:** goal-local heuristic image guard and failure memo. The operator length index uses singleton
    relations only, cached per operator implementation and certification domain. The unguarded fallback runs only on
    exhaustion (`exnihilo/backward.py`).
- Execution profile `accelerated`; 10 s per task; 12 workers; machine-diagnostic gates and compromised-run rule as in
  PREREG_PROP1A.
- **Development evidence for this architecture** (RESULTS SHARE-0):
  - same policy for both organisms: 204 vs 201 of 248, 0 losses
  - 7 branching-cost losses 571k → 118k operations
  - witness-first order alone gives no gain (ablation: 570,773 = SEL1G), so the gain is the index

## 2. Arms (identical checkpoint forks; same extraction, certification, admission, de-duplication across acquisition arms)
| arm | second-generation knowledge | role |
|---|---|---|
| A | none | first-generation baseline |
| B | discovered **with** first-generation acquired reasoning (COSMOS-equipped discovery) | feedback |
| C | discovered without it, same candidate budget | no feedback |
| D | discovered without it, **matched total compute** (forward candidates scaled to B's measured CPU) | **primary control** |
| E | discovered with **sham** first-generation witnesses in the discovery engine | sham feedback |
| F | validated human-designed witnesses for the new operators | architectural headroom (never visible to discovery) |
| G | B's second-generation witnesses with first-generation witnesses **removed at deployment** | mediation diagnostic |

- **Primary causal comparison: B vs D.** B vs A establishes incremental utility only.
- **Two distinct interventions:** removing first-generation witnesses at *acquisition* (C/D vs B) and at
  *deployment* (G vs B). They are interpreted separately.

## 3. Operators and evaluation distributions
- **New operators:**
  - Independently authored, sealed, and defined as bounded DSL programs over base + A3 (no code).
  - Installed as black-box primitives: discovery sees only input/output behaviour.
  - The author may know the substrate and the research objective, but not the witness archives, any downstream
    successes or any evaluation outcome.
- **Distributions,** with weights fixed before authoring:
  - **ordinary:** fresh CA2 seeds (to be verified unused). Endpoint: noninferiority.
  - **new-op:** tasks built around the sealed operators.
  - **mixed:** compositions in which first- and second-generation mechanisms both contribute.
  - **Primary utility endpoint:** new-op and mixed pooled, each operator cluster weighted equally.
- **Statistics:** paired per-task outcomes; uncertainty by bootstrap over **operator clusters** for new-op/mixed and
  over families for ordinary (10,000 resamples, seed 0). No retrospective task selection by who solves what.

## 4. Success criteria (separate links; report partial success honestly)
1. **Acquisition:** B certifies more new-operator witnesses than D and E (cluster bootstrap, lower bound > 0).
2. **Utility:** B − A > 0 on the primary utility endpoint (lower bound > 0).
3. **Feedback (primary):** B − D > 0 on the primary utility endpoint (lower bound > 0), and B − E > 0.
4. **Preservation:** B − A on ordinary ≥ −2 percentage points (noninferiority margin, lower bound).
5. **Net of cost:** link 3 still holds when B's extra discovery CPU is charged. D already matches total compute; the
   amortized lifecycle costs are reported (discovery, validation, admission, index construction, scheduling,
   retrieval, deployment).

**The loop passes only if links 1–4 pass**, with link 5 reported. Each link is reported separately.

## 5. Resource accounting (recorded per arm)
- CPU, wall time and memory
- forward candidates and backward operations
- witness applications and index construction and lookups
- cache behaviour and discovery CPU
- pinned files: the first-generation archive, acquisition policy, capability extraction, scheduler, selector, index,
  runners

## 6. Pre-freeze gates (development operators and seeds only; never the confirmation material)
**Gate H1, oracle headroom:** F − A ≥ 15 % of backward-needing tasks on the primary utility endpoint. This keeps
PROP1B_CONFIRM_DRAFT's threshold. Justification: with about 100–150 backward-needing tasks per distribution, 15 % gives
an effect of roughly 15–20 tasks against a cluster-level noise floor of about 2–4 tasks in the pilots.

**Gate H2, feedback-specific headroom:** the witnesses that only feedback discovery finds (B's set minus D's) must
carry utility. Concretely, A + (B∖D witnesses) − A ≥ 5 % of backward-needing tasks. Without H2, link 3 has no headroom
by design.

**Status of the development pilot** (`examples/ouro0_dev.py`, `results/ouro0-dev-2026-12-03/`; PROP-1B's 11
development operators and its pilot-1 witness sets; deterministic proxy of the frozen deployment):

| distribution | A | B | C | D | E | F | G | F − A of backward-needing |
|---|---|---|---|---|---|---|---|---|
| ordinary (80) | 61 | 61 | 61 | 61 | 61 | 61 | 48 | 0 % |
| new-op (88) | 76 | 83 | 81 | 83 | 81 | 83 | 82 | **18.9 %** |
| mixed (88) | 85 | 85 | 86 | 86 | 86 | 86 | 84 | **2.2 %** |

- **H1 passes on new-op and fails on mixed.** The mixed generator (a new operator inside an old wrapper) makes tasks
  easier, not harder.
- **H2 fails:** B = D on every distribution. The witnesses that matter downstream (affine and insertion inverses) are
  found without feedback at matched compute. The feedback-only witnesses (the tier-H list rearrangements) are not
  needed, because first-generation witnesses plus forward search already reach those tasks.
- **Consequence:** the confirmation cannot be frozen with operators like these. The next design step concerns
  *operators and distributions*, not the architecture:
  - development operators whose useful witnesses are *compositions of first-generation inverses* (reachable by
    feedback discovery, hard for forward discovery)
  - tasks where those witnesses cannot be substituted by generic first-generation decompositions
  - **Guardrail:** the confirmation operators are then authored independently, from a spec that describes the
    *property* (composite operators over the substrate) and never our witnesses.
- **What is preserved:**
  - first-generation knowledge is essential (G: ordinary 61 → 48)
  - second-generation knowledge does not harm ordinary tasks (link 4 on dev)

## 7. Registered for later (not before OUROBOROS v0)
- Autonomous discovery of indexing features: Cosmos finding that length (or multiplicity, order, ranges, symmetry,
  connectivity) is the property to index on. VOID / EVENT HORIZON.
