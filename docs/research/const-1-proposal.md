# CONST-1: compact constants by inference instead of enumeration (design and development preregistration)

**Status:** design and development prototype. The dev-screen rule in §6 was frozen on 2026-12-20, before any screen
result existed (the only runs before freezing were a 15-task mechanics smoke and the switch-off identity check, §7).
Development material only (`D:\automata-eval\ab1\dev9\io`). No change to the living lineage, no confirmatory run, the
18 sealed families untouched. Approved by Astra as P0 in LANG-2c (kernel caps and constant encoding). It is measured
separately from COMPOSE-1 (`compose-1-proposal.md`) and from CAP-1 (raised caps, native session).

## 1. Problem

REI's kernel has no literals. A constant is a tree over the digit operators `d_k0..d_k9`; this is `rei/deduce.py:K`, and
REI-best's enumerators compose the same operators. Costs:

| constant | nodes | depth |
|---|---|---|
| 0..9 | 2 | 2 |
| 10 | 5 | 3 |
| 25, 37, 99 | 11 | 5 |
| 100 | 11 | 4 |
| 250 | 17 | 6 |
| 999 | 20 | 7 |

- **Caps.** Programs are capped at MAX_NODES 48 and MAX_DEPTH 9. CLASSIFY-V found 8 of the expressible F concepts over
  these caps, inflated by digit-built constants.
- **Fuel.** Inside an `h_map` / `h_filter` body the digit tree is evaluated again for every element, against 256
  evaluation steps per execute. For example, `h_map(add(x, 250))` over 9 elements costs 9 × 19 steps.
- **Context (CAP-1A, main 321373e):** relaxing the execution caps adds only 2 of 37 CLASSIFY-V witnesses. So A's expected
  value is construction (shorter hypotheses, fuel per element, DL ordering), not cap relief. CONST-1 is measured on what
  REI finds, not on what fits.
- **Search.** Enumerators reach a constant above 9 only as a composite, several levels deep. deduce reads constants from
  the data (`consts`: y − x, x − y, y, exact y / x in [-100, 200]), but only in one-constant bodies, plus a second
  constant from a small fixed set.

## 2. Mechanisms (independent switches; `rei/const1.py`)

| switch | mechanism | where it acts |
|---|---|---|
| **S** | **CONST stage.** A short REI-side stage before REI's plan (share `SHARE` = 0.05 of the allowance; unused time passes on). It instantiates small parameterized skeletons after at most one of deduce's structural steps (`deduce.STRUCT`, including offered library entries) and verifies every instantiation on all visible cases with the kernel. Skeletons: map bodies (x + k, k·x, k − x, x mod k, x // k, min(x, k), max(x, k), a·x + b, (x + a) mod b); filter predicates (x > k, x < k, x mod a ≠ 0, x mod a = r); structural (take / drop / snoc / cons k); scalar outputs AGG(x) ⊕ k, AGG ∈ {sum, length, max, min, head, last}. With A, B and C off it fills holes by generate-and-test over deduce's fixed set {0..10, 20, 25, 50, 100}. This is the stage control, separating the stage's own effect from A, B and C. | new stage |
| **A** | **Compact bounded literals.** An integer with \|n\| ≤ `LIT_BOUND` = 1000 is one zero-arity kernel node `c_<n>` (`c_n<n>` if negative). It counts once against the caps and costs one evaluation step. Its representation complexity is charged separately in the description length DL = nodes + λ·bits(n), λ = 0.5, which orders hypotheses (a penalty for large constants). Larger constants stay digit-built: there is no unbounded literal vocabulary. | deduce's `K()` and the CONST stage |
| **B** | **Data-derived constants.** The stage's hole domain is generated deterministically from the visible cases only, ordered by support (number of cases), then magnitude, then value: y − x, x − y, x + y, exact y / x, output and input values, lengths and length differences, repeated output differences, first / last output elements, y − AGG(x) and y / AGG(x). Capped at `DOMAIN_CAP` = 24 values, with the fixed set as filler. | CONST stage |
| **C** | **Constraint-based parameter induction.** Each skeleton with holes is solved from the visible cases, and only the solutions are instantiated and verified. Rules: x + k: k = y − x, constant over all pairs; a·x + b from two points, checked on all; x mod k: k divides gcd\|x − y\| and k > max y; (x + a) mod b: b divides every difference of (y − x), b > max y, a = (y − x) mod b; x // k: intersection of the per-pair intervals k·y ≤ x < k·(y + 1); thresholds: the kept / dropped interval, round values preferred; residues: kept residues constant, dropped ones different; take / drop / snoc / cons from lengths and ends. A skeleton without a rule falls back to the domain. | CONST stage |

**Integration (scoped patches, all undone on exit; with every switch off nothing is patched):**
- **S** wraps `Rei._solve`. The stage runs first, inside the same allowance. When it finds nothing, REI's unchanged
  plan runs on the remaining allowance, with its shares applied to what remains.
- **A** patches `deduce.K` (literal rendering), `deduce.deduce` (literal operators exist only while deduce runs),
  `solver._fits` (it installs the literals a program contains while checking it) and `Rei.learn`.
  - Literal operators are never in the operator table while an enumerator runs, so no enumerator's branching changes.
  - A learned program is stored in expanded (digit) form when that form fits the caps on the visible cases.
    Otherwise it is not stored (counted as `learn_skipped`). A persistent literal registry would need native parity
    (§8).
- **Accounting** (charged through `rei/work.py`'s meter; no new counter, so with the switches off the counter set is
  unchanged):
  - every constructed hypothesis charges `generated`;
  - every kernel execution charges `executions` + `visits_logical` (the patched kernel);
  - every constraint derivation charges `visits_logical`, one per element pair it reads;
  - every clock read charges `structural`, as a solver clock read.
  - The strict per-solve allowance and the acceptance guard apply unchanged.

## 3. What each mechanism should change, and how it is measured

- **Expanded vs compact size.** For every fitting program in every arm: nodes and depth as written, compact
  (constant subtrees → one literal) and expanded (literals → digits). Also the share of programs whose expanded form
  exceeds the caps (`const1.sizes`).
- **Execution cost.** `visits_logical` and `executions` per solve (logical counters), and units-to-solve on commonly
  solved tasks.
- **Search branching.**
  - Hypotheses generated and verified per stage run: C should cut them by orders of magnitude against generate-and-test.
  - Derivations per run.
  - Literal operators never enter an enumerator's table, so enumerator branching is unchanged by construction.
- **Generalization and overfitting.**
  - Hidden validity of every visible fit, and wrong visible fits (visible-fit, hidden-wrong) per arm.
  - For the const1 route: the hidden-valid rate and the parameters chosen.
  - Interval solutions (thresholds) are the overfitting risk, so they are reported separately.

## 4. Guards

- **Bounded vocabulary:** \|n\| ≤ 1000 for literals and \|n\| ≤ 10⁶ for any proposed constant. No literal enters any
  enumerator.
- **Occam:** hypotheses are verified in DL order within a chain, and chains in deduce's order. The first verified one
  is returned.
- **Verification:** every candidate is checked on all visible cases with the kernel. Nothing derived from hidden cases
  or reference material is ever used.
- **Storage:** expanded or skipped, never a program that cannot execute later.

## 5. Arms (development static screen, Stage A; `experiments/CONST-COMPOSE-1/screen.py`)

All arms share one fixed pre-task state:
- a new REI: checkpoint-14 fork, preloaded memory corpus, empty library and store, CTX local/session/none;
- each task in its own `exam()`;
- the same work allowance (10 reference seconds), on the Python reference backend;
- accounting as recorded per run (v6 at freeze; v7 if merged before launch, with every arm on the same version).

| arm | switches | role |
|---|---|---|
| B0 | none | incumbent |
| B1 | none, DECOMPOSE schedule (S0: 0.1 / 0.2 (0.2); macfac 0.1, conceptgraph 0.1, decompose-v1 0.8) | strongest fixed schedule |
| OFF | modules entered, every switch off | identity check |
| K-A | A | literals in REI's own rendering, no stage |
| K-S | S | stage control |
| K-SA, K-SB, K-SC | S + one mechanism | one contrast each, against K-S |
| K-SABC | S + A + B + C | combined |
| B1+K-SABC | combined on the DECOMPOSE schedule | interaction (reported) |

## 6. Preregistered gates (frozen 2026-12-20)

Material: all 592 development tasks (S0A-S3B, every level), 10 s allowance. Definitions:
- H = hidden-valid solves;
- WF = visible-fit, hidden-wrong programs;
- *net* = gains − losses, per task, against the comparator;
- *stream* = S0..S3 (A and B sessions pooled).

**I. Integrity (all must hold; any failure voids the screen):**
1. OFF is byte-identical to B0 in separate processes on every task: route, fit, hidden validity, program hash,
   per-solve record (units, allowance, accepted, exhausted, overshoot) and logical counters. Real time is excluded.
2. The state fingerprint before and after every exam task is equal, in every arm.
3. Overshoot is bounded by one charge event or enumeration batch, as in B0. Arm max ≤ max(2 × B0 max, B0 max + 10⁹
   units).
4. Determinism: K-SABC re-run in a fresh process on every 4th task gives identical rows.

**II. Per mechanism (each its own verdict):**

| mechanism | contrast | pass |
|---|---|---|
| S (stage) | K-S vs B0 | reported only (control); a loss here is the stage's cost, charged to every K-S* arm alike |
| A | K-SA vs K-S, and K-A vs B0 | no regression (losses ≤ max(1, 5 % of the comparator's H); WF delta ≤ +2) **and** either net ≥ +2 in one contrast, or median units-to-solve on tasks both solve, where the arm's program contains a constant ≥ 10, falls by ≥ 10 % |
| B | K-SB vs K-S | net ≥ +2 and no regression |
| C | K-SC vs K-S | net ≥ +2 and no regression. Also reported: median hypotheses per stage run against K-S (the branching claim), with no gate |
| combined | K-SABC vs max(H(B0), H(B1)) | H − max ≥ +3; positive in ≥ 2 of 4 streams; no stream negative by more than 1; WF delta vs B0 ≤ +2; losses vs B0 ≤ max(1, 5 %) |

**III. Verdicts.**
- *Pass* means the mechanism goes to Stage B: CTX trajectories on development streams, LANG-2b §5.2's rules,
  including downstream reuse ≥ 4 in ≥ 2 families before any acquisition claim.
- *Fail* is reported with its table.
- *Inconclusive* is any integrity failure, or fewer than 500 of the 592 tasks completed in every arm.

**IV. Reported regardless:** every arm's table by stream and level; size distributions (compact vs expanded); the
programs over the caps; learn_skipped; stage statistics; and the B1 + K-SABC interaction.

## 7. Prototype status and smoke (2026-12-20)

- `rei/const1.py`: switches S, A, B, C. Unit checks on synthetic tasks:
  - C solves 3x + 5-style affine, (x + a) mod b, large offsets, thresholds, take 7 and sum + 100 with **1 hypothesis**
    per task;
  - generate-and-test over B's domain needs 200-2,300 hypotheses, and over the fixed set it fails on constants
    outside the set;
  - A shrinks the found programs from 12-21 nodes to 3-7.
- Smoke and identity results: `experiments/CONST-COMPOSE-1/SMOKE.md`.

## 8. Open items and follow-ups

- **Native parity.** Literal operators are zero-arity Python operators. The native kernel falls back to Python on
  unknown operators (status 2) if it does, and that must be verified before a native timed run. A persistent literal
  registry (store compact programs) needs native support and a rates bump. Both go via the main session.
- **CAP-1 interaction:** A reduces node, depth and fuel pressure; CAP-1 raises the caps. Measure them separately
  first, then together.
- **Pre-existing accounting gap (not introduced here):** deduce's fit checks call `ca2_diag.fits`, whose `execute`
  binding lives in an `engine/examples` module that `work_mode` does not patch. Those executions are uncharged in
  every arm alike. Reported to the main session.
