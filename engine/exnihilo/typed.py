"""Row-element higher-order operators and construction guided by observed fine kinds (docs/INVENTION_ENGINE.md 34.1;
sprint steps S1 and S2). Default off; nothing pinned is edited (search.py, cosmos.py, substrates.py).

S1  `installed()` adds three higher-order operators whose element is a LIST (a row): e_map (row -> row), e_mapn
    (row -> number), e_filter (row -> bool), with runtime element checks. Their bodies come from count-built,
    deterministic pools enumerated over a fixed sample of small integer rows (search.make_pools_count's method; the
    pinned search.py builds pools for number elements only).
S2  `TypedEnumerator` records each new behaviour's observed fine kind (its outputs on the visible inputs) and skips,
    while building candidates, argument combinations whose observed fine kind cannot fit the operator. Skips counted.
"""
import contextlib
import random
import time

from . import cosmos, pulsar, search, strict, traces
from .cosmos import IDENT
from .genesis import _ctx, _inputs

ROW_OPS = ('e_map', 'e_mapn', 'e_filter')
NUMERIC_LIST_OPS = ('sum', 'delta', 'd_max', 'd_min', 'd_product')
# S2-v2 (34.3): element operators whose result is declared 'number' are valid only on lists of numbers
NUMERIC_LIST_OPS_V2 = NUMERIC_LIST_OPS + ('d_head', 'd_last', 'd_nth')
S2_VERSION = ['v1']
_ROW_POOLS = {}; ROW_POOL_COST = {}
COUNTS = {'skipped_constructions': 0}


def _need_row(e):
    if not isinstance(e, list): raise ValueError('row element required')
    return e


def _e_map(f, x): return [f(_need_row(e)) for e in x]


def _e_mapn(f, x):
    out = []
    for e in x:
        v = f(_need_row(e))
        if type(v) not in (int, float): raise ValueError('row body must return a number')
        out.append(v)
    return out


def _e_filter(f, x): return [e for e in x if f(_need_row(e)) is True]


SPECS = {'e_map': ('list', 'list', ('list',), 'list', _e_map), 'e_mapn': ('list', 'number', ('list',), 'list', _e_mapn),
         'e_filter': ('list', 'bool', ('list',), 'list', _e_filter)}


@contextlib.contextmanager
def installed():
    added = []
    for name, spec in SPECS.items():
        if name in cosmos.HIGHER or name in cosmos.OPS: raise ValueError('name taken')
        cosmos.HIGHER[name] = spec; added.append(name)
    try: yield
    finally:
        for name in added: cosmos.HIGHER.pop(name, None)


def sample_rows(n=40, seed=3401):
    rng = random.Random(seed); rows = [[], [0], [5, 5]]
    while len(rows) < n:
        r = [rng.randint(0, 9) for _ in range(rng.randint(1, 8))]
        if r not in rows: rows.append(r)
    return rows


def row_pools(cap=None, max_ops=3):
    """Bodies over rows for (list, list), (list, number), (list, bool): count-capped, deterministic, once per process."""
    cap = cap or max(pulsar.POOL['cap'], 1500); key = (cap, tuple(sorted(cosmos.OPS)))
    if key in _ROW_POOLS: return _ROW_POOLS[key]
    t0 = time.perf_counter(); rows = sample_rows()
    mini = search._CappedMini({'e': {'train': rows, 'probe': rows[:3]}}, no_higher=True); mini.cap = cap
    try: mini.run(1e9, max_level=max_ops)
    except search._PoolCap: pass
    pools = {(('list', fout)): [(q, lvl) for lvl, items in sorted(mini.levels['e'].items()) if lvl >= 1 for q, k in items if k == fout]
             for fout in ('list', 'number', 'bool')}
    _ROW_POOLS[key] = pools; ROW_POOL_COST[key] = time.perf_counter() - t0
    return pools


def fine_kind(v, depth=0):
    if type(v) is bool: return 'bool'
    if type(v) in (int, float): return 'number'
    if isinstance(v, list):
        if not v or depth >= 3: return 'list'
        ks = {fine_kind(e, depth + 1) for e in v}
        return f'list<{ks.pop()}>' if len(ks) == 1 else 'list'
    if isinstance(v, dict): return 'undefined' if v.get('__undefined__') else 'record'
    return cosmos.kind(v)


def fine_kind_of_outputs(outs):
    ks = {fine_kind(o) for o in outs}
    if S2_VERSION[0] == 'v2' and len(ks) > 1 and 'list' in ks:         # S2-v2: an empty list fits any list<...> kind
        rest = ks - {'list'}
        if len(rest) == 1 and next(iter(rest)).startswith('list<'): return rest.pop()
    return ks.pop() if len(ks) == 1 else 'mixed'


def _fits(op, idx, fk):
    """Can an argument of observed fine kind fk fill slot idx of op? Unknown or mixed kinds are allowed."""
    if fk in (None, 'mixed', 'list'): return True
    if op in cosmos.HIGHER:
        if op in ROW_OPS: return fk.startswith('list<list')
        return not fk.startswith('list<list')                              # number-element maps and filters
    spec = cosmos.OPS.get(op)
    if spec is None: return True
    want = spec[0][idx] if idx < len(spec[0]) else '*'
    if want == 'number': return fk == 'number'
    if op in (NUMERIC_LIST_OPS_V2 if S2_VERSION[0] == 'v2' else NUMERIC_LIST_OPS): return fk == 'list<number>'
    return True


class TypedEnumerator(traces.TracingEnumerator):
    prune = True

    def arm(self, task):
        super().arm(task); self.fk = {id(IDENT): fine_kind_of_outputs(_inputs(task))}

    def _observe(self, r, q, lvl, key):
        if key not in self.seen[r]:
            import json
            self.fk[id(q)] = fine_kind_of_outputs(json.loads(key))
        super()._observe(r, q, lvl, key)

    def _gen(self, r, lvl):
        for q in super()._gen(r, lvl):
            if self.prune and isinstance(q, list) and q and isinstance(q[0], str):
                op = q[0]; args = q[2:] if op in cosmos.HIGHER else q[1:]; off = 0 if op not in cosmos.HIGHER else 0
                if not all(_fits(op, i + off, self.fk.get(id(a))) for i, a in enumerate(args)):
                    COUNTS['skipped_constructions'] += 1; continue
            yield q


def search_typed(g, task, seconds=None, cands=None, prune=True, strict_version='strict-v1', s2='v1', folds=False):
    """Forward search with row operators (S1), fine-kind pruning (S2, if prune) and strict runtime checks."""
    S2_VERSION[0] = s2
    from . import folds as _folds
    with _ctx(g.state['substrate']), installed(), (_folds.installed() if folds else contextlib.nullcontext()), (strict.installed(strict_version) if strict_version else contextlib.nullcontext()):
        xs = _inputs(task); e = TypedEnumerator({'t': {'train': xs, 'probe': xs}}); e.prune = prune
        e.run(0.0); e.pools = {**e.pools, **row_pools()}; e.run(0.0); e.arm(task)
        e.exhausted = None; t0 = time.perf_counter()
        try: p = e.slice(seconds=seconds, cands=cands)
        except MemoryError: p = None; e.exhausted = 'memory'
        e.wall = time.perf_counter() - t0
    return p, e
