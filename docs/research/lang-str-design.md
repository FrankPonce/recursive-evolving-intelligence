# LANG-STR / POLY-1: strings as sequences on REI's shared type system (design, revised 2026-12-20)

**Goal (owner).** REI should beat small language models (Qwen3.5-2B) on public programming benchmarks, and it should
carry knowledge across domains. Representation is the first limit. EXT-3's audit finds that REI could represent only
13.5 % of MBPP+, 20.1 % of HumanEval+ and 18.3 % of LiveCodeBench v6, and strings are the largest missing type.

**This revision.** It follows the main session's directive and Astra's CROSS-1 / POLY-1 packages. A string is a
sequence that REI's existing list machinery works on unchanged, not a separate world with parallel operators. Version 1
(commit `c5fa4a9`) used the kernel's `text` kind with 27 parallel text operators. It is superseded; its measurements are
kept in `experiments/LANG-STR/RESULT.md` for comparison.

**Scope.** Everything runs inside REI's existing shared solver: deduce, bidir and REI-best, with the same kernel and the
same accounting. There is no separate solver, no LLM and no `engine/` change. The switch is `rei.solver.LANG_STR`,
default off.

## 1. The shared type system (`rei/seqtypes.py`, interface v0)

**Runtime values do not change.** They remain the pinned kernel's JSON-like values. Types are a static layer:

| type | runtime value | kernel kind | capabilities |
|---|---|---|---|
| `Int` | int | number | EQ ORD ARITH SCALAR |
| `Char` | int code point | number | EQ ORD SCALAR |
| `Tok` (symbolic token) | int: stable 36-bit id (`tok_id`) | number | EQ SCALAR |
| `State` (state / event id) | int: stable id | number | EQ SCALAR |
| `Bool` | bool | bool | EQ |
| `Seq[T]` | list | list | EQ if T has EQ |
| `Tup[...]`, `Pack[...]` | fixed-arity list | list | EQ if every item has EQ |
| `Str` = `Seq[Char]` | list of code points | list | EQ |

**Kind tags are static.**
- `Int`, `Char`, `Tok` and `State` are all ints at run time but never unify with each other.
- So an int, a char and a state id are not interchangeable even though they are stored identically.
- The kernel kind of every one of them is `number`, which is why the existing operators run on all of them.

**Capabilities:**
- `ORD` on `Char` is code-point order, which is Python's string order.
- `Tok` and `State` have no `ORD` and no `ARITH`: their ids are hashes, so order and arithmetic would be meaningless.
- `SCALAR` means kernel kind number. It is what the bodies of `h_map` and `e_mapi` must return.

**The operator registry (`SIGS`, `HSIGS`).** Every operator REI uses has a polymorphic signature with
capability-constrained variables. This covers:
- base `cosmos.OPS`;
- A1-A3;
- REI's extras;
- language v2;
- folds;
- numeric;
- typed row operators;
- the new primitives.

Examples:
- `reverse : Seq[a] -> Seq[a]`;
- `d_nsort : Seq[a:ORD] -> Seq[a]`;
- `add : (a:ARITH, a) -> a`;
- `equal : (a:EQ, a) -> Bool`;
- `h_map : (a -> b:SCALAR, Seq[a]) -> Seq[b]`;
- `e_mapw : (Tup[a,a,a] -> b, Seq[a]) -> Seq[b]`;
- `e_scan2h : (Tup[a,a,a] -> Tup[a,a], Seq[a]) -> Seq[a]`;
- `e_scan2`'s state starts at the integers `[0, 0]`, so it is `Int`.

**Inference and generalization:**
- `infer(program, type)` is first-order unification plus higher-order bodies typed at their element type. A tuple used
  as a sequence must have one element type.
- `generalize(program, type)` gives every primitive occurrence in the input its own variable and infers the principal
  schema:
  - positions used arithmetically, or as indices, stay `Int`;
  - positions used only through equality or order become `a:EQ` / `a:ORD`.
- `specialize(schema, type)` and `applies(program, from, to)` test whether an acquired procedure applies to another
  task's types unchanged, capabilities included.

**The boundary.** `encode(value, type)` and `decode(value, type)` convert benchmark values to kernel values and back.
For in-bound values the conversion is exact and reversible.

**Task tag:**

```
task['types'] = {'scheme': 'seqtypes-v0', 'in': 'Pack[Str,Char]', 'out': 'Str'}
```

`seqtypes.declare(cases, in, out)` builds the tag. Packs keep the `args-v1` plain-list layout (`rei/packing.py`); only
string arguments are encoded as code lists.

**Bound.** A string is a list, so the kernel's collection bound (`cosmos.MAX_ITEMS`, 256) caps strings at 256
characters. Version 1 allowed 8,192. This is the coverage cost of the directive (section 5).

## 2. Primitives added on top (`rei/seqops.py`)

**Generic, over any `EQ` element type** (ints, chars, tokens, states alike):

| operator | meaning |
|---|---|
| `d_runs` | group into maximal runs |
| `d_member`, `d_count`, `d_remove` | membership, count and removal of one value |
| `d_split`, `d_join` | split and join on a sub-sequence separator |
| `d_rhead`, `d_rlast` | first / last row of a list of lists (`d_head` is declared a number) |

**String-specific, on code points:**

| operator | meaning |
|---|---|
| `d_cdigit`, `d_calpha`, `d_cupper`, `d_clower`, `d_cspace` | `chr(c).isdigit()` and the like |
| `d_cup`, `d_clow`, `d_cswap` | case mapping; a mapping that changes length (`ß`) keeps the character |
| `d_words` | `str.split()` |
| `d_parse` | `int()`, 40 characters at most |
| `d_fmt` | `str(n)` |
| `d_ksp` | the space string |

**Everything else is the existing machinery:**
- string reverse is `reverse`;
- concat is `concat`;
- slices are `d_take` / `d_drop`;
- indexing is `d_nth`;
- upper case is `h_map(d_cup, s)`;
- a character filter is `h_filter(d_cdigit, s)`;
- ord / chr are the identity.

**Lists of strings** are lists of rows. For string tasks the typed row operators `e_map` / `e_mapn` / `e_filter`
(REI-best's, `exnihilo/typed.py`) are also installed for REI's own components, with `typed.row_pools` bodies.

**Typed argument selectors are generic.** `d_a<i><k>` returns item i of a pack. The suffix k is only the kernel kind:
- `n` (Int, Char, Tok, State);
- `l` (any sequence, strings included);
- `b` (Bool).

The selectors' element types come from the declared Pack type.

## 3. In the solver (`rei/lang_str.py`)

**Activation is per task and by declared type:**
- **Strings mentioned** (a `Char` anywhere in the types): the seqops primitives, the row operators, the pools, and the
  sequence backward step.
- **A Pack input:** the selectors.
- **Anything else** (every integer-list task): nothing is installed; the switch-off code runs. The regression check
  verifies this program by program and in work units.

**Pools** are built without per-task operators and keyed without them, so they are deterministic and independent of
process history, like every engine pool:
- number pools now contain the character primitives;
- list-element higher-order operators get `typed.row_pools`, as REI-best's typed enumerators already do.

**Backend.** While anything is installed the solve runs on the Python reference path (`python_backend()`), because the
native ports do not know the new operators yet. The native session is porting them.

**Sequence backward step (bidir).** `lang_str.SeqBackward` subclasses `exnihilo.backward.Backward`. It runs after
bidir's forward pass, on the same forward table, before the pinned backward search, with half of bidir's remaining
time. It works top-down with iterative deepening to depth 3:
- lookup;
- data-derived string literals for sub-goals (`d_kt<hex>`, a `Str` constant);
- a unary scan;
- for sequence goals:
  - `concat` (prefix or suffix from the table);
  - `d_join` (separator from the table, or rows from the table with the separator inferred);
  - `d_take` / `d_drop` (count inferred);
  - `d_remove` (the removed value inferred);
  - `h_map` / `h_filter` (aligned table sequence, body from the number pools, thresholds as deduce's);
  - `e_mapn`;
  - `d_fmt`;
  - `reverse`;
- for rows goals: `d_split`, `d_words`, `d_runs`, `e_map` / `e_filter`, `reverse`;
- for scalar goals: `d_count`, `d_member`.

Every witness is generic over element types except `d_words` and `d_fmt`. Every expansion ticks `Backward.tick`, which
is charged as `witness_ops`. A program is kept only if the kernel reproduces every visible case.

**Python semantics.** `rei/to_python.py` transcribes every primitive (RUNTIME blocks) and parses selectors and literals.
`boundary_wrapper(in, out)` emits `rei_entry(*raw_args)`: encode, call the compiled program, decode. The EXT-3 sandbox
therefore scores REI's programs on the benchmark's own raw values. The differential test is kernel vs compiled on every
enumerated program that uses the layer, on random inputs, in both profiles: 0 mismatches.

**Work accounting.** v7, unchanged:
- every primitive is one node;
- no new counter;
- witness work is charged as `witness_ops`;
- pools are uncharged process-level caches.

**Learning.** A program that uses layer operators is not put into semantic memory yet, because macfac executes memories
on later integer tasks where the layer is absent. Storing generic procedures with their schema is POLY-1's next piece
(section 6).

## 4. Which learned procedures transfer as-is

A procedure transfers from `Seq[Int]` to `Seq[T]` exactly when `generalize` gives it a schema whose variable
capabilities T has. This is a property of its operators, not of its name. `tests/test_seqtypes.py` checks the six
cases of Astra's first deliverable on chars, tokens and states.

| kind of acquired procedure (library entry or memory) | schema | transfers to Str / Seq[Tok] / Seq[State] |
|---|---|---|
| structural: `reverse`, `d_tail`, `d_init`, `d_take`/`d_drop` by constants, `d_every2`, `d_nth`, `concat`, `zip`, `adjacent`, `flatten` | `Seq[a] -> ...` | yes, all three |
| positional selection by index (`e_filteri` / `e_mapi` bodies on the index only) | `Seq[a]` | yes |
| equality-based: `unique`, `intersect`, `equal`, `d_runs`, run-length style folds, consecutive dedup, first half == second half, membership filters | `Seq[a:EQ]` | yes |
| window rules comparing neighbors by equality (`e_filterw` with `equal`) | `Seq[a:EQ]` | yes |
| order-based: `d_nsort`, `d_max`/`d_min`, `d_gt` thresholds between elements | `Seq[a:ORD]` | Str yes; Tok / State no |
| scans or folds whose state is the element (`e_scan2h`, `e_reduce` with max-like bodies) | `Seq[a:ORD]` or `Seq[a:EQ]` | by capability |
| arithmetic: `h_map(add(x, k))`, `sum`, `delta`, `d_scan`, `d_product`, parity filters, constant thresholds against digit constants | `Seq[Int]` | no: arithmetic keeps its constraint |
| `e_scan2` / `e_fold0` running counters (integer state, elements only compared) | `Seq[a:EQ] -> Seq[Int]` | yes, element side only |

The library's named entries (`d_l<hash>`) are typed through their bodies (`infer(..., lib=...)`), so a whole dependency
closure generalizes or fails together.

## 5. Measurements

See `experiments/LANG-STR/RESULT.md`:
- the EXT-3 audit with the sequence representation;
- the dev pilot, OFF vs ON;
- the regression on the 592-task integer dev screen.

## 6. Next (POLY-1 remainder, HOLE-1)

1. Persist generic procedures alongside their concrete specializations:
   - each with its schema and its private dependency closure;
   - retrieval by `specialize` on the new task's declared types;
   - an integrated path where an acquired integer procedure solves a string task without new full-program synthesis.
2. Selective transfer in the sense of HOUDINI §§3-5: typed modular composition, with retrieval restricted by types.
3. HOLE-1 with const-compose: `synthesize(rows, constraints, grammar, budget, expected_type)` on seqtypes types.
4. Native port of `seqops` and the selectors (native session).
5. Floats: the largest remaining representation gap.
