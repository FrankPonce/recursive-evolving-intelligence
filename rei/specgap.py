"""ASK-SPEC (design 3 of docs/research/when-to-ask.md): derive input/output specifications for a missing piece of a
failed task from REI's own pool. OBSERVATION ONLY and OFF by default: nothing in the solver imports this module, it
patches nothing, and it never runs inside a solve or under a work meter. The experiment runner calls it in its own
process after the solve run (experiments/ASK-SPEC/derive_run.py), so it cannot change what REI solves or is charged,
nor any process cache a later solve could read.

Pool: what REI herself can build on the visible inputs. Her bottom-up enumerator (exnihilo.search.Enumerator) runs to
level POOL_LEVEL inside her solve context (single-shot profile operators, her library entries as named operators); her
library entries applied to the input are added. Element functions come from her higher-order element pools.

Specs (each is a small set of input -> output pairs that a missing piece must satisfy; all from visible cases only):
  map     a pool value v with len(v_i) = len(y_i) on every case and an element-wise map v_i[k] -> y_i[k] that is a
          function across every position of every case, not the identity: a missing element function g with
          map(g, v) = y
  filter  y_i a proper-order subsequence of v_i on every case (and different on some), with the kept and dropped
          element values disjoint: a missing predicate p with filter(p, v) = y
  branch  y_i = v_i ++ B_i (v a proper prefix; or B_i ++ v_i, a suffix), or y_i = v_i (+) B_i element-wise for (+) in
          {+, -}: a missing branch with x_i -> B_i
A spec is DERIVED (counted) when it has at least MIN_DISTINCT distinct input points and REI's own pool does not satisfy
it (no element function / predicate in her pools fits a map / filter spec; no pool value equals a branch's B). An owned
spec is recorded separately: it says the missing piece is something she has, so search reach, not a concept, is short.
Every spec is given at list level (u_i -> w_i per case) for the custodian's check; map and filter specs also give their
element-level pairs.
"""
from __future__ import annotations

import contextlib
import json

from rei import engine as _engine  # noqa: F401  (puts engine/ on sys.path)

POOL_LEVEL = 2          # every dev592 failure completed bidir level 2 at work 10 s (FAILURE-PROFILER)
POOL_CAP = 6000         # pool values examined per task
MIN_DISTINCT = 4        # distinct input points a spec needs to count
MAX_SPECS = 20          # specs kept per task (most distinct points first, then smallest source program)


def _dump(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':'))


def pool(rei, task, level=POOL_LEVEL, cap=POOL_CAP):
    """[(program, [value per visible case])] REI can build on the visible inputs, and her element pools."""
    from exnihilo import search
    from exnihilo.cosmos import IDENT, execute
    xs = [c['input'] for c in task['cases']]
    out, seen = [], set()
    with contextlib.ExitStack() as st:
        _enter(st, rei, task)
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}, [])
        e.run(1e9, max_level=level)                      # level-capped, so deterministic; wall time is irrelevant here
        progs = [IDENT] + [t['program'] for t in e.trials]
        progs += [[n, list(IDENT)] for n in sorted(rei.names())]
        for p in progs:
            if len(out) >= cap:
                break
            try:
                vals = [execute(p, x, {}) for x in xs]
            except Exception:  # noqa: BLE001
                continue
            k = _dump(vals)
            if k not in seen:
                seen.add(k); out.append((p, vals))
        pools = dict(e.pools or {})
        elem = {'num': [F for (fin, fout), items in pools.items() if fin == 'number' for F, _ in items]}
        # element functions and predicates are tested later inside the same operator context
        return out, _make_owned(elem['num'], execute)


def _enter(st, rei, task):
    """REI's solve context, entered as Rei.solve does: TEACH outside the profile, then the profile, her named library
    entries and the substrate her components run in."""
    from rei import defaults, solver
    st.enter_context(defaults.teach_ctx(rei, task))
    st.enter_context(defaults.solve_ctx(rei, task))
    st.enter_context(rei._named())
    st.enter_context(solver.ab_ctx())


def _make_owned(funcs, execute):
    def fits_pairs(pairs, want_bool=False):
        for F in funcs:
            try:
                if all(_eq(execute(F, a, {}), b) for a, b in pairs):
                    return True
            except Exception:  # noqa: BLE001
                continue
        return False
    return fits_pairs


def _eq(a, b):
    return _dump(a) == _dump(b)


def _is_subseq(small, big):
    it = iter(big)
    return all(any(_eq(s, b) for b in it) for s in small)


def derive(task, pool_vals, owned_fits):
    """Specs for the missing piece, from the pool. Returns [spec dict]."""
    xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    if not all(isinstance(y, list) for y in ys):
        return []
    values = {_dump(v) for _, v in pool_vals}
    specs = []
    for p, v in pool_vals:
        if not all(isinstance(a, list) for a in v):
            continue
        # map
        if all(len(a) == len(b) for a, b in zip(v, ys)):
            fm, ok, ident = {}, True, True
            for a, b in zip(v, ys):
                for ea, eb in zip(a, b):
                    k = _dump(ea)
                    if k in fm and not _eq(fm[k][1], eb):
                        ok = False; break
                    fm[k] = (ea, eb); ident = ident and _eq(ea, eb)
                if not ok:
                    break
            if ok and not ident and fm:
                pairs = list(fm.values())
                specs.append(_spec('map', p, v, ys, len(pairs), owned_fits(pairs), elem=pairs))
        # filter
        if all(_is_subseq(b, a) for a, b in zip(v, ys)) and any(not _eq(a, b) for a, b in zip(v, ys)):
            kept, dropped = {}, {}
            for a, b in zip(v, ys):
                rest = list(b)
                for ea in a:
                    if rest and _eq(ea, rest[0]):
                        kept[_dump(ea)] = ea; rest.pop(0)
                    else:
                        dropped[_dump(ea)] = ea
            if kept and dropped and not (set(kept) & set(dropped)):
                pairs = [(k, True) for k in kept.values()] + [(d, False) for d in dropped.values()]
                specs.append(_spec('filter', p, v, ys, len(pairs), owned_fits(pairs), elem=pairs))
        # branch: concat prefix / suffix, element-wise + / -
        for side in ('prefix', 'suffix'):
            rem = []
            for a, b in zip(v, ys):
                if len(a) >= len(b):
                    rem = None; break
                if side == 'prefix' and all(_eq(x, y) for x, y in zip(a, b[:len(a)])):
                    rem.append(b[len(a):])
                elif side == 'suffix' and all(_eq(x, y) for x, y in zip(a, b[len(b) - len(a):])):
                    rem.append(b[:len(b) - len(a)])
                else:
                    rem = None; break
            if rem and len(rem) == len(ys):
                specs.append(_spec('branch', p, xs, rem, len({_dump(x) for x in xs}), _dump(rem) in values,
                                   how='concat-' + side))
        if all(len(a) == len(b) for a, b in zip(v, ys)) and all(isinstance(e, int) and not isinstance(e, bool)
                                                              for a, b in zip(v, ys) for e in a + b):
            for op in ('+', '-'):
                rem = [[(eb - ea) if op == '+' else (ea - eb) for ea, eb in zip(a, b)] for a, b in zip(v, ys)]
                if any(any(r) for r in rem):
                    specs.append(_spec('branch', p, xs, rem, len({_dump(x) for x in xs}), _dump(rem) in values,
                                       how='zip' + op))
    uniq = {}
    for sp in specs:                                     # several pool values can give the same spec: keep one
        k = _dump([sp['kind'], sp['list_pairs'], sp.get('element_pairs')])
        if k not in uniq or (sp['source_size'] or 99) < (uniq[k]['source_size'] or 99):
            uniq[k] = sp
    specs = sorted(uniq.values(), key=lambda s: (s['owned'], -s['distinct'], s['source_size'] or 99))
    return specs


def _spec(kind, p, us, ws, distinct, owned, elem=None, how=None):
    from exnihilo.cosmos import size
    try:
        sz = size(p)
    except Exception:  # noqa: BLE001
        sz = None
    s = {'kind': kind, 'how': how or kind, 'source_size': sz, 'distinct': distinct, 'owned': bool(owned),
         'counted': distinct >= MIN_DISTINCT and not owned, 'list_pairs': [[u, w] for u, w in zip(us, ws)]}
    if elem is not None:
        s['element_pairs'] = [[a, b] for a, b in elem]
    return s


def summarize(specs):
    """Per-task counts only (committable): no values."""
    c = {'specs': len(specs), 'counted': sum(s['counted'] for s in specs), 'owned': sum(s['owned'] for s in specs)}
    for k in ('map', 'filter', 'branch'):
        c[f'counted_{k}'] = sum(s['counted'] and s['kind'] == k for s in specs)
        c[f'owned_{k}'] = sum(s['owned'] and s['kind'] == k for s in specs)
    cs = [s['distinct'] for s in specs if s['counted']]
    c['best_distinct'] = max(cs) if cs else 0
    return c


def for_task(rei, task):
    """(per-task counts, the counted specs (at most MAX_SPECS) for the custodian, the owned specs count by kind)."""
    vals, owned_fits = pool(rei, task)
    with contextlib.ExitStack() as st:                  # element functions run in the pool's operator context
        _enter(st, rei, task)
        specs = derive(task, vals, owned_fits)
    counts = summarize(specs)
    counts['pool'] = len(vals)
    return counts, [s for s in specs if s['counted']][:MAX_SPECS]
