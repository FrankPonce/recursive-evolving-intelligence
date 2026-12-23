# The 33 misses better cases do not fix: report from the rows, and one route proposal (not built)

**Status:** descriptive and a proposal, 2026-12-23. Nothing is built. The numbers come from `results/trace/` (trace3, the
replay matches ls3c on 80 of 80) and `results/diag5/` (dg6).

## Report from the existing rows

**The 33:**
- the 19 concepts whose first failure was "not found in the work budget";
- the 14 gate-rejected first failures that diag5 built exactly with no case set and no probe.

| | not found (19) | unreached gate-rejected (14) |
|---|---|---|
| kind | 13 outer, 6 element | 3 outer, **11 element** |
| step size (witness nodes, a constant = 1) | 5 to 25, median 10 | 4 to 8, median 5 |
| depth in the witness | 1 to 6 | 1 to 5 |
| input → output | list → list 9, list → number 5, list → list-of-lists 4, number → number 1 | list → number 5, list → bool 4, nested → bool 3, number → number 2 |
| non-bare children / kept | 1/1: 11, 2/2: 6, 0/0: 2 | 0/0: 6, 1/1: 6, 2/2: 2 |
| work used | 8.9 to 10.0 s, all of the step's first solve | 1.6 to 10.3 s: wrong fits found early |

**In all 33 steps, every non-bare child was kept.** The pieces were there, offered, and in the not-found steps usually
seeded. So the failures are in building the step from its pieces, not in missing pieces.

**What the rows cannot say:**
- Which operators the solver never tried in time.
- How far the forward enumeration got.
- Whether a step's assembled program contains a large constant or a loop whose body is a kept piece.

The observer records candidates only from the Python enumerators. Native search is invisible to it (TRACE-LOOP), and
`Rei._bidir` discards the level its enumerator reached.

**Smallest measurement that would say it:** a diag6 on the 33 steps that, with no solving:
- assembles each step from its kept children, as DIAGNOSIS-2 did;
- counts constants of 10 or more, which the kernel builds from several nodes;
- counts higher-order nodes, and for each, whether its body is a kept piece and whether the body's input is a number.
  BIDIR's body pools are built only for number inputs, with at most 3 operators;
- records the level BIDIR's forward enumerator reached in the step's solve.

## One proposal: kept pieces as loop bodies

**The limit, read from the code:**
- BIDIR's forward enumerator fills a map, filter or fold body only from a fixed pool (`exnihilo/search.py`
  `make_pools_count`). The pool holds element functions of at most 3 operators, built for **number** inputs only. A
  higher-order operator over rows or lists gets an empty pool.
- A lesson keeps a loop body as its own piece: an element step, stored as a learned procedure. SEEDED+H makes that
  procedure visible and seeds it at level 0 applied to the input. But it is never offered **as a body**.
- So a parent of the form `map(piece, xs)` or `filter(piece, xs)` over rows cannot be enumerated, even with the right
  piece in hand. Only DEDUCE's own body builders and REI-best's peers could find it.

**The proposal:** on a lesson step, give each higher-order operator the step's own kept element pieces as ready-made
bodies. That means adding candidates `[op, piece, arg]` for every argument term of the right kind, at the cost of one
operator above the argument. This is SEEDED extended from first-order calls to function arguments. It is off by default
and limited to the step's own pieces, never the whole store, as with VISIBLE.

**Research support** (opened and read):
- **LambdaBeam** ([Shi, Dai, Li, Ellis, Sutton, NeurIPS 2023](https://arxiv.org/abs/2306.02049); code at
  [github.com/ellisk42/LambdaBeam](https://github.com/ellisk42/lambdabeam), a fork of google-research/crossbeam, with the
  trained model and evaluation scripts).
  - Its starting point is our limit: earlier bottom-up neural searches could not build lambdas, so they offered only a
    small set of hard-coded lambdas, as DeepCoder did.
  - LambdaBeam treats lambdas as values of the bottom-up search. A MERGE operation builds larger lambdas from existing
    ones, and lambdas are passed as arguments to higher-order functions.
  - Lambdas are represented by their execution behavior (property signatures), not their code.
  - Our proposal is the narrow, teacher-given case of this: the lambda is not searched for, it is the piece the lesson
    already kept.
- **DreamCoder** ([Ellis et al., arXiv 2006.08381](https://arxiv.org/abs/2006.08381)).
  - Its abstraction sleep grows a library of concepts "that allow it to easily express solutions". The library is chosen
    to best compress the programs found while waking, so later programs are shorter in the library's terms.
  - REI's kept pieces already shorten first-order programs (SEEDED+H). This proposal applies the same principle to the
    function arguments of higher-order operators, where today a kept piece buys nothing.

**What it does not address:** the 11 unreached element steps are themselves bodies over rows, learned as their own tasks.
They found wrong programs, and better cases did not fix them. They need their own diagnosis (diag6's counts per step).

**What would kill it, decided before any build:**
1. **Too few steps:** diag6 finds fewer than 5 of the 33 steps whose assembled program has a higher-order node with a
   kept piece as its body. Too few steps could change.
2. **No reach gain:** on those steps (spent material, development only), the seeded-body arm builds fewer than half
   exactly at the step's normal 10 s.
3. **No concept gain:** on the spent 80, the arm's net gain per concept against SEEDED+H is not positive. Then nothing
   goes to fresh concepts.

## Diagnosis 6 (plan and code, before the run)

`diag6.py` is static: no lesson is solved. It runs on Verda because it reads the witnesses.

**Steps measured:**
- the 33;
- the 11 element steps on rows among the 14, reported apart;
- for comparison, every step SEEDED+H kept (`built`).

**Per step:** the subtree assembled from the children SEEDED+H kept (each a single piece), then:
1. **Bodies:** higher-order nodes whose body is exactly a kept piece, contains a kept piece plus more, or holds no piece.
   The operator family is recorded too. Bodies of the positional, fold and scan families receive more than the element
   (an index, a window, an accumulator), so they count as "needs a value from outside".
   - **Kill condition 1 counts steps with an exact-piece body in an element-only family**
     (`steps_with_body_exact_piece_element_only`).
2. **Constants:** of 10 or more in absolute value, and constants with no enumerator operator.
3. **Size:** operator nodes with pieces as one node, constants as the kernel builds them and as one node, and the input
   and output kinds. **Level:** measured, not estimated. Each step's forward enumeration runs for its real share of a 10 s
   solve (FORWARD × BIDIR × 10 s of work, 0.4 s) on the step's visible inputs, with the full table and the children
   installed as pieces (witness subtrees standing in for the kept programs). It runs on both paths:
   - the Python enumerator with the step's procedure pieces seeded (SEEDED's path);
   - the native enumerator without seeds (the default path; reported as unavailable where it is not eligible).

   `ops_within_level_python` counts the steps whose size is at most the level reached.
4. **Operand kinds:** for the element steps on rows, the input kinds each operator of the assembled program takes.
5. **Comparison:** the same counts for the built steps. If the exact-piece-body pattern is as common there as among the
   33, it does not explain the misses, and the summary says so.

**Guards, as diag5's:**
- errors counted;
- one real target first, and the job stops without a measurement;
- NO MEASUREMENT, and a non-zero exit, if any step lacks its measurement.

`tests/test_diag6.py` covers the parts and one toy step end to end. On the toy, the h_map step with its body kept
assembles to 3 operators, and Python's forward enumeration reached level 2 in 0.4 s: such a step lies beyond the forward
search at that share.

**Command:** `MATERIAL=<the 80 dir> bash experiments/LESSONS-3/verda_diag6.sh`. About 300 steps, each a REI construction
plus two 0.4 s enumerations: roughly 10 to 20 minutes on 8 vCPUs.

## Diagnosis 6: result (dg7 at 616e407, appended after the run)

**Valid run:** 352 steps measured, 0 errors. **Aggregates:** `results/diag6/`.

**The loop-body proposal is dead by kill condition 1.**
- 0 of the 33 steps have an element-only body that is exactly a kept piece. 5 were needed.
- 8 have an exact piece in a positional body, which hands the body an index or a window. But SEEDED+H built 6 such steps
  among its 155 three-operator steps, so that pattern is not what blocks the 33.
- **Not built.**

**What it shows instead:**
- **Size:** with pieces and constants counted as one node, the 33 are small: 24 need 3 operators, 8 need 4, and 1 needs 5.
- **Reach:** the forward pass completed level 2 in every step, on both the Python and the native path. None of the 33
  is within level 2.
- **Operators:** mostly first-order, 43 of 52; the other 9 are positional.
- **Constants:** 11 of the 33 hold a constant of 10 or more, which the kernel builds from several nodes. Among the 319
  built steps it is 13.
