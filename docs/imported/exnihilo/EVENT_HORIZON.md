# PROJECT EVENT HORIZON: high-risk track (design, 2026-12-01)

Proposed by Astra (research/chatgpt_outbox.md, 2026-12-01). This track is isolated from the main roadmap. It never
interrupts MS1, RS1/RS2 or EX-0, and its code lives on `explore/event-horizon` until a diagnostic justifies more.

**Hypothesis.** Genesis's combinatorial bottleneck (H28, HD1: more knowledge widens every level) may yield more to two
kinds of acquired mechanism than to further search tuning:

- **EH, representation invention:** find E, D, g with f(x) = D(g(E(x))), where g is much cheaper to find than f.
- **AB, deductive mechanism invention:** find constraints that eliminate whole families of candidates before they are
  enumerated. Examples are invariants, preconditions, inverse semantics and equivalences.

**Selection principle (our distinctive claim, untested):** keep such inventions for their causal effect on later
learning, as RS2 tests for macros. Compression and current-task success are not the selection criteria.

## Order of work: oracle first

Astra's rule: if even the ideal representation or deduction gives little improvement, change the environment before
attempting autonomous discovery.

### EH1-0: representational headroom (oracle diagnostic, next)

1. Measure headroom on our **existing** development panels first: CA2 related and unrelated tasks, and list functions.
   - For every task the plain enumerator fails at 10 s, search a bounded space of DSL-expressible encodings
     (E_in, E_out) with an executable decoder D, where D(E_out(y)) = y is checked on all train and hidden cases.
   - Then check whether g becomes findable.
   - Report the fraction of failures rescued, and the time ratio with E and D costs charged.
   - This says whether our current tasks have representational headroom at all.
2. If the headroom is small, author a fresh family with a latent simpler coordinate system. The planted structure must
   not be expressible as a short program in the base DSL, or the diagnostic only measures depth.
   - Run arm F (oracle E/D) against arm A (current Genesis).
   - Proceed only if F is at least 10x cheaper at matched success.
3. Only then the full arms, at matched total compute with encoding, decoding, discovery, validation and deployment
   costs charged:
   - A: current Genesis
   - B: ordinary learned macros
   - C: random encodings
   - D: compression-selected encodings
   - E: encodings selected by downstream utility
   - F: oracle

Known trap: in our DSL, an encoding expressible as a 2-op program only saves about 4 levels. Any such "headroom" is
depth reduction, which macros already deliver. An encoding is interesting only if g lives in a different program
space than f: different element types or a different operator set reached through E.

### AB1-0: deductive headroom (oracle diagnostic)

For failed tasks, compute offline which candidate families an ideal pruning rule could remove. For example, an
abstract signature check that rejects a subtree whose output length or element-type profile can never match. Measure
how many candidates the plain enumerator visited that such an oracle would have removed, and the resulting time.
Learned rules come afterwards:

- Neo-style conflict lemmas learned from failed candidates
- inverse semantics (witness functions) per operator
- abstract-interpretation signatures

These must beat strong synthesis baselines. Blind enumeration is not a sufficient baseline (Lessons: strong
baseline).

### OUROBOROS: integration direction (not before EH1/AB1 show headroom)

Genesis's search traces become observations for Cosmos. Cosmos proposes candidate mechanisms (pruning rules,
encodings), exports them through EX-0, Genesis re-executes and validates them, and the receiver's learning speed is
the endpoint. The first step is one-way transfer that measurably helps the receiver (EX-0 priority 5).

## Prior work to verify against primary sources before any novelty claim

Each item still needs its authors, year and claims checked against the arXiv or publisher abstract (Lessons).

- **Representation change:** Amarel 1968 (missionaries and cannibals); DreamCoder (Ellis et al.); Stitch.
- **Deductive and inductive synthesis:**
  - FlashMeta/PROSE (Polozov and Gulwani 2015, witness functions)
  - lambda-squared (Feser et al. 2015)
  - Blaze (abstraction refinement)
  - Neo (Feng et al. 2018, conflict-driven learning of pruning lemmas, the closest prior work to AB1/OUROBOROS)
- **Equivalences:** e-graphs and egg (Willsey et al. 2021), equality saturation.
- **Pruning:** abstract interpretation for pruning in synthesis.

## Moonshot targets (aspirational, not expectations)

An autonomously acquired representation or deductive mechanism would count as a major leap if it gave:

- a 10x or greater reduction in total computation on a class of independently authored problems, net of acquisition,
  conversion and maintenance costs
- transfer to a separately authored family
- solutions beyond the current runtime's reach at a much larger budget
- no loss of earlier competence
- no external LLM in discovery

All runs stay bounded, reproducible and inside the fixed trusted evaluation kernel.

## Status after the witness route (2026-12-03) and the EH-R re-check design (committed before running)
**Audit of EH1-0 (Astra's request):**
- **The oracle "representation" fell into this file's own known trap.** It was a *DSL subtree of the reference
  program* applied at the leaves, with the identity decoder. Its gain (114 vs 80 for the same piece as a macro) is
  depth reduction plus *positional restriction*: it fixes where knowledge applies. It is not a different program
  space.
- **Its baseline was the old plain forward enumerator** (26/120 related). Genesis now has accelerated forward search,
  confirmed acquired witnesses, the guarded selector with the operator length index, and the protected scheduler.

**EH-R** (`examples/eh_recheck.py`; output `results/eh-recheck-2026-12-03/`):
- **Tasks:** EH1-0's 120 related tasks (CA2 seeds 1–3), the same oracle encoding E per task (`eh1_headroom.oracle_encoding`).
- **Arms** (10 s unless stated; accelerated; 12 workers; one shuffled pool):

  | arm | definition |
  |---|---|
  | GEN | current Genesis on raw inputs: `reason(policy='scheduled', plan='P20-50-30', selector='sel1gi')` with the 18 first-generation witnesses |
  | GEN-REP | the same Genesis searching g on E(x), with E applied first and its cost charged (EH1-0's oracle representation) |
  | GEN-3x | GEN at 30 s (equivalent additional compute) |
  | PLAIN | EH1-0's plain enumerator at 10 s (the old baseline, for continuity) |

- **Endpoint:** hidden-case validity. For GEN-REP, g∘E is evaluated on the raw hidden inputs.
- **Reading fixed in advance:** if GEN − PLAIN absorbs most of EH1-0's headroom and GEN-REP − GEN is small, then
  within-DSL coordinate changes are no longer a frontier. EVENT HORIZON must then move to representations *outside*
  the DSL's program space (next design, EH2), exactly as this document required.

**EH-R result** (RESULTS "EH-R"):
- **Today's Genesis absorbs most of EH1-0's headroom:** 99/120 vs plain 41, out of
  the oracle's 114.
- **Oracle coordinates still add +15 valid** (18 gained /
  3 lost) at **~10× less time** (0.312 s vs 3.265 s).
- 3× compute adds 1.
- **The pre-stated reading is only half met:** Genesis absorbed most of the headroom, but GEN-REP − GEN is not small.
  Within-DSL coordinates therefore remain an efficiency frontier, and their acquisition and selection without the
  oracle (EH1-A) is still open.

## EH2 — representations outside the DSL's program space (design, 2026-12-03; oracle first; not started)
**Aim:** environments with a latent representation in which the task is cheap, but which is **not** a short program
in the base DSL. The g found in the encoded space must therefore live in a different program space, as this
document requires.

**Candidate environments** (each with an executable encoder E and decoder D and a preservation contract
D(E(x)) = x, checked on every train and hidden case):

| environment | raw form | latent representation | example tasks |
|---|---|---|---|
| sparse vs dense sets | sorted element lists | bit vectors over a universe | complement, symmetric difference, shifts |
| run-length | dense lists with runs | (value, count) pairs | scale run lengths, drop short runs |
| polynomial values vs coefficients | p(0..n) | coefficients | derivative, p(x + 1), products |
| permutations | one-line notation | cycle notation / inverse table | inverse, power, conjugation |
| coordinates | flattened grids | (row, col) tuples | transpose, rotate, reflect |

**Arms**, at matched total compute:
- A: current Genesis on raw inputs
- F: oracle E/D, with Genesis searching g on E(x) and applying D
- a conventional transformation (sorting, transposition) as a strong non-oracle baseline
- random encodings (bijective scrambles of the same size)
- macros made from the same E pieces
- A with 3× compute

**Charging and endpoint:** E/D costs are charged; the endpoint is hidden-case validity plus time to a valid solve.

**Gate (from this document):** proceed to acquisition only if F is ≥ 10× cheaper at matched success, or solves a
substantial share of tasks A cannot, *and* the gain is not reproduced by macros of the same pieces.

**Acquisition afterwards:** whether Cosmos can find E/D pairs, from a space of structural encoders (grouping,
counting, indexing, positional), selected by downstream utility.

### EH2-0 implementation (committed before the full run; smoke test only so far)
- **Code:** `examples/eh2_envs.py` (environments), `examples/eh2_oracle.py` (runner); output `results/eh2-oracle-2026-12-03/`.
- **Environments:**
  - **bits:** subsets of 0..11 ↔ 12-bit vectors
  - **runs:** dense lists with runs ↔ [value, count] pairs
  - **poly:** p(0..6) ↔ trimmed monomial coefficients (exact interpolation)
  - **perm:** one-line notation ↔ inverse table
  - **grid:** flattened 4×4 binary grids ↔ sorted (row, col) pairs

  Preservation D(E(x)) = x is asserted on every case.
- **Tasks are sampled, not hand-picked.** Each is y = D(g(E(x))), where g is a random well-typed base-DSL program of
  2–5 nodes over the latent (`sham_program`; half the time composed with an `h_map`/`h_filter` whose element function
  is random). A task is kept only if:
  - g's outputs are canonical latents, so the reference g reaches E(y) exactly
  - the raw outputs take ≥ 3 values and differ from the inputs on ≥ 8 of 16 cases
  - its behaviour on a fixed probe set is new

  Up to 24 tasks per environment, seed 1, with a 600k-sample cap. Cases are 8 train and 8 hidden.
- **Arms** (current Genesis: scheduled P20-50-30, sel1gi, the 18 first-generation witnesses; accelerated; 10 s; one
  shuffled pool; 12 workers):

  | arm | definition |
  |---|---|
  | A | raw inputs |
  | A3x | raw inputs, 30 s |
  | F | oracle: search g on (E(x), E(y)); the answer is D∘g∘E |
  | MACRO | E and D installed as ordinary operators `d_eh_enc`/`d_eh_dec`, usable anywhere |
  | CONV | delta coding (first value plus differences ↔ prefix sums), searched like F |
  | RAND | per-task random value bijection on [−60, 60] plus a position permutation per length, searched like F |

- **Diagnostic ENC/DEC:** can Genesis find E or D itself as a base-DSL program in 30 s (one task per environment)?
- **Smoke test** (2 tasks per environment, 2 s; not a result): F 10/10, MACRO 10/10, A 2/10; no E or D found in the DSL.
- **Reading fixed in advance:**
  - **Gate passes** if F − A is substantial (≥ 25 % of tasks, or paired time ratio ≥ 10×) and F − MACRO is also
    substantial.
  - **If MACRO ≈ F:** the gain is the *operator* E/D, not the coordinate system. EH2 then reduces to operator
    acquisition, the route Genesis already has.
  - **If F ≈ RAND or F ≈ CONV:** the gain comes from the coding framework, not from the specific representation.

## EH2-A — acquiring representations: selection (A0), construction (A1), transfer (A2) (design, 2026-12-03; not started)
**Question:** can Cosmos find that a different way to represent experience makes later reasoning easier, without
being told which representation?

Astra's review (outbox, 2026-12-03) splits this into three claims:

| stage | question | success would establish |
|---|---|---|
| **A0, selection** | can Cosmos pick a useful E/D pair from a *supplied* library? | autonomous selection, not invention |
| **A1, construction** | can Cosmos build useful E/D pairs by composing general structural primitives? | bounded representation construction |
| **A2, transfer** | do acquired representations make later representation discovery easier? | a candidate OUROBOROS feedback route (sketch only) |

A0 and A1 are designed together here. A0 is implemented first, as a control and an infrastructure check.

### What EH2-0 does and does not show (input to this design)
- With one supplied pair, Astra's STRUCTURED-MACRO is F, so EH2-0's F − MACRO gap is constrained search (where E and
  D go). It is not a separate representational effect.
- Here STRUCTURED-MACRO becomes a real control: a structured portfolio over the *whole* library, with no training.

### Data, splits and units
- **Environments:**
  - the five EH2 environments (bits, runs, poly, perm, grid)
  - a **null environment:** raw-DSL tasks (random base-DSL programs on random lists, as in CA2's unrelated tasks),
    where no alternative representation should help
- **Splits:**
  - **Seed 1** (EH2-0's tasks) is spent and used only for design.
  - Per environment, **acquisition** uses seed 2 (12 tasks; acquisition sees only these, with train cases) and
    **evaluation** uses seed 3 (24 unseen tasks; 8 train and 8 hidden cases).
  - Seed-3 outcomes never feed selection.
- **Unit:** the environment. Results are reported per environment, never only pooled. Six units in development
  support no inferential claim.
- **Bias disclosure:**
  - Claude authored both the environments and the A1 primitives, knowing the oracle encoders. The development round
    cannot rule out that the primitive set is tuned to them.
  - **Confirmation therefore needs independently authored environments** (Codex, sealed), with the primitive set and
    the procedures frozen *before* authoring.

### Candidates
**A0 library** (supplied; it contains the answers, so this tests selection only):
- the five oracle pairs
- identity
- conventional transforms: delta coding, reverse, sort-with-permutation
- 5 random reversible distractors (EH2-0's RAND construction)

**A1 construction space** (frozen here, before any construction run):
- **Primitives:** elementary structural maps, each with one hand-written inverse ("reconstruction") and a declared
  domain condition:

  | primitive | map | inverse / domain condition |
  |---|---|---|
  | `enum` | x → [[i, xᵢ]] | order by index |
  | `nz` | keep pairs whose value ≠ 0 | zero-fill to a length L; domain: L is constant on acquisition inputs |
  | `fst`, `snd` | drop one component | re-attach the dropped component if it was a constant or the position on acquisition inputs; otherwise invalid |
  | `swap` | [[a, b]] → [[b, a]] | itself |
  | `sortp` | sort pairs | restore order by the index component; domain: an index component is present |
  | `divmod_k` | elementwise n → [n // k, n % k], k ∈ 2..8 | a·k + b |
  | `group` | adjacent equal values → [[v, count]] | expand |
  | `diff` | delta coding with head | prefix sums |

- **Candidates:** compositions of up to 4 primitives *or their inverses*.
- **Decoders are never written per candidate.** They are derived mechanically by composing primitive inverses in
  reverse order. Humans supplied about 10 primitive inverses, not one decoder per environment. This is how decoder
  generation is accounted for.
- **No template equals an oracle encoder, with one disclosed exception:** `group` *is* run-length coding at depth 1.
  A depth-1 adoption counts as **primitive reuse (selection)**, not construction. Every adopted candidate records its
  ancestry and depth.
- **Expected reachability** is stated in advance and measured, not tuned:
  - bits = inverse of (`fst`∘`nz`∘`enum`)
  - grid = `divmod_4`∘`fst`∘`nz`∘`enum`
  - perm = `snd`∘`sortp`∘`swap`∘`enum`
  - runs = `group`
  - **poly's monomial coefficients are not reachable** (iterated `diff` gives only partial Newton forms)

  Unreachable stays unreachable: **no grammar redesign after seeing A1 results on these seeds.** Any revision is a
  new labelled round on new seeds.

### Validation of each candidate (before utility)
- **Type and domain filter** on acquisition inputs.
- **Round trip D(E(x)) = x on:**
  - 200 independent generator draws
  - adversarial inputs: empty list, singletons, duplicates, extreme values, extreme lengths, values outside the
    universe
- **Each candidate's admissible domain** = the environment's declared raw domain ∩ its primitive conditions. Out of
  domain at deployment → raw search.
- **Report:** collisions (E not injective on draws), information loss, variable-length behaviour, domain
  restrictions, and pass rates.
- **All reversibility claims are empirical.** None is certified.
- **De-duplication** by observational equivalence of E on probe inputs.

### Utility and selection (A0 and A1 alike)
- **Utility of a candidate:** on the 12 acquisition tasks, current Genesis searches g on (E(x), E(y)) with a short
  budget. Utility = valid solves on held-back *acquisition* cases minus raw search's, then mean time.
- **Successive halving with pre-set budgets:** 0.5 s per task for all candidates; the top 20 % get 2 s.
- **Equal total acquisition CPU per environment for A0 and A1.** It is charged and reported together with candidate
  generation and validation.
- **Adoption rule:** adopt the top candidate only if it beats raw on acquisition solves by at least 2 tasks.
  Otherwise adopt nothing. This is what the null environment tests.
- **Persistence:** an adopted pair is stored in Genesis as an executable capability (EX-0 kind `representation`, with
  its domain and ancestry).

### Evaluation arms (seed 3; 10 s per task; current Genesis as in EH2-0; one shuffled pool)
**Deployment policy for every representation arm** (fixed): 30 % raw search (protected), then 70 % encode → solve →
decode with the arm's representation(s).

| arm | definition | role |
|---|---|---|
| RAW | raw search | existing capability |
| RAW-3x | raw search at 30 s | extra compute |
| CONV-BEST | the conventional transform best on acquisition tasks | established representation engineering |
| RANDOM | a random round-trip-valid A1 candidate, not selected | does any reversible encoding help? |
| MACRO | all A0 library pairs as free operators | EH2-0 baseline |
| **STRUCTURED-MACRO** | structured portfolio over the whole A0 library, 70 % split equally across entries; no training | constrained search without selection |
| FIXED-BEST | the single library pair best on *pooled* acquisition tasks across environments, deployed everywhere | strong training-selected fixed library |
| **A0** | per-environment selection from the A0 library | autonomous selection |
| A1-SEL0 | selection among depth-1 primitive candidates only, same budget | selection from the same primitives |
| **A1** | per-environment selection from constructed candidates | bounded construction |
| ORACLE | the true pair, same 30/70 policy (also pure F, as in EH2-0) | ceiling only |

- **Endpoints:** per-environment hidden-case validity and time to valid solve.
- **Accounting:** discovery CPU, deployment CPU (including E/D), stored-candidate memory, and counts of candidates
  attempted, round-trip-valid, distinct and adopted.

### Readings fixed in advance (development round)
- **A0 is supported** if A0 > FIXED-BEST and A0 > STRUCTURED-MACRO in ≥ 4 of 5 non-null environments, and the null
  environment loses ≤ 1 task against RAW.
- **A1 is supported (bounded construction)** if all of these hold:
  - A1 > A1-SEL0 in ≥ 3 of 5 environments at matched resources
  - A1 > RANDOM
  - at least one environment adopts a candidate of depth ≥ 2
- **Otherwise** the result is reported as primitive reuse or selection.
- **Other comparisons:**
  - A1 against A0 shows how much of supplied selection construction recovers.
  - Fraction of the ORACLE ceiling is reported but is not a criterion.
- **Negative results are kept as they are.**

### A2 (sketch only, not designed for running)
- Adopted compositions become new primitives in another environment's construction space.
- Measure candidates evaluated to adoption and the acquisition CPU, against the unseeded space.
- This links EVENT HORIZON to WORMHOLE and OUROBOROS.

### Later: task-sufficient representations (EH3)
Reversibility is a starting constraint that makes correctness checkable, not a permanent requirement. Lossy
representations that keep what the task needs (sets that forget order, graphs that forget coordinates) are a
separate, later question with a weaker sufficiency contract.

### Order of work
1. **A0 infrastructure:**
   - library and validation harness
   - utility probe
   - deployment policy
   - all non-A1 arms
   - development smoke test
2. **The A1 generator:**
   - reachability report on seed 1 only (expected depths listed above)
   - development smoke test
3. **One development round on seeds 2 and 3.**
4. **Freeze.** Then Codex authors sealed environments for confirmation.

**Constraints:**
- No timed run concurrently with another timed run (OURO-ACQ is sealed and not running).
- 12 workers; each run carries all its arms.

### EH2-A0 amendments and infrastructure status (2026-12-03, after Astra's second review; before any seed-2 or seed-3 run)
**Code:** `examples/eh2a_lib.py`, `examples/eh2a_run.py`, `tests/test_eh2a.py` (13 tests pass); capability
`eh.representation-selection-a0` (experimental).

**Amendments** (thresholds and readings above are unchanged):
- **Decoys.** The library gains 5 decoys: random scrambles declared on exactly the domain of each oracle pair. The 5
  generic random distractors stay. Compatibility alone can therefore not identify an oracle pair.
- **DISPATCH arm** (type-and-domain dispatcher). It picks the most specific candidate compatible with every
  acquisition task (declared domain plus round trips on visible cases; specificity = acceptance rate on generic
  integer lists). It never runs a reasoning task. Ties go to the lowest opaque id.
- **STRUCT-PORT and STRUCT-PORT+.** STRUCTURED-MACRO is a structured portfolio over the whole validated library, on
  the same deployment path as A0. Candidates inadmissible on a task cost nothing, and the rest share the time
  equally. STRUCT-PORT+ adds A0's amortised acquisition CPU to each task's budget (budget-matched).
- **Selector isolation.**
  - Candidates carry opaque ids (`c00`…).
  - Acquisition sees only stripped tasks (visible and held-back cases of *acquisition* tasks) and unlabelled inputs.
  - Names, families, environment identity and reference programs stay in `labels.json` and the task files.
- **Freeze before evaluation.** `selection.json` is written and hashed, and evaluation reads only that file.
- **Evaluation tasks whose behaviour equals an acquisition task's are dropped** (fixed probe inputs).
- **RANDOM** is a seeded random validated distractor or decoy until A1 candidates exist.

**Smoke test** (`results/eh2a0-smoke-2026-12-03/`; spent seed-1 tasks split in two; 3 s; probes 0.3 s and 1 s; an
infrastructure check, **not a result**):

| check | outcome |
|---|---|
| admissible candidates per environment | 10–13 of 19, so there is a real selection problem |
| A0 | adopted the oracle pair in all five environments and nothing in the null environment |
| DISPATCH | tied oracle with decoy in bits, poly, perm and grid (2 of 4 right by id order); ten-way tie in runs |
| oracle-assisted deployment | ORACLE = A0 wherever A0 adopted the oracle pair |

**Design ambiguities to settle before the registered run:**
1. **bits cannot supply 12 + 24 distinct tasks.** The sampler found 7 in 600k samples at seed 1. Either accept fewer
   bits tasks with the cap stated, or change the sampler *now*, before seeds 2 and 3 are generated.
2. **STRUCT-PORT is close to A0 in the smoke test** (runs 8 vs 10, grid 5 vs 6, others equal). Latent tasks are cheap,
   so a portfolio over about 12 admissible candidates still solves most of them. The reading "A0 > STRUCT-PORT in ≥ 4
   of 5" may fail on solve counts even if selection works, with the advantage showing only in time. The threshold
   stays as committed.
3. **Probes are wall-clock.** `decide` is deterministic for a given utility table, but the table depends on machine
   load, so selections are not bit-reproducible.
4. **Persistence.** Adopted pairs live in `selection.json`. Storing them in Genesis state as EX-0 `representation`
   capabilities is an engine change (state-hash check) and is deferred until after the development round.
5. **FIXED-BEST** uses pooled first-probe utility. In the smoke test it is simply the oracle pair of the environment
   with the largest gain (poly).
6. **Utility is validated on the acquisition tasks' own held-back cases** (never on seed 3).

### EH2-A pre-run amendments after Astra's repository audit of 2ad6af5 (2026-12-03; before seeds 2 and 3 exist)
The thresholds and primary readings above are **unchanged**. Everything below was tested only on spent seed-1
material and on the DEV part of the new pools.

**A. Task source (replaces the rejection sampler for EH2-A; `examples/eh2_pool.py`).**
- **Why:** rejection sampling found 7 bits tasks in 600k samples (16–17 for perm and grid). The registered round
  needs 12 + 24 per environment, and the old runner did not fail on a shortfall.
- **Pool:** every latent program the engine's own enumerator reaches in *complete* levels 1–4.
  - Built by level, never by a time budget. The run stops if a level is incomplete.
  - Count-built element pool, accelerated profile, observational equivalence on 12 fixed probe inputs.
  - A program is kept if it is list-valued, canonical on the probe, and non-trivial there (≥ 3 distinct raw outputs;
    output ≠ input on ≥ 6 of 12).
  - One program per raw behaviour, lowest level first. Nothing is hand-picked.
- **Pool sizes** (distinct behaviours): bits 129, perm 124, grid 186, runs 378, poly 5,196, null 10,821.
- **Partition:** each behaviour is DEV (¼) or REGISTERED (¾) by sha256 of its probe signature. Smoke tests draw only
  from DEV, and the registered round only from REGISTERED. The behaviours of the spent EH2-0 seed-1 tasks are excluded
  from registered draws.
- **Draws:** seeded, round robin over levels, without replacement. Evaluation excludes acquisition behaviours.
  Uniqueness is observational, on the probe inputs.
- **Fail closed:** fewer than 12 acquisition or 24 evaluation tasks in any environment stops the run. There is no
  underfilled verdict. `generation.json` records pool counts, exclusions, input rejections and counts per level.
- **Consequences of the changed task distribution** (stated before any registered outcome):
  - Low levels are scarce in bits, perm and grid, so their registered tasks will be mostly level 4. That is harder
    than EH2-0's tasks, and the oracle ceiling will be lower than EH2-0's 82/88.
  - Task grammar = solver grammar: tasks are exactly programs Genesis's enumerator can reach in the latent.

**B. Budget, accounting and baselines.**
- **One outer deadline** per answer covers compatibility checks, organism loading, conversion, search and fallback
  (`deploy`, `reason_raw`). Scoring on hidden cases is timed separately.
- **Residual overrun is reported, not hidden.** `Genesis.reason` itself overruns its allocation by up to about 0.9 s
  in the smoke test (engine-internal set-up; common to all arms; no engine change made).
- **CPU and wall time are recorded separately** for every probe and every answer. Acquisition cost is worker CPU plus
  validation CPU; wall time is listed beside it.
- **Latency:**
  - seconds to a *valid* answer
  - mean with failures counted at the budget
  - A0 against each arm on shared successes
  - wrong answers, counted separately
- **Lifecycle:** A0's CPU per task including acquisition, the amortisation horizon (the number of evaluation tasks),
  and break-even tasks against STRUCT-PORT.
- **FIXED-BEST** is now ranked under the deployment policy: a candidate scores its coded solve where it is admissible
  on the task, and raw search's solve elsewhere. Environments are weighted equally. The top 3 are refined at the
  second probe, and its probe cost is recorded.
- **CONV-BEST** also uses the second probe.
- **STRUCT-PORT** is first-fit in opaque-id order: equal shares of the time still left, with unused time flowing
  forward. **STRUCT-PORT-R** (reverse order) is a declared order check, never "best of both".
- **STRUCT-PORT+** remains an expanded-budget control: 30 % of its extra time still goes to raw search.
- **Validation:**
  - A candidate needs ≥ 20 accepted round trips among the 200 draws.
  - Draws, in-domain, accepted and out-of-domain counts are reported separately.
  - `dom_runs` and `dom_poly` are explicit predicates that call neither E nor D. Tests check they agree with the
    coders; the polynomial text now states the ±10⁴ bound.
- **Phases:** evaluation tasks are drawn only after `selection.json` is frozen. All probe rows are saved in
  `acquisition_probes.jsonl`, and the solved lists per candidate are in the selection file.
- **Wording:** A0 is selection *within supplied environment groups*. The runner knows the grouping and draws
  validation inputs from the same environment. Isolation is an algorithmic boundary (opaque ids, stripped tasks); it
  is not enforced.
- **Diagnostics never override the primary reading.** A failed solve-count criterion is not turned into a pass by
  latency.

**C. Run order (resolves the HANDOFF contradiction).** The design order stands: **A1 is built and smoke-tested on DEV
material before the shared seeds 2/3 round**, which then runs A0 and A1 arms together.

**D. A1 specification details settled before implementation** (the primitive list above is unchanged):
- **Parameters come from acquisition inputs and outputs only, and are recorded.**
  - Zero-fill or scatter length L = 1 + the largest index seen.
  - A dropped constant must be one value on all acquisition inputs.
  - A dropped index must equal the position.
  - `divmod_k` takes k ∈ 2..8.
  - An unseen input that violates a recorded condition is out of domain → raw search.
- **Domains are explicit predicates** composed from the primitives' conditions. They are never "E succeeded".
- **Enumeration:** breadth-first by depth 1..4, primitives in the table's order, forward before inverse. No time
  budget defines the space. Hard cap of 5,000 type-valid compositions per environment; the report says if it is hit.
- **De-duplication:** observational equivalence of E on 12 acquisition-side probe inputs. A candidate equivalent to a
  shallower one (including identity, by cancellation) is dropped and counted. **Effective depth** is the depth of
  the shallowest equivalent, and only effective depth ≥ 2 counts as construction.
- **Budget controller:** A0, A1-SEL0 and A1 get the same acquisition CPU per environment (A0's measured cost on the
  DEV smoke test, fixed before the registered round). Candidates beyond what the budget can probe at 0.5 s are cut in
  enumeration order, and the cut is reported.
- **Persistence:** a constructed candidate is stored as data (primitive names, parameters, order) and rebuilt from it.
- **Known risk (Astra):** the task grammar and the primitive grammar were designed by the same author, so A1 may
  reconstruct the benchmark's design. Only independently authored environments address this.

**Corrected smoke test** (`results/eh2a0-smoke2-2026-12-03/`; DEV part, 5 acquisition and 6 evaluation tasks per
environment, 3 s; **not a result**):
- The pipeline runs end to end, with no shortfall.
- A0 adopts the oracle pair in bits, runs, poly and grid. It adopts nothing in perm (utility below the margin at
  smoke budgets) and nothing in null.
- The largest overrun is 0.93 s.

### EH2-A: headroom, deadline enforcement and the A1 engine (2026-12-04; development data only; seeds 2 and 3 do not exist)
Astra's two issues before the shared round, and the A1 build. Nothing here is a result. No threshold changed and no
task was selected or removed.

**Oracle headroom at the registered budget** (`examples/eh2a_headroom.py`, `results/eh2a-headroom-2026-12-03/`;
DEV part of the pools, 20 tasks per environment drawn with seed 11, 10 s per task, one shuffled pool):

| environment | RAW | ORACLE (30/70 policy) | ORACLE-PURE |
|---|---|---|---|
| bits | 3 | 19 | 19 |
| runs | 0 | 19 | 20 |
| poly | 0 | 19 | 19 |
| perm | 4 | 11 | 19 |
| grid | 0 | 17 | 18 |
| null | 20 | 19 | 20 |

- Headroom is large in every non-null environment. The 1/6 on grid in the 3 s smoke test was a budget effect.
- **perm:** the protected 30 % raw share costs the oracle 8 of 19 tasks. Every representation arm pays this, so it
  compresses differences in perm. The policy stays as committed; this is recorded as a known limitation.
- **null:** the identity pair under the policy lost 1 task against RAW (19 vs 20), which is the whole allowance of
  the null criterion ("loses at most 1"). The criterion stays.

**Deadline enforcement** (no pinned engine file is touched):
- **Cause:** the engine builds its element-function pool once per process and operator set, and treats that as a
  substrate cost outside its own budget. It landed on whichever job ran first in a worker (about 0.9 s) and on every
  MACRO job, whose extra operators change the pool key (mean 0.5 s).
- **Fix:** `eh2a_lib.warm()` builds the pool before the clock starts, for every arm; MACRO warms again with its
  operators installed. The time is reported per row as `substrate_seconds`, never added to a budget.
- **Rule:** an answer later than 1.01 × its budget counts as no answer (`late`), in probes and in evaluation.
- **Measured:** largest overrun 0.024 s in the headroom run and 0.044 s over all 16 arms of the two smoke tests
  below; no late answer in any arm. Overruns no longer differ by arm or representation.

**A1 engine** (`examples/eh2a1_build.py`, `tests/test_eh2a1.py`, 9 tests; runner arms in `examples/eh2a_run.py`):
- A candidate is data: `[[primitive, direction, parameters], ...]`, depth 1..4. E applies the steps. D applies the
  step inverses in reverse order. The domain is the conjunction of the steps' explicit predicates.
- **Implementation choices not fixed by amendment D** (recorded before any registered run):
  - `fst` and `snd` used in the inverse direction attach the constant 1. Attaching the position is `enum`.
  - `swap` and `sortp` have no separate inverse direction (`swap` is its own inverse; `sortp` inverse is not an encoder).
  - Acquisition values are the inputs and outputs of all visible and held-back cases of the acquisition tasks.
  - **De-duplication is stricter than amendment D:** structural cancellation, then equal encodings on all
    acquisition values and on 100 independent unlabelled draws (out-of-domain pattern included), instead of 12 probes.
  - **RANDOM-A1** is a new arm: a seeded random validated constructed candidate. "A1 > RANDOM" is read against it,
    as totals over the five non-null environments. RANDOM (library distractor) stays for A0.
- **Tests of construction:** bits needs three primitives (`fst^-1, nz^-1, enum^-1`) and no shallower candidate
  matches; grid and perm encoders are found at depth 4; runs is depth 1 (primitive reuse); poly is unreachable;
  irreversible steps are refused; parameters come from acquisition values (an unseen index is out of domain); no
  identity, cancellation or duplicate survives; every candidate round-trips or rejects unseen and adversarial inputs;
  a candidate rebuilt from JSON validates; a constructed pair solves an unseen task through the deployment path.
- **Size:** 1,700 to 3,400 distinct candidates per environment (about 12 at depth 1, 60 at depth 2, 450 at depth 3,
  the rest at depth 4), built in 7 to 10 CPU s. The 5,000 cap is hit only on some input samples of runs.

**Open design problem: the matched-CPU controller makes the A1 criterion unreachable.**
- Amendment D gives A1 the acquisition CPU of A0 and cuts candidates in enumeration order. A0 probes about 13
  candidates. So A1 can probe only the first few depth-1 candidates and is the same arm as A1-SEL0.
- **Smoke test at the committed controller** (`results/eh2a1-smoke-2026-12-04/`; DEV part, 5 acquisition and 6
  evaluation tasks, 3 s; not a result): A1 probed 1 to 7 of 1,677 to 3,413 candidates and adopted nothing anywhere.
- **Exploratory diagnostic with 40 × the budget** (`results/eh2a1-smoke-x40-2026-12-04/`; same settings; DEV only;
  not a result). A1 probed 202 to 395 candidates per environment (all of depth 1 and 2, part of depth 3):

  | environment | A1 adopted (effective depth) | A1 / A1-SEL0 / A0 / ORACLE valid of 6 | A1 acquisition CPU s |
  |---|---|---|---|
  | bits | `fst^-1 then nz^-1(L=12) then enum^-1` (3; the oracle encoding) | 6 / 0 / 6 / 6 | 663 |
  | runs | `group then swap` (2); SEL0 adopted `group` | 1 / 3 / 3 / 3 | 484 |
  | poly | none | 0 / 0 / 5 / 5 | 643 |
  | perm | none (depth 4 not reached) | 0 / 0 / 0 / 2 | 469 |
  | grid | `enum then nz(L=16) then divmod^-1(k=8)` (3; not the oracle) | 0 / 0 / 1 / 1 | 577 |
  | null | none | 5 / 5 / 5 / 5 | 281 |

  - Construction plus selection can find a multi-primitive encoding when the budget reaches it (bits).
  - Selection among many near-equivalent candidates is noisy at 5 tasks: runs picked a worse variant than the single
    primitive, and grid adopted a candidate that solved nothing on evaluation tasks.
  - The cost is 10 to 20 times A0's acquisition, and depth 4 (grid, perm) would need about 10 times more again.
- **Options, to be decided before the freeze (not decided here):**
  1. Keep the controller. Then A1 = A1-SEL0 by construction and the criterion tests nothing.
  2. Give A1 and A1-SEL0 the same, larger, declared budget, and report A1 against A0 as an unequal-cost comparison
     with break-even.
  3. Add a cheaper first probe rung so more candidates are screened per CPU second.
  4. A search-free screen that orders candidates before probing. It should be designed by someone who did not
     author the environments.
- **Until this is decided, the shared protocol is not consistent and the registered round stays blocked.**
- **Registered budget file:** `--registered` now refuses to run without a committed `examples/eh2a_budget.json`.
