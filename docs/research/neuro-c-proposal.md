# NEURO-C: learned operand selection for COMPOSE (design; waits for MBX's NEURO-B)

**Status:** design only. Astra's NEURO-PARALLEL-1 directive, owner-approved, P1.
- Implementation starts when MBX's NEURO-B exposes intermediate-value representations and the shared feature registry.
- Training is offline (PyTorch allowed on Verda); the runtime is PyTorch-free. Development material only.
- What exists now: a ranker hook in `rei/compose1.py` (`RANKER`, default None: behavior unchanged, tested).

## 1. What CrossBeam does (Shi et al., ICLR 2022, §§3-4), and what REI takes from it

**CrossBeam:**
- **Bottom-up loop:** for each operation, the model proposes K argument lists from the explored set S. They are
  executed, new values are kept, and the loop stops on the target.
- **Argument selection:** autoregressive, one position at a time. A pointer softmax over h_t · E_Si picks the value,
  with type-infeasible values masked and the chosen embedding fed forward.
  - Value embeddings: E_Si = value embedding + size embedding.
  - Context: max-pooled S together with the I/O encoding (property signatures in the string domain), passed through a
    per-operation MLP.
- **Settings:** training uses beam K = 10, on-policy (its own search traces, with ground-truth trace steps forced into
  S). Evaluation uses UniqueRandomizer, K = λ = 10, at most λ·K = 100 samples per operation per round. Deterministic
  beam stalls on semantically redundant candidates; sampling overtakes later.
- **Result:** about 20× fewer candidates than BUSTLE at equal solves.

**What REI takes:**
- the factorization P(a, b | o, x, y) = P(a | o, x, y) · P(b | a, o, x, y), with pointer scores over the pool's values;
- type masking;
- K = 10, λ = 10, at most 100 samples per operator round;
- deterministic top-k (beam) and a seeded exploratory mode (UniqueRandomizer over a fixed seed);
- on-policy traces.

**What REI does not take:** the neural model replacing exact search. COMPOSE's exact constraints stay first (§2).

## 2. Integration with COMPOSE: exact first, the model only ranks the remainder

The order inside the COMPOSE stage, per candidate branch A and per combinator:
1. **Exact inverse constraints, unchanged and never replaced:**
   - additive and subtractive complements;
   - exact multiplicative complements;
   - partial-constraint max / min and zero-product (COMPOSE-1b);
   - concat prefix / suffix splits;
   - certified witnesses on misses.
2. **Remainder:** combinators whose inverse is insufficient. Examples: non-injective bodies (mod, max with no forced
   position), bodies outside the invertible set, and pairs where neither branch is a complement. Today this is bounded
   pairing (the PAIR_K smallest length-matched entries).
   - NEURO-C replaces *only the ordering and selection* of these pairs: the K best (a, b, o) by the model, bounded at
     100 proposals per operator round.
   - Each proposal is verified by the kernel, like every other candidate.
3. **Bounded proposals alongside the general solver:** the stage keeps its share. The model never extends the
   allowance.

**Charging:**
- every pointer score computed charges one `retrieval` unit (implementation-independent: |pool| per step);
- every proposal verified charges `generated` plus metered kernel executions.
- The runtime is pure Python dot products over d ≤ 64; no PyTorch at runtime.

## 3. Model

- **Inputs per pool value** (from MBX's shared feature registry, NEURO-B; until then the fallback features below):
  - behavioral signature of its outputs on the visible inputs;
  - kind and fine kind;
  - cost (size);
  - root operator;
  - dependencies (library or memory calls).
- **Task context:** the task's I/O features from the same registry, plus the combinator o and its body.
- **Pairwise features for P(b | a, o, x, y):**
  - per-case length agreement;
  - element relations between a, b and y (fraction of positions where y = f(a, b) is possible for o's body;
    a_i ≤ y_i, a_i ≥ y_i, a_i = y_i);
  - shared dependencies.
- **Form:** small MLPs giving query vectors, with pointer scores as dot products with value embeddings and type
  masking.
- **Fallback features** (no NEURO-B): length-vector match, element-relation fractions, monotonicity, size, root
  operator.

## 4. Training (offline, Verda; PyTorch allowed)

- **On-policy traces:** COMPOSE stage runs on development tasks and trajectories.
  - Positives: verified (a, b, o) fits, from pairing, partial lookup, and decompositions of REI's other solved programs
    into o(a, b) with a and b in the pool.
  - Negatives: proposals that failed.
  - Ground-truth pairs are forced into the pool, as CrossBeam does.
- **Data volume:** natural positives are few (tens per trajectory). Synthetic composition tasks from DREAM-1's
  generator are the planned main source. That needs coordination; held-out families are kept for evaluation.
- **Loss:** NLL of ground-truth argument pairs.
- **Export:** weights as a small JSON or NPZ with fixed rounding, loaded by the PyTorch-free runtime. Runtime scores
  are exactly reproducible (deterministic ordering, ties broken by canonical dump).

## 5. Measurement (when built)

- **COMPOSE remainder only:**
  - solves found by NEURO-C proposals, against bounded pairing at the same proposal count;
  - wrong fits;
  - charged units;
  - proposals per solve.
- Then through cross1, as part of the stack, and a COMPOSE Stage-B-style trajectory comparison if the static screen
  shows gains.

## 6. Dependencies

- **MBX NEURO-B:** intermediate-value representations and the feature registry. Start condition.
- **DREAM-1:** synthetic composition tasks for training.
- **Native:** the runtime is Python until parity is needed.
