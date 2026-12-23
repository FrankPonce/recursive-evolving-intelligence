# EXT-3 Phase 2: reversible multi-argument packing (RESULT, 2026-12-20)

**Scope.** Phase 2 was approved by Astra on 2026-12-20. It adds packing only: no new operator, no `engine/` change, no
solver change. Strings, matrices, typed collections, graphs and stateful operations are Phase 3, which is future work.

## Design (`rei/packing.py`, scheme `args-v1`)

**The encoding:**
- `pack((a1, ..., an)) = [a1, ..., an]` for n ≥ 2, a plain list in signature order;
- `unpack(x, n) = tuple(x)`;
- n = 1 is not packed, so phase-1 native tasks are byte-identical.
- **Admissible arguments:** integers and flat integer lists, inside the kernel's bounds.

**How it meets the approval's requirements:**

| requirement | how |
|---|---|
| explicit, reversible | `unpack(pack(args), n) == args`. `check_roundtrip` verifies it on every call of a task before conversion; it passed on all 53 packed tasks. Unit test: 2,000 random round trips. |
| boundaries preserved | each argument is one element of the outer list; no flattening, so `[[1,2],3]` ≠ `[[1],[2,3]]` |
| types preserved | integers stay numbers and lists stay lists. Scalars are deliberately not wrapped as singleton lists: `[[1],[2]]` would be ambiguous between (list, list) and (int, int) without a type tag. When every argument is a list, the packed value is a fixed-arity list of lists. |
| no task-specific information | scheme, arity and per-position kinds come from the signature; there is nothing about behavior, no reference solution and no hidden case |
| no access to reference solutions | tests come from the benchmark's literal inputs and outputs (`ast.literal_eval`); no reference code is executed or shown |
| identical visible information | REI receives the packed value. The model harness shows the same visible cases as the original call `f(a0, ..., an-1)`, with the declared argument kinds, and runs its code with the unpacked arguments. The information is the same because the packing is reversible. |
| compatibility separate from solving | the audit reports representability; the pilot reports accuracy; both are below |

**For harnesses:** `packing.python_wrapper(n)` emits `rei_entry(a0, ..., an-1)`, which calls the compiled REI program
(`rei/to_python.py`) on the packed value. A benchmark's own test runner can then call REI's program with the
benchmark's own signature.

**Known limit (from `docs/research/development-track-proposal.md` §1.2):**
- A list of lists is a valid kernel value, but selecting one argument and using it as a list is a type error, because
  `d_head` and `d_nth` are declared to return numbers.
- REI's existing operators reach into a packed list argument only indirectly, for example through `flatten`.
- Packed integer-only signatures become flat integer lists, REI's native format.

## Metric 1: share of each benchmark representable (full benchmarks, all splits)

Command: `compat_audit.py --packing`, output `results/compat_audit_p2.json`.

| benchmark | tasks | native | kernel-scalar | **packed** | unsupported | representable, Phase 1 | **representable, Phase 2** |
|---|---|---|---|---|---|---|---|
| list_functions | 250 | 250 | 0 | 0 | 0 | 100 % | **100 %** |
| MBPP+ | 378 | 27 | 3 | 21 | 327 | 7.9 % | **13.5 %** |
| HumanEval+ | 164 | 14 | 9 | 10 | 131 | 14.0 % | **20.1 %** |
| LiveCodeBench v6 slice | 175 | 10 | 0 | 22 | 143 | 5.7 % | **18.3 %** |

**Packed signatures (all splits):**
- **MBPP+:**
  - (list, int) 10;
  - (int, int) 3 and (int, int, int) 3;
  - (list, int, int) 2;
  - (list, int, int, int), (list, list) and (list, list, list) 1 each.
- **HumanEval+:**
  - (int, int) 4 and (int, int, int) 2;
  - (list, int) 3;
  - (list, list) 1.
- **LCB:**
  - (list, int) 7 and (list, list) 5;
  - (list, int, int) 3 and (list, list, int) 2;
  - (int, int) 2 and (int, int, int) 2;
  - (int, int, list, list) 1.
- **Summary:** 16 of the 53 packed tasks are integer-only (flat lists after packing); 37 contain a list argument.

**Still unsupported:** the reasons are unchanged from Phase 1 (`COMPAT_RESULT.md`): strings, floats, EvalPlus's
bool-as-int inputs, tuples, nested lists, and stdin I/O for AtCoder.

## Metrics 2 and 3: accuracy (development split only; development estimates, not claims)

**Setup:** REI's existing core, Python path, learning off, 10 reference s per task.
- Phase-1 tasks: `results/pilot_rei_dev_10s.json`.
- New Phase-2 development tasks (MBPP+, HumanEval+ and LCB, packed and kernel-scalar):
  `results/pilot_rei_dev_p2_10s.json`.

| benchmark (dev split) | dev tasks | representable | hidden pass | **accuracy on compatible tasks** | **accuracy on the complete dev split** |
|---|---|---|---|---|---|
| list_functions | 61 | 61 | 17 | 27.9 % | 27.9 % |
| MBPP+ | 83 | 14 (10 native + 4 packed) | 4 (3 native + 1 packed) | 28.6 % | 4.8 % |
| HumanEval+ | 32 | 6 (1 native, 2 kernel-scalar, 3 packed) | 0 | 0 % | 0 % |
| LCB v6 | 37 | 11 (5 native + 6 packed) | n/a | n/a (public tests only; private tests never unpickled) | n/a |

**Details:**
- **Packed tasks:** 13 at development level. REI fit the visible cases on 6 and passed the hidden cases on 1.
  - MBPP+ 101, (list, int): `d_last(d_take(flatten(x), d_last(x)))`, that is, `xs[k-1]`.
  - The other fits failed the hidden cases or had none.
- **Compiler agreement:** the kernel and the compiled sandbox verdicts agree on every found program (0 disagreements,
  0 compile errors).
- **Small samples:** these dev counts are too small for any conclusion. The headline comes from the fresh
  custodian set (`FRESH_AUTHORING_SPEC.md`). Public benchmarks are external context only.

## What this tells Phase 3 (bottlenecks seen, nothing built)

1. **Coverage:** strings are the largest remaining gap (192 of 542 MBPP+/HumanEval+ tasks), then floats (93 + 28
   any-reason) and bool-as-int inputs.
2. **Solving:** REI cannot select a packed list argument as a list (only `flatten` crosses the boundary). A typed
   argument selector would be the smallest language change that raises solving on packed tasks. It is not built;
   per Astra, Phase 3 waits for evidence like this from the fresh set.
