"""IE-2 execution table: relations between the organism's programs, read from one set of executions.

A candidate encoding E and a task with visible cases (x_c, y_c) give u_c = E(x_c), v_c = E(y_c). For programs p, q:
    the relation (p, q) HOLDS on the task  iff  p(u_c) == q(v_c) for every case, p(u_c) is defined everywhere,
                                              and p(u_c) is not the same value in every case.
IE-1's two engineer-written tests are the special cases (q, q) [`inv`] and (q, identity) [`sol`].

Programs are plain data: {'id', 'q': a base-language program or None (identity), 'view': None or {'id','spec','dir'}}.
A VIEW is an encoder or decoder (a primitive composition, e.g. an adopted representation) applied before q. A view may
instead carry a Python function 'fn' (hand-designed views of the control arms; always labelled as such). Views are
executed by the same trusted primitive code as candidates; a value outside the view's domain gives "undefined".

Engineering in this module (the engineer's, not acquired): one memo per (program, side, case); case-major evaluation
with early exit (a pair that fails on a case is dropped, and programs no surviving pair needs are not executed again);
constants removed by rule. Work is counted in deterministic units: COUNT['exec'] program executions, COUNT['enc']
encoder/decoder applications.
"""
import random
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from seed_eval import ERR  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2a1_build as B  # noqa: E402

COUNT = {'exec': 0, 'enc': 0}
IDENT = {'id': 'id', 'q': None, 'view': None}


def work(): return COUNT['exec'] + COUNT['enc']


def _generic(kind, n=12, seed=5):
    r = random.Random(seed); ls = [[r.randrange(6) for _ in range(r.randint(2, 7))] for _ in range(n)]
    return ls if kind == 'L' else [[[a, r.randrange(6)] for a in x] for x in ls]


def enumerate_programs(kind='L', level=1):
    """The organism's own programs of a level, enumerated on generic values of one kind ('L' integer lists, 'P' lists
    of pairs). Returns (programs, removed): a program whose output is the same DEFINED value on every generic value is
    removed by rule, because a constant cannot make a non-constant left side and matches only a constant one. A program
    that is merely undefined on this kind is kept: it may be defined on another kind of encoded value."""
    gen = _generic(kind); keep, removed = [], []
    with W.substrate():
        e = search.Enumerator({'t': {'train': gen, 'probe': gen}}); e.run(10 ** 9, max_level=level)
        for lv in range(1, level + 1):
            for q, _ in e.levels['t'].get(lv, []):
                outs = set()
                for g in gen:
                    try: outs.add(dump(execute(q, g, {})))
                    except ERR: outs.add(None)
                (removed if len(outs) == 1 and None not in outs else keep).append({'id': kind + ':' + dump(q), 'q': q, 'view': None})
    return keep, removed


def view(spec, direction, name=None):
    """An encoder ('f': B.encode) or decoder ('i': B.decode) of a primitive composition, as a program prefix."""
    return {'id': name or (direction + ':' + B.text(spec)), 'spec': spec, 'dir': direction}


def through(v, progs):
    """The programs of `progs` (and identity) applied after view v."""
    return [{'id': f"{p['id']}@{v['id']}", 'q': p['q'], 'view': v} for p in [IDENT] + [p for p in progs if p['q'] is not None]]


class Table:
    """Memoised program values on the two sides of a task's cases. Must be used inside W.substrate()."""
    def __init__(self, cases): self.cases = cases; self.memo = {}

    def val(self, p, side, c):
        k = (p['id'], side, c); m = self.memo
        if k in m: return m[k]
        z = self.cases[c][side]; v = p['view']
        if v is not None:
            vk = ('view', v['id'], side, c)
            if vk not in m:
                COUNT['enc'] += 1
                try: m[vk] = (True, v['fn'](z) if 'fn' in v else B.encode(v['spec'], z) if v['dir'] == 'f' else B.decode(v['spec'], z))
                except Exception: m[vk] = (False, None)             # outside the view's domain: undefined
            ok, z = m[vk]
            if not ok: m[k] = None; return None
        if p['q'] is None: out = dump(z)
        else:
            COUNT['exec'] += 1
            try: out = dump(execute(p['q'], z, {}))
            except ERR: out = None
        m[k] = out; return out

    def holds(self, left, right, pairs=None):
        """Ids (l, r) of the relations that hold. `pairs` (a set of id pairs) restricts the relations tested, and then
        only the programs they need are executed."""
        n = len(self.cases)
        if n < 2: return set()
        if pairs is not None:
            lp = {a for a, _ in pairs}; rp = {b for _, b in pairs}; left = [p for p in left if p['id'] in lp]; right = [p for p in right if p['id'] in rp]
        L = {p['id']: p for p in left}; R = {p['id']: p for p in right}; idx = {}
        for r in right:
            b = self.val(r, 1, 0)
            if b is not None: idx.setdefault(b, []).append(r['id'])
        alive = []
        for p in left:
            a = self.val(p, 0, 0)
            if a is not None: alive += [(p['id'], r) for r in idx.get(a, ()) if pairs is None or (p['id'], r) in pairs]
        for c in range(1, n):
            if not alive: break
            alive = [(a, b) for a, b in alive if self.val(L[a], 0, c) is not None and self.val(L[a], 0, c) == self.val(R[b], 1, c)]
        return {(a, b) for a, b in alive if len({self.val(L[a], 0, c) for c in range(n)}) > 1}


def encode_cases(tasks, enc):
    """[[(E(x), E(y)) per visible case] per task], or None if the encoding rejects a visible value."""
    out = []
    for t in tasks:
        try: out.append([(enc(c['input']), enc(c['output'])) for c in t['cases']])
        except V.Undecodable: return None
        COUNT['enc'] += 2 * len(t['cases'])
    return out


def counts(tasks, enc, families, pairs=None):
    """{(family, left id, right id): number of tasks on which the relation holds}, or None if the encoding rejects a
    value. families: {name: (left programs, right programs)}. pairs: optional {family: set of (left id, right id)}."""
    T = encode_cases(tasks, enc)
    if T is None: return None
    out = {}
    for cs in T:
        tb = Table(cs)
        for name, (left, right) in families.items():
            if pairs is not None and not pairs.get(name): continue
            for a, b in tb.holds(left, right, None if pairs is None else pairs[name]): out[(name, a, b)] = out.get((name, a, b), 0) + 1
    return out


def gains(c, raw): return {k: v - raw.get(k, 0) for k, v in c.items() if v != raw.get(k, 0)} | {k: -v for k, v in raw.items() if k not in c}
