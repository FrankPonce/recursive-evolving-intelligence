# RELATIVE-1 step 0: can her language already say it? (2026-12-22) YES, no new operator

Plan: `experiments/PAST-FOUR/PLAN-RELATIVE-FILTER.md` at `e28af8e`. Made-up lists only. No solver change; the search part is not built.

## The form

A cumulative sum over `[A, 0, 0, ...]` repeats the number A. Zipped with the list, it gives the rows `[element, A]`, and the operators over positions accept rows. With `X` the list
(the input or any structural chain), `A` any number-valued program of it, and `ROW = d_tail(flatten(X))` (the reading `rei/compose1.py` already uses):

    rows    zip(X, d_scan(d_cons(A(X), h_map(d_k0, X))))
    filter  e_mapi(d_head(ROW), e_filteri(PRED(ROW), rows))        element = d_head(ROW), context = d_last(ROW)
    map     e_mapi(BODY(ROW), rows)

"Keep the elements greater than the first one":

    ["e_mapi", ["d_head", ["d_tail", ["flatten", ["input"]]]],
      ["e_filteri", ["d_gt", ["d_head", ["d_tail", ["flatten", ["input"]]]], ["d_last", ["d_tail", ["flatten", ["input"]]]]],
        ["zip", ["input"], ["d_scan", ["d_cons", ["d_head", ["input"]], ["h_map", ["d_k0", ["input"]], ["input"]]]]]]]

There is no "not" operator; not equal, "or more" and "or less" are `equal(PRED, d_even(d_k1))`, that is, PRED equals false. Every operator is in the substrate deduce runs in today.
Enumerators, pools and NEURO-C2's vocabulary stay as they are.

## Checks (`python experiments/RELATIVE-1/step0.py`)

- All 60 forms of the plan (6 aggregates x 6 comparisons and 4 map bodies), on the input and behind 53 structural chains (all 16 of one step, 37 of two); 324 of the
  3,240 combinations are too deep for the kernel (see below), the rest gave **42,744 runs, 0 differ from a plain Python
  reading of the rule, 0 differ between the Python kernel and native3** (value, error or not, and node visits), 0 fall back from native3 to Python.
- The example also runs correctly as exported standalone Python (`rei/to_python.py`).
- Not tested: storing such a program in the library and reusing it.

## Price and limits

| node visits, list of | 5 | 8 | 12 | 300 |
|---|---|---|---|---|
| filter with a constant threshold (17), today | 52 | 82 | 122 | 3,002 |
| relative filter | 81 | 126 | 186 | 4,542 |
| relative map | 64 | 97 | 141 | 3,345 |

- **Size:** 15 to 29 nodes before the chain, which appears three times; the kernel allows 48 nodes and depth 9.
- **Depth is the real limit.** Every chain of one step fits. As deduce writes chains today, 192 of 256 two-step chains and 512 of 4,096 three-step chains fit for a filter (map: all 256,
  and 2,048). The losses come from take and drop, whose constant repeats the whole chain (`d_k3(chain)`). A digit constant ignores its argument, so writing `d_k3(input)` gives the same
  value: then all 256 two-step chains fit, and 2,048 of 4,096 three-step chains (1,536 for "or more"; map: all). 384 spot checks of the shortened form agree.
- **Reversed answers:** put the reverse inside, `zip(reverse(X), ...)`, not around the result. It costs no extra depth (1,656 runs agree).
- **Empty lists:** first, last, maximum and minimum have no value there, so the program gives an error instead of an empty list. Sum and length give the empty list.

## Proposal for the build, after the freeze

1. No operator, so no kernel, native or type-table change; the only file of REI to touch is `rei/deduce.py`, plus the switch.
2. Compute A once per case, test the predicate on small rows `[element, A]` as deduce tests its predicates now, and assemble the full program only when all labels fit. `fits` then checks it.
3. Shorten digit constants and move the reverse inside, for relative candidates only, so everything else deduce returns stays identical.

For the rule's author to decide: whether tasks with an empty visible or hidden input belong in the 60, given the last limit above.

## Exact names and argument order (added after the plan's `7297b7d`)

**The aggregate is of the list the core reads:** `X` in every place below is the structural chain, when there is one. `step0.py` already checks this reading. For a reversed answer only the
first argument of `zip` is reversed; A is still taken of the chain's own output.

**No new operator name.** The runner and the unchanged-enumerator test have none to add or exclude: the operator sets (`cosmos.OPS`, `cosmos.HIGHER`) are the same with the switch on or off.

| program node | arguments, in order | gives |
|---|---|---|
| `["e_filteri", body, list]` | body reads `[index, element]` and returns true or false | the elements kept |
| `["e_mapi", body, list]` | body reads `[index, element]` and returns a number | one number per element |
| `["h_map", body, list]` | body reads the element | one number per element |
| `["zip", list, list]` | the list X first, the repeated A second | rows `[element, A]` |
| `["d_cons", number, list]` | A first, the zeros second | `[A, 0, 0, ...]` |
| `["d_scan", list]` | | cumulative sums: `[A, A, A, ...]` |

Inside a body: `ROW = ["d_tail", ["flatten", ["input"]]]` is `[element, A]`, `v = ["d_head", ROW]`, `a = ["d_last", ROW]`, `NO = ["d_even", ["d_k1", ["input"]]]` (false).

| wanted | body | | wanted | body |
|---|---|---|---|---|
| v > A | `["d_gt", v, a]` | | v - A | `["subtract", v, a]` |
| v < A | `["d_gt", a, v]` | | v + A | `["sum", ROW]` |
| v = A | `["equal", v, a]` | | v // A | `["d_fdiv", v, a]` |
| v != A | `["equal", ["equal", v, a], NO]` | | v mod A | `["d_mod", v, a]` |
| v >= A | `["equal", ["d_gt", a, v], NO]` | | | |
| v <= A | `["equal", ["d_gt", v, a], NO]` | | | |

Aggregates, one argument each: `["sum", X]`, `["length", X]`, `["d_max", X]`, `["d_min", X]`, `["d_head", X]`, `["d_last", X]`.
