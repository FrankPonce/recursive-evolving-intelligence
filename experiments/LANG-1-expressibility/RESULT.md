# LANG-1 result: 39 of 60 concepts acquired. The rest are mostly *search* failures inside concept learning; 2 are outside the language

Run 2026-12-18 under `PLAN.md` (commit `f6a01e7`), once, 0 errors. Development families G0, J0-J2, K0-K2, M0-M2.
- Per-concept flags: `results/flags.json`.
- The concept sources and found programs stay outside the repository (`D:/automata-eval/ab1/lang1/`).

## Classification of the 60 concepts

| class | count | meaning |
|---|---|---|
| **acquired** (in her library after L2, exact on 50 random inputs) | **39** | |
| **reachable, not acquired** (found alone in 10 s) | **4** | an extraction/induction failure: she finds it, her abstraction step does not keep it |
| **reachable with more search** (found alone only at 120 s) | **6** | a search budget failure |
| **not found in 120 s, but expressible** (hand-classified) | **9** | beyond practical search, see below |
| **outside the language** (hand-classified) | **2** | |

**The 9 expressible but unfound:**

| kind of concept | count | expressible as |
|---|---|---|
| piecewise / conditional element maps (clamping, a Collatz step, doubling above a threshold) | 4 | `h_map` + `d_ifn` with comparison and constant |
| "greater than its predecessor" | 2 | `e_filterw` |
| a compound element body (x − x // 10 after a threshold filter) | 1 | |
| two-branch concepts with a shared intermediate (half and its mirror; first element plus a parity-change filter) | 2 | |

**The 2 outside the language:** "subtract the list's minimum from elements above it" and "keep elements above the
mean". A map or filter body cannot refer to a statistic of the whole list. The missing capability is a lexical
binding, or context-dependent predicates, as the advisor anticipated.

**Consistency with ORACLE-1.** Families where all 6 concepts were acquired (G0, J1) have their L3 tasks fully covered.
Families with 1-4 of 6 have almost none, because an L3 task needs all 3-4 of its concepts. In G0 and J1, the true
concepts (D) add nothing over A. There the remaining L3 failures are search and shape.

## What it means for acquisition (the next mechanism)

Of the 21 missed concepts:
- **4 are extraction:** she finds the concept but keeps the wrong subtrees.
- **15 are search difficulty inside concept learning:**
  - 6 need more time;
  - 9 are piecewise, window, compound or two-branch forms.
- **2 are language.**

So "better abstraction" alone (multi-hole, canonicalization) addresses at most the 4 extraction cases. The parameter
cases are not identifiable here, because these concepts are single-constant forms. The larger share calls for:
1. **Search for conditional/piecewise bodies.** Ex Nihilo's `decompose-v2` (§70.2: *conditional bodies*, stateful
   goals, recursive subgoals) already exists in the engine and is not in `Rei`'s plan. It should be tried before
   anything new is written.
2. **Window and neighbour bodies** in deduce (`e_filterw`/`e_mapw` cores).
3. **Two-branch construction** (indexed joins), which also serves L3's non-chain shapes.
4. **A minimal language extension** for whole-list statistics in element bodies: one general capability that unlocks
   a class ("relative to the list's min, max, mean or length"), not a concept-specific operator.

## Qualification (2026-12-18; advisor's review at `60860b8`)

The classifications above are **provisional**.
- Solving an isolated concept (the "reachable, not acquired" class) does not prove that the curriculum's failure was
  purely extraction. The concept may also have been misidentified there by a first-fitting wrong hypothesis.
- A failed 120 s attempt does not prove a concept lies outside the language.

**Executable witnesses** (`D:/automata-eval/ab1/lang1/witness/witness.py`; hand-written REI programs checked against
the author concept on 200 random curriculum-like inputs):

| concept | witness | nodes | result |
|---|---|---|---|
| greater than predecessor (2 concepts) | `e_filterw(d_gt(nth1, nth0))` | 11 | exact |
| Collatz step | `h_map(d_ifn(d_even, fdiv 2, 3x + 1))` | 16 | exact |
| compound body after filter | `h_map(x − x // 10, h_filter(x > 9))` | 16 | exact |
| first + parity-change filter | `d_cons(head, e_filterw(odd(nth1 + nth0)))` | 20 | exact |
| conditional double | `h_map(d_ifn(x > 49, 2x, x))` | 21 | exact |
| half + mirror | `concat(take(⌈n/2⌉), reverse(init(take(⌈n/2⌉))))` | 23 | exact |
| clamp to 60, reversed | `reverse(h_map(d_ifn(x > 60, 60, x)))` | 23 | exact |
| **clamp to [20, 70]** | `h_map(d_ifn(x > 70, 70, d_ifn(20 > x, 20, x)))` | 41 | **fails on 66 of 200: the kernel's evaluation fuel (256 node evaluations per execution) runs out on longer lists** |

**Corrections to the classification:**
- **8 of the 9 "expressible, unfound" concepts are confirmed expressible** by exact witnesses within the size limits.
- **Clamp to [20, 70] is syntactically expressible but not executable on long inputs.** Multi-digit constants are
  built from digit operators, so the per-element body costs about 30 evaluations. It belongs with the
  practical-language limits, alongside the 2 whole-list-statistic concepts.
- **Design note.** Named number → number abstractions (constants or element functions as named operators) would get
  their own fuel per call and remove this limit. REI's named operators are currently list → list only.
- **The 2 "outside the language" concepts** (subtract the list minimum; above the mean) still have **no witness**.
  That supports, but does not prove, the classification.
