# How element bodies enter REI's search today (main `68c6715`, reading plus small laptop probes)

A *body* is the function given to a map, filter or scan. Row operators give it a short row: `e_mapi` / `e_filteri` the pair [index, x], `e_mapw` / `e_filterw` the window [left, x, right].

| route | where | bodies it can supply | row bodies? |
|---|---|---|---|
| fixed pool in bidir | `engine/exnihilo/search.py:222`; native `rei/native_enum.py:173` | 79 number, 36 yes/no functions of one element | **none:** the pool of every row operator is empty |
| fixed row pool in decompose-v1's forward part | `typed.py:71`, `reasoning.py:149`; passed to the native search (`rei/native_factorial.py:352`) | 93 number, 66 yes/no functions of a list (up to 3 operators, 1,500 tried), one set for every task | yes, but see the probe |
| decompose-v1's goals | `decompose.py:104` | bodies made for the task, over its real elements | only `h_map`, `h_filter` and sums of them |
| deduce's lists | `rei/deduce.py:96,144` | up to two steps with a constant; thresholds, remainders | no |
| witnesses in deduce | `rei/witness_deduce.py:103` | an index filter whose test reads the index alone. A window witness is registered (`rei/witness.py:341`) but never called | index alone |
| body induction I1 | `rei/induce.py:100,315`, called at `deduce.py:248`; on in the single-shot profile (`rei/defaults.py:289`), off in lifelong | number bodies up to 7 nodes | windows, number results only. No index, no filter |
| CONST-1, COMPOSE-1 | `rei/const1.py:512,520`, `rei/compose1.py:65` | one-element templates with constants; pairs of two lists | pairs from two lists only |
| running state, conditions | `rei/induce_sm.py:232`; `rei/cover.py` only on routed tasks (`rei/defaults.py:314`) | previous output or input with x | scans |

Native3 uses the same pools and bodies as Python. I1 and the witnesses are Python in both.

**Probe 1, `probe_pools.py`:** 36 simple made-up row bodies looked up in the row pool by behavior.

| | in the pool | absent, for example |
|---|---|---|
| index, number result | 6 of 10 | i - x, x * (i + 1) |
| index, yes/no | 3 of 7 | i > 2, x > i |
| window, number result | 8 of 10 | 2x - left - right |
| window, yes/no | **1 of 9** | x > left, x = right, x above both neighbors |

The cause is general. A body reads its variables through list operators, so "x > left" costs four operators (the middle of a window takes two by itself), one more than the pool reaches; "x > i" costs three, but the limit of 1,500 candidates cuts it off. The pool holds no comparison
of two row entries except equality of a mirrored row.

**Probe 2, `probe_forms.py`:** 12 made-up rules, 6 visible cases, 10 s of work. Today's default finds **4 as whole-list tasks** (x + i, x - left, x + mirror, i > 2) and **1 as a position table** (i > 2).

**Unspent work:** of the 464 tasks of the 724 that today's default fails, 347 end with more than 1 reference second unspent, after every stage including NEURO-C2 (median 1.22 s); 114 end with none
(rows of PEER-METER's Verda check of the merged default, `rei-build/sw1`, not in the repository).

**Do all stages accept a number plus a list?** No. With a number as output, deduce, COMPOSE-1 and NEURO-C2 do nothing and CONST-1 almost nothing. With a yes/no output NEURO-C2 also runs. bidir and REI-best's three
peers run, but reach the inner list only through selectors (`d_a0n`, `d_a1l`), which exist only for tasks with declared types. Declaring them did not help on the two rules tried.
