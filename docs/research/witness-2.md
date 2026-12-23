# WITNESS-2: reusable witness functions for REI's deduction (design, core implementation, measurement plan)

2026-12-20. This is part of Astra's CROSS-1 directive (owner-approved), assigned to the deduction/SM owner. Label:
development. Code: `rei/witness.py` (registry), `rei/witness_deduce.py` (deduce adapter, scoped, default off),
`tests/test_witness.py`. `rei/deduce.py` is not modified.

## 1. Basis (Polozov and Gulwani, FlashMeta, OOPSLA 2015, section 5.2)

Read from the paper's PDF:
- **Witness function** (Definition 10): for an operator F(N_1..N_k), ω_j deduces a necessary specification on N_j from a
  specification on F. That is, if F(...) satisfies ϕ, then N_j satisfies ω_j(ϕ).
- **Precise** (Definition 11): the deduced specification is also sufficient, for some choice of the other parameters.
- **Conditional** (Definition 12): ω_j(ϕ | N_t = v_t) assumes that other, prerequisite parameters have fixed values.
  Dependent parameters (Concat's prefix and suffix) are handled by Skolemization: deduce one parameter's alternatives,
  fix each value, and apply the conditional witness to the other.
- Generic witnesses for Pair, Kth, Map, Filter and FilterInt are domain-independent. FlashMeta states that there is no
  domain-independent witness for Map's list argument.
- With imprecise witnesses, the constructed program set must be filtered for validity (Theorem 4).

## 2. Outcomes (REI's contract)

| outcome | meaning | may prune? |
|---|---|---|
| EXACT | one precise sub-specification | no (it is a reduction) |
| CONSTRAINED | a finite list of precise alternatives (a disjunctive specification), exhaustive within a bound | no |
| AMBIGUOUS | only a necessary condition (imprecise, or the alternatives exceed the bound); candidates are verified on full outputs | no |
| IMPOSSIBLE | a sound proof that no program with this operator at the root (and the conditioned values) satisfies the specification | **yes, the only one** |
| UNSUPPORTED | no witness, or values the witness cannot reason about | no |

A witness returns IMPOSSIBLE only when its reasoning is exhaustive. Examples:
- a length difference for map;
- an output that is not a subsequence, for filter;
- an exhaustive enumeration of value labelings, for filter.

Where a hidden component could explain the data, the witness says AMBIGUOUS. For example, a general `e_scan2` has a
hidden second register, so non-functional rows are not a proof (`w_scan_hidden`). Only the observed-state form, with
the second register unused, can prove impossibility (`w_scan_state`).

## 3. Registered witnesses

| operator (parameter) | witness | outcomes |
|---|---|---|
| map `h_map(f, L)` (f given L) | rows element → output element | EXACT; IMPOSSIBLE on length difference or one element → two outputs |
| filter `h_filter(p, L)` (p given L) | alignment graph + value tie + exhaustive labeling (section 4) | EXACT / CONSTRAINED / AMBIGUOUS / IMPOSSIBLE |
| indexed filter `e_filteri(p, L)` | alignment graph over rows [i, x] | EXACT (unique alignment) / AMBIGUOUS (open positions) / IMPOSSIBLE |
| window `e_mapw(f, L)` | rows [left, x, right] (e_mapw's edge padding) → output | EXACT / IMPOSSIBLE |
| concat (A) | disjunction of prefixes | CONSTRAINED |
| concat (B given A) | the remaining suffix (FlashMeta's conditional Concat witness) | EXACT / IMPOSSIBLE |
| zip (A), zip (B) | the j-th components (Pair's witness lifted to lists; a prefix constraint, since zip truncates) | EXACT / IMPOSSIBLE |
| pairwise combination f(a_i, b_i) given A, B | rows over the zipped prefix | EXACT / IMPOSSIBLE |
| combination over adjacent pairs | rows (x_i, x_{i+1}) → y_i | EXACT / IMPOSSIBLE |
| scan with observable states (second register unused) | rows (previous output or 0, x) → output | EXACT / IMPOSSIBLE |
| scan with a hidden register | length only | AMBIGUOUS / IMPOSSIBLE (length) |
| take / drop (constant k) | exact k, or the admissible range | EXACT / CONSTRAINED / IMPOSSIBLE |
| tail, init, reverse, every-other | the step reproduces every output, or not | EXACT / IMPOSSIBLE |

**Type-generic.** Witnesses use only list structure and element equality, through `witness.key()` (the kernel's
canonical serialization), never arithmetic. Integers, characters, tokens and events therefore share them; the tests
include a string filter. `key()` is the one adapter point for LANG-STR's `rei/seqtypes.py` (not yet landed).

**Reuse.**
- The rows specifications are exactly LANG-2b's `synthesize` interface (the I1 and SM hypotheses build the same rows).
- The conditional concat witness is COMPOSE-1's two-branch idea, applied with deduce's structural steps as the branch
  vocabulary.
- The engine's certified witnesses (`engine/exnihilo/witnesses.py`: inverse, decompose and one-sided forms for
  first-order operators, used by Genesis's backward search) stay as they are. WITNESS-2 covers the higher-order and
  structural operators those do not reach. A shared registry interface is left for when Genesis's backward search is
  ported.

## 4. The alignment fix (deduce's greedy `subseq_labels`)

`deduce.subseq_labels` aligns an output as a subsequence greedily, always matching the first occurrence. When an earlier
equal element should be dropped (any filter that depends on position), it produces wrong labels, and the predicate
search then fails.

`witness.alignment(x, y)` builds the bounded DP graph:
- D(i, j) = D(i−1, j) ∨ (x_i = y_j ∧ D(i−1, j−1));
- a backward table B over suffixes;
- forward/backward reachability gives each position of x a label: keep-mandatory, drop-mandatory, or both-possible.

It is tested against brute-force enumeration of all alignments on 400 random cases. Joint dependencies are kept:
- **filter on the element:** every occurrence of a value must get the same label (the value tie). Forced labels
  propagate across positions and cases; a value forced both ways is IMPOSSIBLE; free values are enumerated
  exhaustively (at most 12 free values) and each assignment is verified on the full outputs.
- **indexed filter:** positions are distinct rows, so forced positions become exact rows. Open positions stay open
  (AMBIGUOUS), and candidates are verified on the full outputs.

Soundness of filter's IMPOSSIBLE is tested against brute force (300 random cases).

## 5. The deduce adapter (`witness_deduce.installed()`)

The adapter replaces deduce's core step, scoped:
- **map:** as before, plus a sound skip.
- **filter:** alignment graph and value tie instead of greedy labels; IMPOSSIBLE skips the predicate scan.
- **index filter:** new; predicates read on the index.
- **filter-map:** deduce's own scan, unchanged.
- **slicing:** new; the exact constant k for take/drop, where deduce's structural steps stop at 6 and 3.
- **concat of two structural steps:** new; the conditional witness.

Every kernel execution is charged through `rei.deduce.execute`; witness bookkeeping charges `visits_logical` per element
read.

Real-time checks (not work-mode measurements):
- tasks that deduce alone misses within 3 s, which the adapter solves in milliseconds: `x[:9]`, `x[2:]`,
  `x[1:] + reverse(x)`, and `x[::3]`, the last as an index filter;
- value filters and maps: unchanged.

## 6. Measurement plan (reading rule fixed before any run; development)

**Verda:** `experiments/SM-1/verda_w2.sh`. Arms on the SM dev set (55 tasks) and on the 592-task integer-list dev
screen:
- B1 (the new default, statically);
- B1+W2;
- B1+M2r (SM-1's Stage B arm);
- B1+M2r+W2.

**Reading rule:** WITNESS-2 is carried into the next stage (the shared development benchmark from ext3-bench, then
blind material) if all of the following hold:
1. on the 592: B1+W2 − B1 ≥ +3 hidden-valid, with no more than 2 tasks lost against B1, wrong fits ≤ B1's + 1, and
   median work ≤ 1.05 × B1's;
2. B1+M2r+W2 ≥ B1+M2r on both sets.

Otherwise it is recorded as a negative at this reach, and the witness registry stays a library.

Outcome counts per witness (`witness_stats` per row) are reported: how often IMPOSSIBLE prunes, and how often filter
was CONSTRAINED or AMBIGUOUS.

## 7. Still open

- Witness-driven chain search: deduce's structural chain still enumerates steps forward. The registry's conditional
  witnesses could drive it top-down. This is the next step if section 6 shows headroom.
- Genesis backward search: one interface for both witness families.
- `seqtypes.py` adapter, when LANG-STR lands it.
