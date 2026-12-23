# COMPOSE-1b preregistration: partial-constraint complement lookup (frozen)

**Status: FROZEN 2026-12-20**, after Astra's approval with corrections (§9), before any COMPOSE-1b implementation or
test. Changes after any result are recorded as deviations. Development-screening status: the primary is spent F, run by
the custodian, with aggregate results only. Fresh sealed material is reserved for later confirmation. The 18 sealed
families stay untouched, and nothing changes the living lineage.

## 1. Why, and what is post hoc

- COMPOSE-1 (P-S) failed its Stage A mechanism gate: +2 against B1, gate +3.
- Two findings from the same run motivate COMPOSE-1b, and both are **post hoc on the 592 development tasks**:
  - The certified-witness switch passed its own gate (+3).
  - The reported-only pairing ablation (P-pair) was the best arm (+8 over P-S, WF 0). All 7 of its pairing solves are
    element-wise max / min of two branches. Complement lookup cannot invert max / min, because positions where the
    first branch already equals the target leave the second branch unconstrained there.
- **Consequence:** the 592 development tasks **cannot** confirm COMPOSE-1b. The primary test runs on material not used
  in COMPOSE-1's design or screen (§4).

## 2. Mechanism (one change against P-S + witness)

Partial-constraint lookup for non-injective element-wise bodies, in place of pairing. For a candidate first branch A
and target y, the second branch's outputs are constrained per position:

| body f(a, b) | forced position | free position (constraint on b_i) | A rejected if |
|---|---|---|---|
| max | a_i < y_i: b_i = y_i | a_i = y_i: b_i ≤ y_i | some a_i > y_i |
| min | a_i > y_i: b_i = y_i | a_i = y_i: b_i ≥ y_i | some a_i < y_i |
| a · b | a_i ≠ 0: b_i = y_i / a_i, exact integer division required | a_i = 0 and y_i = 0: any b_i | a_i ≠ 0 with y_i / a_i inexact, or a_i = 0 with y_i ≠ 0 |

For multiplication the forced / free split depends on whether a_i = 0, not on whether a_i = y_i (correction 1).

**Retrieval:**
- An inverted index over the pool's length-matched list entries maps (case, position, value) to entries.
- For each A, the posting lists of its forced positions are intersected, rarest first.
- Each survivor is checked on the free positions' constraints, and the program is then verified on all visible cases.
- **No forced position (correction 2).** Skipping B is legitimate only when A itself is already an admissible solution.
  - For max and min, no forced position means a_i = y_i everywhere, so A alone reproduces y. For multiplication, it means
    every a_i = 0 and every y_i = 0, so again A = y.
  - In both cases the rule is: verify A itself as the program (route `partial-self`), and do not enumerate B.
  - The draft's reason ("every B would fit") was wrong. With A = [3, 5] and target [3, 5], B = [8, 2] gives
    max(A, B) = [8, 5]: B violates b_i ≤ y_i, so free positions still constrain B.
- **Cost (correction 3).**
  - Posting entries read, constraint comparisons and index insertions are each charged `witness_ops`; verifications are
    metered kernel executions.
  - Worst case: a posting list can hold the whole length-matched pool (for example a value every entry shares), so
    lookup plus verification over all A can approach |pool|² comparisons. The draft's "never quadratic" claim is
    withdrawn.
  - The design relies on forced positions being selective; that is measured, not assumed (§6).

**Representation and storage:**
- Base language, as COMPOSE-1's default: `e_mapi(f[X := d_tail(flatten(X))], zip(A, B))`, with f ∈ {`d_max`, `d_min`,
  `d_product`} over the row. Storable by REI's own stages.

**Everything else as P-S + witness:** stage first, share 0.10, forward pool 0.5 of it, concat and invertible
complements, certified witnesses on misses, learned concepts in the pool.

**Body synthesis:** none in this arm. LANG-2b's `induce.synthesize` stays out of COMPOSE-1b, so the effect of
partial-constraint lookup is measured alone.

## 3. Arms (same fixed-state static protocol as COMPOSE-1 Stage A; accounting v7; backend fixed at launch, the same for all arms)

| arm | what | role |
|---|---|---|
| B0 | incumbent | baseline |
| B1 | DECOMPOSE schedule | strongest fixed schedule |
| OFF | modules entered, switches off | identity |
| P-SW | P-S + witness (Stage A's passing switch) | COMPOSE-1 as it stands |
| **P-1b** | P-SW + partial-constraint lookup (max, min, · with zeros) | **the mechanism** |
| P-SWP | P-SW + bounded pairing (PAIR_K 12) | reference: does the principled lookup match the post-hoc pairing? |
| B1+P-1b | P-1b on DECOMPOSE | interaction, reported |

## 4. Material

- **Primary: spent CTX-1b F** (F0-F7, every task), static, custodian-run, counts only.
  - F was never used in COMPOSE-1's design or screen; the screen used development material only.
  - F is independently authored and harder than development (CPS-FULL).
- **Secondary, reported only:** the 592 development tasks of COMPOSE-1 Stage A. This replicates on the tasks that
  motivated the design, so it is biased and is never gated.
- If Astra prefers, the primary can instead use a share of a fresh sealed pool (decision §8.1); F is the default.

## 5. Gates (to be frozen on approval; definitions as COMPOSE-1 §6: H, WF, net, per-task contrasts)

**I. Integrity** (as COMPOSE-1 §6.I, on both materials):
- OFF ≡ B0 byte-identical;
- exam fingerprints unchanged;
- overshoot within bound;
- determinism replicate of P-1b on every 4th task;
- completion ≥ 85 % of tasks in every arm.

**II. Primary (F):**

| claim | contrast | pass |
|---|---|---|
| mechanism | P-1b vs max(H(B0), H(B1)) | H − max ≥ +3; positive in ≥ 3 of the F families; no family negative by more than 1; WF delta vs B0 ≤ +2; losses vs B0 ≤ max(1, 5 % of H(B0)) |
| partial lookup adds | P-1b vs P-SW | net ≥ +2, no regression (losses ≤ max(1, 5 %), WF delta ≤ +2) |
| principled vs post hoc (**descriptive only**) | P-1b vs P-SWP | reported: H difference, median charged units on tasks both solve. No superiority claim is intended, so this is not a gate. If P-SWP substantially beats P-1b, that is recorded, and only a separately preregistered successor may pursue it |
| memory guard (**binding**) | P-1b vs B0, tracemalloc subsample | median peak ≤ 2 × B0's |

**III. Verdicts:**
- **Pass** requires every binding gate: I (integrity), II mechanism, II partial lookup adds, and II memory guard.
  - It sends COMPOSE-1b to Stage B (CTX trajectories, LANG-2b §5.2's rules, downstream reuse before any acquisition
    claim).
  - P-SWP never advances automatically (§8.2).
- **Fail**, or **inconclusive** (an integrity failure, or completion below 85 %).

**IV. Reported regardless:** per-family tables; routes and the `how` of each COMPOSE solve (forward, prefix, suffix,
complement, partial, witness); posting-list sizes and survivors per run; dev secondary table; B1 + P-1b.

## 6. Measurements

- Solves and losses; wrong fits; units-to-solve.
- Partial-lookup statistics (correction 3):
  - forced positions per A;
  - posting-list cardinalities (the rarest list per A, and the total entries read);
  - candidate survivors after intersection;
  - actual constraint comparisons;
  - verifications per solve;
  - observed work against the worst-case bound (length-matched pool size squared), per solve;
  - peak RSS (process high-water mark, `resource.getrusage` on Linux; recorded only) beside the tracemalloc peak.
- Memory (pool, index); program sizes; storability (base-language form, CTX store acceptance in Stage B).

## 7. Implementation rules

- A new switch on `rei/compose1.py` (`partial`), default off. With it off, REI and COMPOSE-1 are byte-identical
  (OFF ≡ B0; P-SW unchanged).
- Charged through `rei/work.py`'s meter. Deterministic.
- No new primitive, no family template, nothing derived from reference material.
- Native parity is not required for a Python-backend screen.
  - For a native2 run, the native session confirms the stage's Python fallback first, as for CONST-1.

## 8. Decisions (Astra, 2026-12-20)

1. **Primary material:** spent F, all eight families, custodian-run, aggregate results only, development-screening
   status. The 592 development tasks are secondary. Fresh sealed material is reserved for later confirmation.
2. **P-SWP** stays an ablation and never advances automatically. If it substantially beats P-1b, that is recorded, and
   a separately preregistered successor is allowed.

## 9. Corrections applied before the freeze (Astra)

1. The multiplication constraint (§2 table).
2. The no-forced-position rule and its justification (§2).
3. Worst-case complexity, plus the work and memory records (§2, §6).
4. The memory guard is binding; P-SWP is descriptive; the pass verdict lists every binding gate (§5).
