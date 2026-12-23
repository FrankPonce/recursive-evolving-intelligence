"""Reversible multi-argument packing for external benchmarks (EXT-3 Phase 2, approved by Astra 2026-12-20).

REI's kernel executes a program on ONE value (`cosmos.execute(p, x, {})`). A benchmark function f(a1, ..., an) with
n >= 2 arguments is presented to REI as one kernel value by scheme `args-v1`:

    pack((a1, ..., an)) = [a1, ..., an]        (n >= 2; a plain list, arguments in signature order)
    unpack(x, n)        = tuple(x)             (requires a list of exactly n items)
    a task with n == 1 is NOT packed: its input stays a1 (so phase-1 native tasks are unchanged)

Properties (the approval's requirements):
  * explicit and reversible: unpack(pack(args), n) == args for every admissible args; `check_roundtrip` verifies it on
    every case of a task before the task is used;
  * argument boundaries preserved: each argument is exactly one element of the outer list (no flattening, no
    concatenation), so [[1, 2], 3] and [[1], [2, 3]] stay distinct;
  * argument types preserved without side information: an integer stays a number, an integer list stays a list (an
    empty list stays an empty list). This is why scalars are NOT wrapped as singleton lists: [[1], [2]] would be
    ambiguous between (list, list) and (int, int) without a per-argument type tag. When every argument is a list the
    packed value is a fixed-arity list of lists;
  * no task-specific information: the scheme, the arity and the per-position kinds come from the function signature
    (the same for every case of a task, and what a language model sees in the signature); nothing about the target
    behavior, no reference solution, no hidden case;
  * admissible arguments (`args-v1`): integers and flat integer lists, inside the kernel's bounds (|v| <= 1e12,
    <= 256 items per list, nesting depth <= 8, <= 64 KiB serialized); n <= 256. Anything else is not packed (strings,
    floats, bools, tuples, nested lists, records stay unsupported: Phase 3 is future work).

What packing does NOT do: it adds no operator. In REI's language a list of lists is a valid value, but selecting one
argument that is a list and using it as a list is a type error (`d_head` / `d_nth` are declared to return numbers;
docs/research/development-track-proposal.md section 1.2). So a packed task can be representable and still be hard or
impossible for the existing core; compatibility and solving are reported separately.
"""
from __future__ import annotations

import json

SCHEME = 'args-v1'
# args-v2 (LANG-STR, docs/research/lang-str-design.md 2.3): args-v1 plus text arguments ('str', <= 8192 characters) and
# text lists ('list[str]'). The packed value is the same plain list; an empty list is 'list[]' and agrees with either
# list kind across calls. args-v1 behavior is unchanged (it remains the default everywhere).
SCHEMES = ('args-v1', 'args-v2')
MAX_TEXT = 8192
BOUND, MAX_ITEMS, MAX_BYTES, MAX_DEPTH = 10 ** 12, 256, 65536, 8


class NotPackable(ValueError):
    pass


def _kind(a, scheme=SCHEME):
    if scheme == 'args-v2':
        if type(a) is str:
            if len(a) > MAX_TEXT: raise NotPackable('text longer than 8192 characters')
            return 'str'
        if isinstance(a, list) and a and all(type(v) is str for v in a):
            if len(a) > MAX_ITEMS: raise NotPackable('list longer than 256 items')
            if any(len(v) > MAX_TEXT for v in a): raise NotPackable('text longer than 8192 characters')
            return 'list[str]'
        if isinstance(a, list) and not a:
            return 'list[]'
    if type(a) is int:
        if abs(a) > BOUND: raise NotPackable('integer beyond the kernel bound')
        return 'int'
    if isinstance(a, list):
        if len(a) > MAX_ITEMS: raise NotPackable('list longer than 256 items')
        if not all(type(v) is int for v in a): raise NotPackable('list elements must be integers')
        if any(abs(v) > BOUND for v in a): raise NotPackable('integer beyond the kernel bound')
        return 'list[int]'
    raise NotPackable(f'argument type {type(a).__name__} is not admissible under {SCHEME}')


def signature(args, scheme=SCHEME):
    """Per-position kinds of one call's arguments ('int' / 'list[int]'; args-v2 adds 'str' / 'list[str]' / 'list[]')."""
    if scheme not in SCHEMES: raise ValueError(f'unknown packing scheme {scheme!r}')
    return [_kind(a, scheme) for a in args]


def pack(args, scheme=SCHEME):
    args = list(args)
    if not args: raise NotPackable('zero arguments')
    signature(args, scheme)
    x = args[0] if len(args) == 1 else args
    if len(json.dumps(x).encode()) > MAX_BYTES: raise NotPackable('packed value larger than 64 KiB')
    if len(args) > MAX_ITEMS: raise NotPackable('more than 256 arguments')
    return x


def unpack(x, arity):
    if arity == 1:
        return (x,)
    if not isinstance(x, list) or len(x) != arity:
        raise NotPackable(f'expected a packed list of {arity} arguments')
    return tuple(x)


def _merge(a, b):
    if a == b: return a
    if a == 'list[]' and b.startswith('list['): return b
    if b == 'list[]' and a.startswith('list['): return a
    return None


def check_roundtrip(calls, scheme=SCHEME):
    """calls: list of argument tuples of one task. Returns the task's packing record, or raises NotPackable.
    All calls must share arity and per-position kinds (an empty list counts as list[int]; under args-v2 it agrees
    with either list kind, and a position that is empty in every call is recorded as 'list[]')."""
    if not calls: raise NotPackable('no calls')
    arity = {len(c) for c in calls}
    if len(arity) != 1: raise NotPackable('calls disagree on arity')
    n = arity.pop()
    kinds = None
    for c in calls:
        k = signature(c, scheme)
        if kinds is None: kinds = k
        else:
            merged = [_merge(a, b) for a, b in zip(kinds, k)]
            if None in merged: raise NotPackable('calls disagree on argument kinds')
            kinds = merged
        if unpack(pack(c, scheme), n) != tuple(c): raise NotPackable('round trip failed')
    return {'scheme': scheme, 'arity': n, 'kinds': kinds}


def python_wrapper(arity, inner='rei_program', name='rei_entry'):
    """Source of `name(*args)`: packs the call's arguments exactly as `pack` does and calls the compiled REI program
    (rei/to_python.py). Lets a benchmark harness call REI's program with the benchmark's own signature."""
    if arity == 1:
        return f'def {name}(a0):\n    return {inner}(a0)\n'
    params = ', '.join(f'a{i}' for i in range(arity))
    return f'def {name}({params}):\n    return {inner}([{params}])\n'
