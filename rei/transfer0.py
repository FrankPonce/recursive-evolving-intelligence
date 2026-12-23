"""TRANSFER-0: direct polymorphic procedure reuse (Astra's development directive, 2026-12-20; P0). Development prototype;
default OFF: nothing runs unless `installed(...)` is entered.

For every acquired procedure (stored solutions, library entries, the preloaded memory corpus), infer the MINIMUM
capabilities its element type must have, by a small abstract interpretation over the program that tracks which values
derive from the input's ELEMENTS (as opposed to structure: lengths, indices, constants):
  eq        elements are compared (unique, intersect, histogram, equal on elements)
  num       elements take part in arithmetic or numeric order (add, sum, delta, d_nsort, d_max, d_gt, d_scan, a
            positional body returning an element, ...)
  atom      elements are flattened or must not be lists (flatten)
  unknown   an operator the analysis does not model (such a procedure is reused only on its ORIGINAL element type)
Not needs: lengths, indices (e_mapi's i), constants, take/drop counts and order by the kernel's JSON order (`sort`)
are available on every element type. A procedure generalizes to Seq[T] where T has exactly its needs, e.g.
dedup = unique: Seq[T] -> Seq[T] where T: eq. The concrete original program is kept unchanged.

Element capabilities of a task come from `element_caps(values)`. This is a PLACEHOLDER for LANG-STR's shared type
interface (rei/seqtypes.py, not yet landed): numbers {eq, num, atom}; text {eq, atom}; booleans {eq, atom}; lists {eq}.
Replace the provider when seqtypes lands; the needs vocabulary stays.

The TRANSFER stage (switch S, share SHARE, before REI's plan): the task's element capabilities; every stored procedure
whose needs are a subset is tried by EXACT executable reuse (the stored program, unchanged) on the visible cases; the
first fit wins. Candidates are ordered: same-type procedures by measured use, then cross-type, smaller first; at most
MAX_TRIES executions. Charged: one `retrieval` per candidate considered, kernel executions as executions + visits,
clock reads as solver clock reads.
"""
from __future__ import annotations

import contextlib

from rei import engine as _engine  # noqa: F401
from exnihilo import cosmos  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

SWITCHES = {'S': False, 'partial': False}
STATS = {'tasks': 0, 'exact': 0, 'exact_cross_type': 0, 'partial': 0, 'partial_by_kind': {}, 'partial_tried': 0}
SHARE = 0.05
MAX_TRIES = 64
ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError, MemoryError)
LAST = None

# abstract values: 'S' a list that may hold elements T; 'T' an element; 'N' a structural number (length, index,
# constant); 'LN' a list of structural numbers only; 'B' bool; 'L' some other list (pairs of elements); 'R' record;
# 'X' unknown
SEQ_SEQ = {'reverse', 'd_tail', 'd_init', 'd_every2', 'sort'}
SEQ_T = {'d_head', 'd_last'}
NUM_LIST = {'sum', 'd_product', 'd_max', 'd_min'}            # numeric aggregates of the elements
NUM_SEQ = {'delta', 'd_scan', 'd_nsort'}
ARITH = {'add', 'subtract', 'd_mul', 'd_mod', 'd_fdiv'}
UNARY_NUM = {'abs', 'd_even'}
# REI-best's numeric layer (true division, floor, folds, scans, typed row operators): conservatively numeric
NUMERIC_LAYER = {'d_div', 'd_floor', 'e_scan0', 'e_fold0', 'e_fold2', 'e_fold2h', 'e_reduce', 'e_scan2', 'e_scan2h',
                 'e_mapn', 'e_map', 'e_filter'}


def element_caps(values):
    """PLACEHOLDER for rei/seqtypes.py (LANG-STR): the capabilities of a task's element values."""
    els = [v for x in values for v in (x if isinstance(x, list) else [x])]
    if not els:
        return {'eq', 'num', 'atom'}
    if all(type(v) in (int, float) for v in els):
        return {'eq', 'num', 'atom'}
    if all(isinstance(v, (str, bool)) for v in els):
        return {'eq', 'atom'}
    return {'eq'}


def element_type(values):
    els = [v for x in values for v in (x if isinstance(x, list) else [x])]
    if els and all(type(v) in (int, float) for v in els):
        return 'num'
    if els and all(isinstance(v, str) for v in els):
        return 'text'
    return 'other'


def infer(p, lib=None):
    """(abstract output, needs) of program p on input Seq[T]."""
    needs = set()
    lib = lib or {}

    def ev(t, inp):
        if not isinstance(t, list) or not t or not isinstance(t[0], str):
            needs.add('unknown'); return 'X'
        op, args = t[0], t[1:]
        if op == 'input':
            return inp
        if op.startswith('d_k') and op[3:].isdigit():
            return 'N'
        if op in lib:                                        # a library entry: its body on the argument
            return ev(lib[op], ev(args[0], inp)) if args else 'X'
        if op in NUMERIC_LAYER:
            needs.add('num')
            return 'LN' if op not in ('d_div', 'd_floor') else 'T'
        if op in ('h_map', 'h_filter'):
            src = ev(args[1], inp)
            el = 'T' if src == 'S' else ('N' if src == 'LN' else 'X')
            out = ev(args[0], el)
            if op == 'h_filter':
                return src
            return 'S' if out == 'T' else ('LN' if out == 'N' else 'L')
        if op in ('e_mapi', 'e_filteri', 'e_mapw', 'e_filterw'):
            src = ev(args[1], inp)
            row = 'ROWI' if op in ('e_mapi', 'e_filteri') else ('S' if src == 'S' else 'L')
            out = ev(args[0], row)
            if op in ('e_mapi', 'e_mapw') and out == 'T':
                needs.add('num')                              # positional bodies must return numbers
            return ('LN' if out == 'N' else 'L') if op in ('e_mapi', 'e_mapw') else src
        vals = [ev(a, inp) for a in args]
        if inp == 'ROWI' and op in ('d_head', 'd_last') and args == [['input']]:
            return 'N' if op == 'd_head' else 'T'            # [i, x]: the index is structural, x is the element
        if op in SEQ_SEQ:
            return vals[0]
        if op == 'unique':
            if vals[0] == 'S': needs.add('eq')
            return vals[0]
        if op in ('intersect',):
            if 'S' in vals: needs.add('eq')
            return vals[0]
        if op == 'histogram':
            if vals[0] == 'S': needs.add('eq')
            return 'R'
        if op == 'flatten':
            if vals[0] == 'S': needs.add('atom')
            return vals[0]
        if op in SEQ_T:
            return 'T' if vals[0] == 'S' else ('N' if vals[0] == 'LN' else 'X')
        if op == 'd_nth':
            return 'T' if vals[0] == 'S' else 'X'
        if op == 'length':
            return 'N'
        if op in ('d_take', 'd_drop'):
            if vals[1] == 'T': needs.add('num')
            return vals[0]
        if op in NUM_LIST:
            if vals[0] != 'LN': needs.add('num'); return 'T'       # only pure structural numbers are safe
            return 'N'
        if op in NUM_SEQ:
            if vals[0] != 'LN': needs.add('num')
            return 'LN' if op != 'd_nsort' else vals[0]
        if op in ARITH or op in UNARY_NUM or op == 'd_gt':
            if 'T' in vals: needs.add('num')
            res = 'T' if 'T' in vals else 'N'
            return 'B' if op in ('d_gt', 'd_even') else res
        if op == 'equal':
            if 'T' in vals or 'S' in vals: needs.add('eq')
            return 'B'
        if op == 'concat':
            return 'S' if 'S' in vals else ('LN' if vals == ['LN', 'LN'] else 'L')
        if op in ('zip', 'pair', 'adjacent'):
            return 'L'
        if op == 'd_single':
            return 'S' if vals[0] == 'T' else 'LN'
        if op == 'd_cons':                                   # any list built from the sequence keeps its elements
            return 'S' if 'S' in vals or 'T' in vals else 'LN'
        if op == 'd_snoc':
            return 'S' if 'S' in vals or 'T' in vals else 'LN'
        if op in ('d_ifn', 'd_ifl'):
            a, b = vals[1], vals[2]
            return a if a == b else ('T' if 'T' in (a, b) else 'X')
        needs.add('unknown')
        return 'X'
    out = ev(p, 'S')
    if out == 'T':
        needs.add('num')            # the kernel declares element extractors (d_head, d_last, d_nth) number-typed
    return out, needs


def generalized(p, origin_values, lib=None):
    """The procedure's generalized record: needs, signature text, the original element type; the program unchanged."""
    out, needs = infer(p, lib)
    sig = 'Seq[T] -> ' + {'S': 'Seq[T]', 'T': 'T', 'N': 'Int', 'B': 'Bool', 'L': 'List', 'R': 'Record'}.get(out, '?')
    where = (' where T: ' + ', '.join(sorted(needs))) if needs else ''
    return {'program': p, 'needs': sorted(needs), 'out': out, 'type': sig + where, 'origin': element_type(origin_values)}


def compatible(rec, caps, task_type):
    if 'unknown' in rec['needs']:
        return rec['origin'] == task_type                     # unmodelled: only on the original element type
    return set(rec['needs']) <= caps


def library(rei):
    """Names a stored program may call: library entries, and CTX memories with their private dependencies."""
    lib = dict(rei.names()) if hasattr(rei, 'names') else {}
    ctx = getattr(rei, 'ctx', None)
    if ctx:
        for e in ctx.get('store', []):
            lib.setdefault('d_m' + e['id'][:10], e['program'])
            for n, b in (e.get('deps') or {}).items():
                lib.setdefault(n, b)
    return lib


CASES = {}


def procedures(rei):
    """Every acquired procedure with the element values it was learned on (stored solutions, memory corpus, lessons)."""
    out, seen = [], set()

    def add(p, cases, src):
        k = dump(p)
        if k in seen:
            return
        seen.add(k)
        out.append((p, [c['input'] for c in cases] + [c['output'] for c in cases], src))
        CASES[k] = cases
    for e in getattr(rei, 'pool', []) or []:
        if e.get('program') is not None:
            add(e['program'], e.get('cases', []), 'pool')
    for prog, cases in getattr(rei, '_cc', []) or []:
        add(prog, cases, 'corpus')
    for l in getattr(rei, '_les', []) or []:
        add(l['program'], l.get('examples', []), 'lesson')
    return out


def _charge(k, n=1):
    from rei import work
    m = work.active()
    if m is not None and n:
        m.charge(k, n)


def _clock():
    from rei import solver
    return solver.time.perf_counter()


def stage(rei, task, seconds):
    global LAST
    from rei.solver import ab_ctx
    t0 = _clock(); deadline = t0 + seconds
    vals = [c['input'] for c in task['cases']]
    caps, ttype = element_caps(vals), element_type(vals)
    st = {'caps': sorted(caps), 'type': ttype, 'considered': 0, 'compatible': 0, 'tried': 0, 'found': None,
          'cross_type': None, 'exhausted': False}
    LAST = st
    lib = library(rei)
    recs = []
    for p, origin, src in procedures(rei):
        st['considered'] += 1; _charge('retrieval')
        r = generalized(p, origin, lib)
        if compatible(r, caps, ttype):
            recs.append((r['origin'] != ttype, cosmos.size(p) if _ok_size(p) else 99, dump(p), r, src))
    recs.sort(key=lambda x: (x[0], x[1], x[2]))
    st['compatible'] = len(recs)
    STATS['tasks'] += 1
    with ab_ctx():
        for cross, _, _, r, src in recs[:MAX_TRIES]:
            if _clock() > deadline:
                st['exhausted'] = True; return None
            st['tried'] += 1
            try:
                if all(dump(cosmos.execute(r['program'], c['input'], {})) == dump(c['output']) for c in task['cases']):
                    st.update(found=r['type'], cross_type=cross, source=src, how='exact')
                    STATS['exact'] += 1; STATS['exact_cross_type'] += bool(cross)
                    return r['program']
            except ERR:
                continue
        if SWITCHES['partial']:                            # HOLE-1: partial reuse, signature-matching procedures first
            from rei import hole1
            from rei.abstract1 import signature
            sig = signature(task['cases'])
            order = []
            for cross, size, k, r, src in recs:
                oc = CASES.get(k)
                try:
                    same = oc is not None and signature(oc) == sig
                except ERR:
                    same = False
                order.append((not same, cross, size, k, r))
            order.sort(key=lambda z: z[:4])
            for _, cross, _, _, r in order:
                if _clock() > deadline:
                    st['exhausted'] = True; return None
                q, kinds = hole1.fill(r['program'], task, deadline, _clock, STATS)
                if q is not None:
                    st.update(found=r['type'], cross_type=cross, how='partial', holes=kinds)
                    STATS['partial'] += 1
                    for kd in kinds:
                        STATS['partial_by_kind'][kd] = STATS['partial_by_kind'].get(kd, 0) + 1
                    return q
    return None


def _ok_size(p):
    try:
        cosmos.size(p); return True
    except ValueError:
        return False


@contextlib.contextmanager
def installed(S=False, share=None, partial=False):
    global SHARE
    from rei import solver
    old = dict(SWITCHES), SHARE
    SWITCHES.update(S=S, partial=partial)
    if share is not None:
        SHARE = share
    saved = []
    if S:
        real_solve = solver.Rei._solve

        def _solve(self, task, seconds, offer=None):
            t0 = _clock()
            self._load_memory()
            p = stage(self, {'cases': task['cases']}, SHARE * seconds)
            if p is not None:
                def ok(cases, p=p):
                    from rei.solver import ab_ctx
                    with ab_ctx():
                        try:
                            return all(dump(cosmos.execute(p, c['input'], {})) == dump(c['output']) for c in cases)
                        except ERR:
                            return False
                return {'program': p, 'via': 'transfer0', 'ok': ok}
            return real_solve(self, task, max(0.0, seconds - (_clock() - t0)), offer)
        saved.append((solver.Rei, '_solve', real_solve)); solver.Rei._solve = _solve
    try:
        yield
    finally:
        for obj, attr, val in reversed(saved):
            setattr(obj, attr, val)
        SWITCHES.clear(); SWITCHES.update(old[0]); SHARE = old[1]


class plugin:
    """cross1 plugin (NAME=rei.transfer0:plugin): a context manager that switches TRANSFER-0 on (exact polymorphic
    reuse; partial=True adds HOLE-1 partial reuse), with stats() for its reuse counts. Options: partial, share."""

    def __init__(self, partial=True, share=None):
        self._cm = installed(S=True, share=share, partial=partial)

    def __enter__(self):
        for k in ('tasks', 'exact', 'exact_cross_type', 'partial', 'partial_tried'):
            STATS[k] = 0
        STATS['partial_by_kind'] = {}
        return self._cm.__enter__()

    def __exit__(self, *exc):
        return self._cm.__exit__(*exc)

    def stats(self):
        return {k: (dict(v) if isinstance(v, dict) else v) for k, v in STATS.items()}
