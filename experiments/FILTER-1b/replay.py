"""FILTER-1b replay (PLAN.md): how much enumeration work would an argument lookup save, and does it lose anything? The solver is
not changed: every task is solved as usual (single-shot profile, work budget, Python reference), its enumerators are recorded, and
the lookup is replayed on them after the solve.

    python replay.py run OUT --tasks all.jsonl --secs 10 --workers N      one row per task in OUT/rows-w<k>.jsonl
    python replay.py verdict OUT --expect N [--unit-ok 1]                 the frozen GO tests (exit 0 = GO for FILTER or REJOIN, 3 = NO GO for both, 1 = invalid)

The lookup (class Lookup): for one operator and one level, the argument combinations that can give the target. Arguments are grouped
by their value on ONE example, the operator is evaluated once per distinct value tuple of that example, only the groups that give the
target survive, and only those are split by the next example. No property of any operator is assumed: the test is the operator itself,
so it is exact, and a new operator needs nothing. Survivors are checked by the normal evaluation."""
import argparse
import collections
import json
import math
import multiprocessing as mp
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))

SUBS = 400                     # decompose.synthesize reads this many of the smallest subprograms
PLANTED = 2                    # planted targets per recorded search
SETS = ('dev592', 'dev83', 'SM55')
GO_LEVEL, GO_REACH, MIN_INGREDIENTS, PRICE = 0.25, 5, 1000, 3       # PRICE: the level test counts the lookup at three times its price
GO_FACTOR, GO_REJOIN = 5.0, 5


class Cap(Exception):
    pass


# ---- the kernel's operator tables, as they were when a search ran ----------------------------------------------------
DICTS = ('OPS', 'HIGHER', 'PRECHECK', 'PRECHECKS')
SCALARS = ('MAX_NODES', 'MAX_DEPTH', 'MAX_ITEMS', 'MAX_VALUE_BYTES', 'MAX_TEXT', 'MAX_KEY', 'FUEL', 'ELEM_CHARGE')


def snapshot():
    from exnihilo import cosmos
    return {n: dict(getattr(cosmos, n)) for n in DICTS}, {n: getattr(cosmos, n) for n in SCALARS}


class restored:
    def __init__(self, snap): self.snap = snap

    def _put(self, snap):
        from exnihilo import cosmos
        for n, d in snap[0].items():
            t = getattr(cosmos, n); t.clear(); t.update(d)
        for n, v in snap[1].items(): setattr(cosmos, n, v)

    def __enter__(self): self.old = snapshot(); self._put(self.snap)
    def __exit__(self, *a): self._put(self.old)


# ---- the lookup ------------------------------------------------------------------------------------------------------
class Lookup:
    """Entries (program, kind, level, values) of one finished search. `units` counts what the lookup would be charged:
      value index     'retrieval' per entry and example, once, when that example is first needed
      one test        'generated' + the node visits of this evaluation + 'executed' / number of examples (an execution of one example)
      everything else 'structural' per group member moved and per remembered result read
      a survivor      the full price of a candidate (generated + executed + its node visits on all examples)"""

    def __init__(self, enum, r='t'):
        from rei import work as W
        self.R = {k: round(v * W.SCALE) for k, v in W.RATES.items()}
        self.e, self.r = enum, r; self.vc = enum._vc[r]; self.k = len(enum.worlds[r]['train'])
        self.units = 0; self.cap = None; self.evals = 0; self.combos = 0
        self.vid = [{} for _ in range(self.k)]; self.names = [{} for _ in range(self.k)]; self.values = [[] for _ in range(self.k)]
        self.memo = {}; self.fmemo = {}; self.keep = []

    def charge(self, name, n=1):
        self.units += self.R[name] * n
        if self.cap is not None and self.units > self.cap: raise Cap()

    def value(self, i, q):
        """Number of q's value on example i (None: undefined, so no operator over q is defined there)."""
        got = self.vid[i].get(id(q), -1)
        if got != -1: return got
        from exnihilo import pulsar
        from exnihilo.cosmos import dump
        self.charge('retrieval'); v = self.vc[id(q)][1][i]
        if v is pulsar.ERRV: n = None
        else:
            d = dump(v); n = self.names[i].get(d)
            if n is None: n = self.names[i][d] = len(self.values[i]); self.values[i].append(v)
        self.vid[i][id(q)] = n; return n

    def _body(self, F, x):
        """F on one element, remembered: its node visits are charged once per distinct element."""
        from exnihilo import cosmos, pulsar
        k = (id(F), cosmos.dump(x)); got = self.fmemo.get(k)
        if got is None:
            box = [cosmos.FUEL]
            try: got = (True, pulsar._ev(F, x, None, box, 1, {}))
            except pulsar.CAUGHT: got = (False, None)
            self.fmemo[k] = got; self.charge('visits_logical', max(1, cosmos.FUEL - box[0]))
        else: self.charge('structural')
        if not got[0]: raise ValueError('body')
        return got[1]

    def test(self, op, i, vals, want):
        """Does op give the target of example i on these argument values (numbers from value(); a body stands for itself)?"""
        k = (op, i, vals); got = self.memo.get(k)
        if got is not None: self.charge('structural'); return got
        from exnihilo import cosmos, pulsar
        self.evals += 1; self.units += self.R['executed'] // self.k; self.charge('generated'); V = self.values[i]
        try:
            if isinstance(op, tuple):                                 # a macro: a one-hole program applied to the value
                box = [cosmos.FUEL]
                try: out = pulsar._ev(self.macros[op[1]][1], V[vals[0]], None, box, 0, {})
                finally: self.charge('visits_logical', max(1, cosmos.FUEL - box[0]))
            elif op in cosmos.HIGHER:
                self.charge('visits_logical'); F = self.bodies[vals[0]]
                out = cosmos.HIGHER[op][4](lambda x: self._body(F, x), *[V[v] for v in vals[1:]])
            else:
                self.charge('visits_logical'); args = [V[v] for v in vals]
                if cosmos.PRECHECK and op in cosmos.PRECHECK: cosmos.PRECHECK[op](*args)
                out = cosmos.OPS[op][2](*args)
            pulsar._bnd(out); ok = cosmos.dump(out) == want[i]
        except pulsar.CAUGHT: ok = False
        self.memo[k] = ok; return ok

    def splits(self, op, lvl, levels):
        """The argument lists the enumerator combines for `op` at level lvl (search.Enumerator._gen), one tuple per level split."""
        from exnihilo import cosmos
        def pool(l, kind): return [q for q, k in levels.get(l, []) if kind in ('*', k)] if l >= 0 else []
        if isinstance(op, tuple):
            mk, _, _, mc = self.macros[op[1]]
            yield ([q for q, k in levels.get(lvl - mc, []) if k == mk],); return
        cost = self.e.op_cost.get(op, 1)
        if op in cosmos.HIGHER:
            fin, fout, args, _, _ = cosmos.HIGHER[op]; by = {}
            for F, fo in self.e.pools.get((fin, fout), []): by.setdefault(fo, []).append(F)
            for fo, Fs in sorted(by.items()): yield (Fs, pool(lvl - cost - fo, args[0]))
            return
        ins = cosmos.OPS[op][0]; rest = lvl - cost
        if len(ins) == 1: yield (pool(rest, ins[0]),)
        elif len(ins) == 2:
            for a in range(rest): yield (pool(a, ins[0]), pool(rest - a, ins[1]))
        elif len(ins) == 3:
            for a in range(rest):
                for b in range(rest - a): yield (pool(a, ins[0]), pool(b, ins[1]), pool(rest - a - b, ins[2]))

    def ops(self):
        from exnihilo import cosmos
        self.macros = self.e.macros
        return ([o for o, s in sorted(cosmos.OPS.items()) if len(s[0]) == 1] + [('macro', j) for j in range(len(self.macros))]
                + [o for o, s in sorted(cosmos.OPS.items()) if len(s[0]) in (2, 3)] + ([] if self.e.no_higher else sorted(cosmos.HIGHER)))

    def _parts(self, op, i, rect):
        from exnihilo import cosmos
        out = []
        for j, g in enumerate(rect):
            by = {}
            if j == 0 and not isinstance(op, tuple) and op in cosmos.HIGHER:
                for F in g: self.bodies[id(F)] = F; by[id(F)] = [F]
            else:
                for q in g:
                    v = self.value(i, q)
                    if v is not None: by.setdefault(v, []).append(q)
            self.charge('structural', len(g)); out.append(by)
        return out

    def find(self, op, lvl, want, order, levels):
        """Programs [op, ...] of level lvl whose value is want[i] on every example i."""
        import itertools
        from exnihilo.cosmos import substitute
        self.bodies = getattr(self, 'bodies', {}); self.macros = self.e.macros; hits = []
        for rect0 in self.splits(op, lvl, levels):
            n = 1
            for g in rect0: n *= len(g)
            self.combos += n
            if not n: continue
            rects = [rect0]
            for i in order:
                nxt = []
                for rect in rects:
                    parts = self._parts(op, i, rect)
                    for vals in itertools.product(*parts):
                        if self.test(op, i, vals, want): nxt.append(tuple(parts[j][v] for j, v in enumerate(vals)))
                rects = nxt
                if not rects: break
            for rect in rects:
                for args in itertools.product(*rect):
                    q = substitute(self.macros[op[1]][1], args[0]) if isinstance(op, tuple) else [op, *args]
                    self.keep.append(q); hits.append(q)
        return hits

    def confirm(self, q, want):
        """The normal evaluation of a survivor, at the normal price."""
        from exnihilo import pulsar
        try: _, dumps, _, vis = pulsar.evaluate_dumps(q, self.e._inp[self.r], self.vc)
        except pulsar.CAUGHT: self.charge('generated'); return False
        self.charge('generated'); self.charge('executed'); self.charge('visits_logical', sum(vis))
        return dumps == want


def order_of(want):
    """Examples with the longest target first: a short target ([], 0) is met by many wrong combinations."""
    return sorted(range(len(want)), key=lambda i: (-len(want[i]), i))


# ---- recording -------------------------------------------------------------------------------------------------------
class Search_:
    """One recorded enumerator: per run segment and level, its generated candidates (program, units, key or None)."""
    def __init__(self, e, stage): self.e, self.stage, self.seg, self.log, self.snap, self.used_at, self.witnesses = e, stage, 0, {}, None, 0, None


class Recorder:
    """Watches search.Enumerator inside rei.work.work_mode. Records only; no charge, no decision changes."""

    def __init__(self, meter): self.m = meter; self.s = {}; self.stage = ['other']; self.body = 0; self.undo = []

    def _patch(self, obj, name, new): self.undo.append((obj, name, getattr(obj, name))); setattr(obj, name, new)

    def _staged(self, obj, name, label):
        real = getattr(obj, name); stage = self.stage

        def f(*a, **k):
            stage.append(label or a[0])
            try: return real(*a, **k)
            finally: stage.pop()
        self._patch(obj, name, f)

    def of(self, e):
        s = self.s.get(id(e))
        if s is None:
            s = self.s[id(e)] = Search_(e, self.stage[-1])
            real = e._observe

            def observe(r, q, lvl, key): s.key = key; return real(r, q, lvl, key)
            e._observe = observe
        return s

    def __enter__(self):
        from exnihilo import backward, decompose, genesis, reasoning, search
        from rei import compose1, solver
        rec, m = self, self.m
        self._staged(reasoning, 'run', None); self._staged(solver.Rei, '_bidir', 'bidir'); self._staged(compose1, 'stage', 'compose1')
        bi = genesis.Genesis._backward_in
        rt, rr, bt, sy = search.Enumerator._try, search.Enumerator.run, backward.build_table, decompose.synthesize

        def _try(e, r, q, lvl):
            if type(e).__name__ == '_CappedMini': return rt(e, r, q, lvl)            # pools: never charged
            u = m.units()
            if e.no_higher:
                try: return rt(e, r, q, lvl)
                finally: rec.body += m.units() - u
            s = rec.of(e); s.key = None
            if s.snap is None: s.snap = snapshot()
            try: return rt(e, r, q, lvl)
            finally: s.log.setdefault((s.seg, lvl), []).append((q, m.units() - u, s.key))

        def run(e, *a, **k):
            if type(e).__name__ != '_CappedMini' and not e.no_higher: rec.of(e).seg += 1
            return rr(e, *a, **k)

        def build_table(e, *a, **k):
            if id(e) in rec.s: rec.s[id(e)].used_at = rec.s[id(e)].seg
            return bt(e, *a, **k)

        def synthesize(task, e, *a, **k):
            s = rec.s.get(id(e))
            if s is not None and s.log:
                last = max(s.log)[1]
                if sum(len(v) for l, v in e.levels.get('t', {}).items() if l < last) < SUBS: s.used_at = s.seg
            return sy(task, e, *a, **k)
        def backward_in(g, task, e, *a, **k):
            if id(e) in rec.s and rec.s[id(e)].stage == 'bidir': rec.s[id(e)].witnesses = (snapshot(), list(g._runtime_witnesses()))
            return bi(g, task, e, *a, **k)
        self._patch(genesis.Genesis, '_backward_in', backward_in)
        self._patch(search.Enumerator, '_try', _try); self._patch(search.Enumerator, 'run', run)
        self._patch(backward, 'build_table', build_table); self._patch(decompose, 'synthesize', synthesize)
        return self

    def __exit__(self, *a):
        for obj, name, old in reversed(self.undo): setattr(obj, name, old)


def creditable(s):
    """Was the last level of this search read by nobody afterwards, except by the test against the target? Only then can a lookup
    replace it: bidir's continuation after its backward pass, macfac's and conceptgraph's searches, and decompose's forward search
    when its subprograms were already complete below that level. COMPOSE-1's and every other search count as used."""
    if s.used_at and s.used_at >= s.seg: return False
    if s.stage == 'bidir': return s.used_at > 0
    return s.stage in ('macfac-v1', 'conceptgraph-v1', 'decompose-v1')


def content(task):
    import hashlib
    return hashlib.sha256(json.dumps(task['cases'], sort_keys=True).encode()).hexdigest()[:16]


# ---- one task --------------------------------------------------------------------------------------------------------
def opname(op): return 'macro' if isinstance(op, tuple) else op


def replay(s, task, solved):
    from exnihilo import cosmos, pulsar
    from exnihilo.cosmos import dump
    e = s.e; seg, last = max(s.log); L = s.log[(seg, last)]
    out = {'stage': s.stage, 'last': last, 'cands': sum(map(len, s.log.values())), 'work': sum(c[1] for v in s.log.values() for c in v),
           'last_work': sum(c[1] for c in L), 'last_cands': len(L), 'done': getattr(e, 'done', 0) >= last, 'credit': creditable(s), 'repeated': 0}
    for (g, l), v in s.log.items():                      # a level started again from its beginning by a later run
        prev = max((len(w) for (g2, l2), w in s.log.items() if l2 == l and g2 < g), default=0)
        out['repeated'] += sum(c[1] for c in v[:prev])
    if 't' not in getattr(e, '_vc', {}): return dict(out, credit=False, skipped='no value cache')
    ytab = {}
    for c in task['cases']: ytab.setdefault(dump(c['input']), dump(c['output']))
    want = [ytab[dump(x)] for x in e.worlds['t']['train']]; order = order_of(want); levels = e.levels['t']
    with restored(s.snap):
        look = Lookup(e); ops = look.ops(); roots = {c[0][0] for c in L}
        covered = [o for o in ops if isinstance(o, tuple) or o in roots]

        def level(lk, l, some, want, order, levels=levels, table=None):
            hits = []
            for o in some:
                u, n, ev = lk.units, lk.combos, lk.evals
                got = lk.find(o, l, want, order, levels); ok = [q for q in got if lk.confirm(q, want)]; hits += ok
                if table is not None:
                    t = table.setdefault(opname(o), [0, 0, 0, 0, 0])
                    for j, x in enumerate((lk.combos - n, lk.evals - ev, len(got), len(ok), lk.units - u)): t[j] += x
            return hits
        done = {}
        for (g, l), v in s.log.items(): done[l] = max(done.get(l, 0), len(v))
        out['generated'] = {l: n for l, n in done.items() if l < last}               # completed levels, for the growth g
        out['size'] = sum(math.prod(map(len, x)) for o in ops for x in look.splits(o, last, levels))   # the whole last level
        price = out['last_work'] / len(L)                                               # mean charge of one candidate of this level
        cards = Cards(look, levels, last, L, price); out['cards'] = []
        table = {}; out['earlier_hits'] = 0
        full = {l: v for (g, l), v in sorted(s.log.items(), key=lambda x: len(x[1])) if l < last}      # each completed level once
        out['level_work'] = {l: sum(c[1] for c in v) for l, v in full.items()}; out['level_query'] = {}
        for l in range(1, last):
            u = look.units; out['earlier_hits'] += len(level(look, l, ops, want, order)); out['level_query'][l] = look.units - u
        out['query_earlier'] = look.units; q0 = look.units
        hits = level(look, last, covered, want, order, table=table); out['query_last'] = look.units - q0; out['table'] = table
        if hits: out['cards'].append(cards.score(covered, want, hits))
        for o, t in table.items():                       # what the enumerator paid for the same operator at this level
            t.append(0)
        for q, u, _ in L:
            t = table.get(q[0]) or table.get('macro')
            if t is not None: t[5] += u
        # true ingredients: every candidate the enumerator really ran at this level with the wanted behavior must be among the hits
        ykey = '[' + ','.join(want) + ']'; real = {dump(q) for q, _, k in L if k == ykey}
        lost = real - {dump(q) for q in hits}; out['real'] = len(real); out['lost'] = len(lost); out['lost_example'] = sorted(lost)[:2]
        # planted targets: behaviors this level really found, each looked up as if it were the task's target
        news = [q for q, k in levels.get(last, []) if id(q) in look.vc]; out['planted'] = out['planted_ingredients'] = out['planted_lost'] = 0
        by = collections.defaultdict(set)
        for q, _, k in L: by[k].add(dump(q))
        for j in range(PLANTED):
            if j >= len(news): break
            q = news[(2 * j + 1) * len(news) // (2 * PLANTED)]; _, dumps, _, _ = pulsar.evaluate_dumps(q, e._inp['t'], look.vc)
            if any('__undefined__' in d for d in dumps): continue
            lk = Lookup(e); lk.vid, lk.names, lk.values = look.vid, look.names, look.values
            true = by.get('[' + ','.join(dumps) + ']', set())
            ph = level(lk, last, covered, dumps, order_of(dumps)); got = {dump(p) for p in ph}
            c = cards.score(covered, dumps, ph)
            lx = Lookup(e)                                 # the exact lookup's work until its first hit: same target, same operators
            for o in covered:
                if level(lx, last, [o], dumps, order_of(dumps)): break
            out['cards'].append(dict(c, exact=lx.units))
            out['planted'] += 1; out['planted_ingredients'] += len(true); out['planted_lost'] += len(true - got)
            if true - got: out['lost_example'] += sorted(true - got)[:2]
        # reach: could the work of this level have bought the answer instead? (A) the whole level by lookup; (B) then half of the
        # level's enumeration, and a lookup one level deeper over it. Both together may spend only what the level really cost.
        if out['credit'] and not solved:
            lk = Lookup(e); lk.cap = out['last_work']; found = None; hidden = task.get('hidden') or []

            def cost(o, l, lv): return sum(math.prod(map(len, r)) for r in lk.splits(o, l, lv))
            half, pay = L[:len(L) // 2], 0; ids = set()
            for q, u, _ in half: ids.add(id(q)); pay += u
            deeper = {**{l: v for l, v in levels.items() if l < last}, last: [(q, k) for q, k in levels.get(last, []) if id(q) in ids]}
            try:
                for l in range(1, last): level(lk, l, ops, want, order)
                for step, l, lv in (('A', last, levels), ('B', last + 1, deeper)):
                    if step == 'B': lk.units += pay
                    todo = {o: cost(o, l, lv) for o in ops}; total = sum(todo.values()); seen = 0; out['covered' + step] = 0.0
                    for o in sorted(ops, key=todo.get):
                        got = level(lk, l, [o], want, order, lv)
                        seen += todo[o]; out['covered' + step] = round(seen / max(1, total), 4)
                        if got: found = (step, opname(o), min(got, key=lambda q: (cosmos.size(q), dump(q)))); break
                    if found: break
                    if step == 'A': out['need'] = lk.units              # work to compare the whole last level with the target
            except Cap: pass
            if found:
                def right(cases):
                    for c in cases:
                        try:
                            if dump(cosmos.execute(found[2], c['input'], {})) != dump(c['output']): return False
                        except Exception: return False  # noqa: BLE001
                    return True
                out['reach'] = {'step': found[0], 'op': found[1], 'program': dump(found[2]), 'visible': right(task['cases']),
                                'valid': bool(hidden) and right(hidden)}
    return out


# ---- operator cards (experiments/SMALL-GUIDE/cards.py), deferring form ---------------------------------------------------
_CARDS = {}


def _cards():
    if 'module' not in _CARDS:
        import importlib.util
        sp = importlib.util.spec_from_file_location('operator_cards', ROOT / 'experiments' / 'SMALL-GUIDE' / 'cards.py')
        _CARDS['module'] = importlib.util.module_from_spec(sp); sp.loader.exec_module(_CARDS['module'])
    return _CARDS['module']


def card_of(op):
    """The operator's card, mined once per process (uncharged, like the body pools). Higher-order operators, macros and operators
    of other kinds have none: nothing is deferred."""
    from exnihilo import cosmos
    if isinstance(op, tuple) or op not in cosmos.OPS or len(cosmos.OPS[op][0]) > 2: return None
    ins, out, fn = cosmos.OPS[op]; key = (op, tuple(ins), out)
    if key not in _CARDS:
        c = _cards().mine(fn, ['list' if k == '*' else k for k in ins], out, op)
        _CARDS[key] = c if any(c['slots']) or c['joint'] or c['image'] else None
    return _CARDS[key]


class Cards:
    """One recorded last level in the cards' order: per operator the combinations its card allows, and, when all operators are
    through, the deferred ones in today's order. Every candidate pays today's mean price; one relation on one example pays 'structural'."""

    def __init__(self, look, levels, last, L, price): self.look, self.levels, self.last, self.L, self.price = look, levels, last, L, price

    def _allowed(self, card, slot, q, ys):
        k = (id(q),)
        for rel in card['slots'][slot]:
            got = self.mask.get((rel, *k))
            if got is None:
                got = True
                for v, y in zip(self.look.vc[id(q)][1], ys):
                    self.units += self.look.R['structural']
                    if _cards().holds(rel, v, y) is False: got = False; break
                self.mask[(rel, *k)] = got
            if not got: return False
        return True

    def _pair(self, card, need, b):
        J = _cards().JOINT
        if need is None: return False
        for j, req in need.items():
            of = J[j][0]
            for r, v in zip(req, self.look.vc[id(b)][1]):
                if r is not None and isinstance(v, list) == (of is len) and of(v) != r: return False
        return True

    def defers(self, op, args, ys):
        card = card_of(op); self.mask = {}; self.units = 0
        if card is None: return False
        if not _cards().possible(card, ys) or not all(self._allowed(card, j, a, ys) for j, a in enumerate(args)): return True
        return bool(len(args) == 2 and card['joint'] and not self._pair(card, _cards().partner(card, self.look.vc[id(args[0])][1], ys), args[1]))

    def score(self, ops, want, hits):
        """Work until the first true ingredient under the cards, and today; how many true ingredients the cards defer."""
        from exnihilo import pulsar
        from exnihilo.cosmos import dump
        ys = [json.loads(w) for w in want]; self.mask = {}; self.units = 0; R = self.look.R; C = _cards()
        true = {dump(q) for q in hits}; first = None; run = combos = 0; deferred = []
        ok = lambda q: not any(v is pulsar.ERRV for v in self.look.vc[id(q)][1])  # noqa: E731
        for op in ops:
            card = card_of(op); mine = [q for q in hits if not isinstance(op, tuple) and q[0] == op]
            if card is None:
                n = sum(math.prod(map(len, r)) for r in self.look.splits(op, self.last, self.levels))
                run += n; combos += n
                if mine and first is None: first = (opname(op), run * self.price + self.units)
                continue
            possible = C.possible(card, ys); kept = set()
            for rect in self.look.splits(op, self.last, self.levels):
                combos += len(rect[0]) * (len(rect[1]) if len(rect) == 2 else 1)
                if not possible: continue
                A = [q for q in rect[0] if ok(q) and self._allowed(card, 0, q, ys)]
                if len(rect) == 1: run += len(A); kept |= {(id(q),) for q in A}; continue
                B = [q for q in rect[1] if ok(q) and self._allowed(card, 1, q, ys)]
                if not card['joint']: run += len(A) * len(B); kept |= {(id(a), id(b)) for a in A for b in B if mine}; continue
                memo = {}
                for a in A:
                    need = C.partner(card, self.look.vc[id(a)][1], ys); self.units += R['structural'] * len(ys)
                    k = None if need is None else tuple(sorted(need.items()))
                    if k not in memo: memo[k] = [b for b in B if self._pair(card, need, b)]; self.units += R['structural'] * len(B)
                    run += len(memo[k]); kept |= {(id(a), id(b)) for b in memo[k] if mine}
            here = [q for q in mine if tuple(id(x) for x in q[1:]) in kept]; deferred += [dump(q) for q in mine if q not in here]
            if here and first is None: first = (opname(op), run * self.price + self.units)
        today = 0; key = '[' + ','.join(want) + ']'; hit = None
        for q, u, k in self.L:
            today += u
            if k == key: hit = today; break
        total = run * self.price + self.units
        return {'op': first[0] if first else None, 'cards': first[1] if first else total + (hit or today), 'today': hit, 'ingredients': len(true),
                'deferred': len(deferred), 'example': deferred[:2], 'allowed': run, 'combos': combos}


# ---- REJOIN: the backward pass again on what the continuation found ------------------------------------------------------
STEPS = (0.4, 0.6, 0.8, 1.0)                                    # shares of bidir's work at which the join is repeated


def rejoiner(witnesses, R):
    from exnihilo import backward
    from exnihilo.cosmos import dump, size

    class Rejoin(backward.Backward):
        """engine/exnihilo/backward.py's search over the growing table. Each join scans only new entries, against all entries; the
        partner an old entry still misses is kept as an open request, so a new value that answers it is found by one probe."""

        def __init__(self):
            super().__init__({}, [], [], witnesses); self.units = 0; self.cap = None; self.open = {}; self.fresh = {'number': [], 'list': []}

        def pay(self, name, n=1):
            self.units += R[name] * n
            if self.cap is not None and self.units > self.cap: raise backward.Budget()

        def tick(self, n=1): self.pay('witness_ops', n)

        def add(self, entries):
            """entries: (program, values), all defined. New behaviors enter the table (as backward.build_table)."""
            self.fresh = {'number': [], 'list': []}; self.keys = []
            for q, vals in entries:
                k = dump(vals)
                if k in self.tab:
                    if size(q) < size(self.tab[k]): self.tab[k] = q
                    continue
                self.tab[k] = q; self.keys.append(k)
                if all(type(v) in (int, float) for v in vals): self.fresh['number'].append((vals, q))
                elif all(isinstance(v, list) for v in vals): self.fresh['list'].append((vals, q))

        def _scan(self, pk, pool, ws, Y):
            gk = dump(Y)
            if (pk, gk) in self.scanned: return None
            self.scanned.add((pk, gk)); ids = {id(w) for w in ws}
            for w, A, qa in self.answered.get(gk, []):
                if id(w) in ids:
                    r = super()._try_entry(w, A, qa, Y)
                    if r is not None: return r
            return super()._scan(pk, self.fresh[pk], ws, Y)

        def _try_entry(self, w, A, qa, Y):
            r = super()._try_entry(w, A, qa, Y)
            if r is None:
                Bv = [backward.ex(w['program'], [y, a]) for y, a in zip(Y, A)]
                if not any(v is None or isinstance(v, dict) for v in Bv):
                    k = dump(Bv)
                    if k not in self.tab: self.pay('structural'); self.open.setdefault(k, []).append((dump(Y), w, A, qa))
            return r

        def solve(self, Y, d):
            k = dump(Y)
            if self.failed.get(k, -1) >= d: return None
            r = super().solve(Y, d)
            if r is None: self.failed[k] = d
            return r

        def join(self, Y):
            """One pass after add(): the program, None (nothing), or Budget."""
            self.scanned = set(); self.failed = {}; self.answered = {}; self.pay('retrieval', len(self.keys))
            for k in self.keys:
                for gk, w, A, qa in self.open.pop(k, []): self.answered.setdefault(gk, []).append((w, A, qa))
            r = self.solve(Y, 3); return None if r is None else r[0]
    return Rejoin()


def rejoin(s, task, row):
    """bidir's stage replayed with the join repeated, at the same charged work: what the joins cost is taken from the enumeration."""
    from exnihilo import backward, cosmos, pulsar
    from exnihilo.cosmos import dump
    from rei import work as W
    if not s.witnesses or s.used_at == 0 or s.seg <= s.used_at: return None
    e = s.e; vc = e._vc['t']; ys, seen, at = [], set(), []
    for i, x in enumerate(e.worlds['t']['train']):
        if dump(x) not in seen: seen.add(dump(x)); at.append(i)
    want = {dump(c['input']): c['output'] for c in reversed(task['cases'])}; ys = [want[dump(e.worlds['t']['train'][i])] for i in at]
    def entry(q):
        vals = [vc[id(q)][1][i] for i in at]
        return None if any(v is pulsar.ERRV or (isinstance(v, dict) and v.get('__undefined__')) for v in vals) else (q, vals)
    segs = sorted(s.log); before = [c for k in segs if k[0] <= s.used_at for c in s.log[k]]; after = [c for k in segs if k[0] > s.used_at for c in s.log[k]]
    cont = sum(c[1] for c in after); fwd = sum(c[1] for c in before); out = {'work': cont, 'joins': 0, 'new': 0, 'cost': 0, 'fit': False}
    with restored(s.witnesses[0]):
        def right(p, cases):
            for c in cases:
                try:
                    if dump(cosmos.execute(p, c['input'], {})) != dump(c['output']): return False
                except Exception: return False  # noqa: BLE001
            return True
        R = {k: round(v * W.SCALE) for k, v in W.RATES.items()}
        J = rejoiner(s.witnesses[1], R); J.add([x for x in [(cosmos.IDENT, [e.worlds['t']['train'][i] for i in at])] + [entry(c[0]) for c in before if id(c[0]) in vc] if x])
        if J.join(ys) is not None: return dict(out, first=True)          # the first pass had it: today's guard or clock, not a re-join
        first = max(J.units / max(1, len(J.tab)), 100 * R['witness_ops']); J.units = sum(map(len, J.open.values())) * R['structural']     # the first pass is paid already; keeping requests is not
        spent, i, rate, found = 0, 0, first, None                        # rate: a join's cost per entry, the highest seen
        first_new = next((n for n, c in enumerate(after) if c[2] == dump(ys) and at == list(range(len(e.worlds['t']['train'])))), None)
        for share in STEPS:
            stop = share * (fwd + cont) - fwd
            new = []; end = share == STEPS[-1]                               # the last join gets room for what it will have to scan
            while i < len(after) and spent + J.units + after[i][1] + (1.5 * rate * (len(new) + 10) if end else 0) <= stop:
                spent += after[i][1]
                if id(after[i][0]) in vc: new.append(entry(after[i][0]))
                i += 1
                if first_new is not None and i > first_new: break
            if first_new is not None and i > first_new: break                # the enumeration itself fits first, as today
            new = [x for x in new if x]
            if not new: continue
            J.cap = cont - spent; u = J.units; J.add(new); out['new'] += len(J.keys)
            try: found = J.join(ys)
            except backward.Budget: out['cut'] = True
            out['joins'] += 1; rate = max(rate, (J.units - u) / len(new))
            if found is not None or out.get('cut'): break
        out['cost'] = J.units; out['enumerated'] = i; out['of'] = len(after)
        if found is not None and right(found, task['cases']):
            out.update(fit=True, valid=bool(task.get('hidden')) and right(found, task['hidden']), program=dump(found), share=share)
        # today's answer from the continuation is lost if the joins push it out of the budget
        out['late'] = bool(row['via'] == 'bidir' and first_new is not None and not out['fit'] and i <= first_new)
        out['lost'] = bool(row['valid'] and (out['late'] or (out['fit'] and not out['valid'])))
        out['gain'] = bool(out['fit'] and not row['found'])
    return out


# ---- solved tasks: the true pieces are known ----------------------------------------------------------------------------
def pieces(s, program, xs, state):
    """Every operator call [op, a, b] inside a solution, tested where this search could have built it: with a and b in its pool, does
    the lookup for the call's own values return the call? state: call -> 'found' / 'lost' / 'cap' / absent (no search could build it)."""
    from exnihilo import cosmos, pulsar
    from exnihilo.cosmos import dump
    e = s.e
    if 't' not in getattr(e, '_vc', {}): return
    with restored(s.snap):
        look = Lookup(e); levels = e.levels['t']; by = {}; cards = Cards(look, levels, 0, [], 0)
        for l, items in sorted(levels.items()):
            for q, _ in items:
                if id(q) in look.vc:
                    v = look.vc[id(q)][1]
                    if not any(x is pulsar.ERRV for x in v): by.setdefault(dump(v), []).append((q, l))

        def values(q):
            try: return [cosmos.execute(q, x, {}) for x in xs]
            except Exception: return None  # noqa: BLE001
        bodies = {}
        for v in (e.pools or {}).values():
            for F, fo in v: bodies.setdefault(dump(F), (F, fo))

        def walk(q):
            if not isinstance(q, list) or q == cosmos.IDENT or not isinstance(q[0], str): return
            op = q[0]; higher = op in cosmos.HIGHER; key = dump(q)
            if state.get(key) != 'lost' and (higher or op in cosmos.OPS):
                want = values(q); args = []
                if want is not None:
                    for j, a in enumerate(q[1:]):
                        if higher and j == 0: args.append(bodies.get(dump(a))); continue
                        va = values(a); args.append(None if va is None else next(iter(by.get(dump(va), [])), None))
                    if all(args) and (len(args) == 1 or args[-1][1] >= 1 or higher):       # _gen's last argument is never the bare input
                        lvl = e.op_cost.get(op, 1) + sum(a[1] for a in args); true = dump([op, *[a[0] for a in args]])
                        w = [dump(v) for v in want]; look.cap = look.units + 2 * 10 ** 11
                        try: state[key] = 'found' if true in {dump(h) for h in look.find(op, lvl, w, order_of(w), levels)} else 'lost'
                        except Cap: state.setdefault(key, 'cap')
                        look.cap = None
                        if not higher and cards.defers(op, [a[0] for a in args], want): state['deferred:' + key] = 'deferred'
            for a in q[2 if higher else 1:]: walk(a)
        walk(program)


def one(rei, task, secs):
    from rei import work as W
    m = W.Meter(); t0 = time.perf_counter(); row = {'id': task['id']}; rec = Recorder(m)
    with W.work_mode(m), rei.exam():
        with rec: o = rei.solve({'cases': task['cases']}, secs)
    p = o.get('program'); row['solve_wall'] = round(time.perf_counter() - t0, 2)
    row.update(units=m.units(), found=p is not None, via=o.get('via'), program=None if p is None else json.dumps(p),
               valid=bool(p is not None and task.get('hidden') and o['ok'](task['hidden'])), body_work=rec.body)
    row['searches'] = [replay(s, task, row['valid']) for s in rec.s.values() if s.log]
    row['rejoin'] = [x for x in (rejoin(s, task, row) for s in rec.s.values() if s.stage == 'bidir' and s.log) if x]
    row['sha'] = content(task); row['pieces'] = {}
    if row['valid']:
        for s in rec.s.values():
            if s.log: pieces(s, p, [c['input'] for c in task['cases']], row['pieces'])
        n = lambda q: sum(map(n, q[1:])) + 1 if isinstance(q, list) and q != ['input'] else 0  # noqa: E731
        row['calls'] = n(p)
    row['wall'] = round(time.perf_counter() - t0, 2); return row


def worker(w, path, tasks, secs):
    from rei import backend
    backend.apply('python')
    from rei import solver
    from rei.solver import Rei, language
    solver.warm_process(1.0); rei = Rei(mode='single-shot')
    with language(), open(path, 'w', encoding='utf-8') as f:
        for t in tasks:
            try: row = one(rei, t, secs)
            except Exception as ex: row = {'id': t['id'], 'error': f'{type(ex).__name__}: {ex}', 'trace': traceback.format_exc()[-1500:]}  # noqa: BLE001
            f.write(json.dumps(row) + '\n'); f.flush(); print(f"w{w} {row['id']} {row.get('error') or row['wall']}", flush=True)


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if list(out.glob('rows-w*.jsonl')): sys.exit(f'{out} already has rows')
    tasks = [json.loads(x) for x in open(a.tasks, encoding='utf-8') if x.strip()]
    if a.limit: tasks = tasks[::max(1, len(tasks) // a.limit)][:a.limit]
    jobs = [(w, str(out / f'rows-w{w}.jsonl'), tasks[w::a.workers], a.secs) for w in range(min(a.workers, len(tasks)))]
    if len(jobs) == 1: worker(*jobs[0]); return
    ps = [mp.get_context('spawn').Process(target=worker, args=j) for j in jobs]
    for p in ps: p.start()
    for p in ps: p.join()
    if any(p.exitcode for p in ps): sys.exit('a worker failed')


# ---- the frozen test -------------------------------------------------------------------------------------------------
def set_of(i): return 'SM55' if i.startswith('SM0-') else ('dev592' if i[:1] == 'S' and i[2:4] in ('A:', 'B:') else 'dev83')


def finished(s):
    """The search completed its last level itself, so deciding that level is not one more."""
    return bool(s.get('done')) or s['last_cands'] >= s.get('size', math.inf)


def totals(rows):
    c = collections.Counter()
    for r in rows:
        c['tasks'] += 1; c['valid'] += r['valid']; c['wrong'] += r['found'] and not r['valid']; c['all'] += r['units']; c['enum'] += r['body_work']; good = wrong = False
        for s in r['searches']:
            c['enum'] += s['work']; c['last'] += s['last_work']; c['repeated'] += s['repeated']
            if s['credit']:
                c['credit'] += s['last_work']; c['query'] += s['query_last'] + s['query_earlier']
                c['saved'] += s['last_work'] - s['query_last'] - s['query_earlier']
            for k in ('real', 'lost', 'planted', 'planted_ingredients', 'planted_lost'): c[k] += s.get(k, 0)
            if s.get('reach'): good |= s['reach']['valid']; wrong |= not s['reach']['valid']
        if not r['valid']:
            for s in r['searches']: c['failed'] += 1; c['level'] += one_more(s, PRICE)
        for j in r['rejoin']:
            c['rj'] += 1; c['rj_fit'] += j['fit']; c['rj_gain'] += bool(j.get('gain')); c['rj_gain_valid'] += bool(j.get('gain') and j['valid'])
            c['rj_lost'] += bool(j.get('lost')); c['rj_cut'] += bool(j.get('cut')); c['rj_first'] += bool(j.get('first'))
        c['reach_valid'] += good; c['reach_wrong'] += wrong and not good and not r['found']
    return c


def cmd_verdict(a):
    rows = [json.loads(x) for f in sorted(Path(a.out).glob('rows-w*.jsonl')) for x in open(f, encoding='utf-8') if x.strip()]
    bad = [f"{r['id']}: {r['error']}" for r in rows if r.get('error')]; ids = [r['id'] for r in rows]
    if len(set(ids)) != len(ids): bad.append('repeated task ids')
    if len(rows) != a.expect: bad.append(f'{len(rows)} rows, {a.expect} expected')
    if not a.unit_ok: bad.append('unit gate failed')
    print('# FILTER-1b replay\n')
    if bad: print('INVALID\n\n' + '\n'.join('- ' + b for b in bad[:20])); return 1
    T = totals(rows); pc = lambda x, y: f'{100 * x / y:.1f} %' if y else '-'  # noqa: E731
    print('| set | tasks | valid / wrong | enumeration of all work | last level of enumeration | replaceable | lookup cost | saved of enumeration | saved of all work | repeated levels | reach: valid / wrong |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    groups = [('all', rows)] + [(s, [r for r in rows if set_of(r['id']) == s]) for s in SETS] + [('unsolved', [r for r in rows if not r['valid']])]
    for name, rs in groups:
        c = totals(rs); E = c['enum']
        if rs: print(f"| {name} | {c['tasks']} | {c['valid']} / {c['wrong']} | {pc(E, c['all'])} | {pc(c['last'], E)} | {pc(c['credit'], E)} | {pc(c['query'], E)} | {pc(c['saved'], E)} | {pc(c['saved'], c['all'])} | {pc(c['repeated'], E)} | {c['reach_valid']} / {c['reach_wrong']} |")
    print('\nLast level by stage: searches, work, lookup cost for the same operators, lookups of earlier levels (reference seconds)\n\n| stage | searches | replaceable | work | lookup | earlier |\n|---|---|---|---|---|---|')
    st = collections.defaultdict(lambda: [0] * 5)
    for r in rows:
        for s in r['searches']:
            for j, x in enumerate((1, s['credit'], s['last_work'], s.get('query_last', 0), s.get('query_earlier', 0))): st[s['stage']][j] += x
    for k, v in sorted(st.items()): print(f'| {k} | {v[0]} | {v[1]} | {v[2] / 1e11:.1f} | {v[3] / 1e11:.1f} | {v[4] / 1e11:.1f} |')
    print('\nPer operator, last levels: combinations in the level, ruled out before a normal evaluation, one-example tests per combination, '
          'lookup cost as a share of what the enumerator paid (it often stopped inside an operator)\n\n| operator | combinations | ruled out | tests | hits | cost share |\n|---|---|---|---|---|---|')
    tb = collections.defaultdict(lambda: [0] * 6)
    for r in rows:
        for s in r['searches']:
            for o, t in (s.get('table') or {}).items():
                for j, x in enumerate(t): tb[o][j] += x
    for o, t in sorted(tb.items(), key=lambda x: -x[1][5]):
        if t[0]: print(f'| {o} | {t[0]} | {100 * (1 - t[2] / t[0]):.3f} % | {t[1] / t[0]:.3f} | {t[3]} | {pc(t[4], t[5])} |')
    cov = {x: sorted(q.get('covered' + x, 0.0) for r in rows for q in r['searches'] if q['credit'] and not r['valid'] and 'reach' not in q) for x in 'AB'}
    for x, what in (('A', 'the last level'), ('B', 'the level after it')):
        v = cov[x]
        if v: print(f"\nSearches without a reached answer: share of the combinations of {what} that the lookup could afford: median {v[len(v) // 2]:.3f}, complete in {sum(y >= 1 for y in v)} of {len(v)}")
    print('\nReached by the lookup in tasks without a valid answer:\n')
    for r in rows:
        for s in r['searches']:
            if s.get('reach'): print(f"- {r['id']} {s['stage']} step {s['reach']['step']} {s['reach']['op']} valid={s['reach']['valid']} {s['reach']['program'][:160]}")
    lost = T['lost'] + T['planted_lost']; ingr = T['real'] + T['planted_ingredients']
    if lost: print('\nLost: ' + str([x for r in rows for s in r['searches'] for x in s.get('lost_example', [])][:6]))
    S = [s for r in rows for s in r['searches']]; med = lambda v: sorted(v)[len(v) // 2] if v else float('nan')  # noqa: E731
    pairs = collections.defaultdict(list)
    for s in S:
        n = {int(k): v for k, v in s.get('generated', {}).items()}
        for l in n:
            if n.get(l - 1): pairs[f'{l - 1} to {l}'].append(n[l] / n[l - 1])
        if n.get(s['last'] - 1): pairs['last completed to the next, whole'].append(s['size'] / n[s['last'] - 1])
    print('\n## Growth g: candidates of a level over candidates of the level before\n\n| levels | searches | median g |\n|---|---|---|')
    for k, v in sorted(pairs.items()): print(f'| {k} | {len(v)} | {med(v):.1f} |')
    part = [min(1, len_ / s['size']) for s in S if s.get('size') for len_ in [s['last_cands']]]
    print(f'\nShare of its last level that a search ran: median {med(part):.3f}')
    print(f'\n## Exact lookup on failed searches (the lookup at {PRICE} times its price; in brackets at its price)\n')
    print('| group | failed searches | finished their last level | one more level decided | same levels for less work, geometric mean | the same, replaceable searches only |\n|---|---|---|---|---|---|')
    F = [s for r in rows if not r['valid'] for s in r['searches']]
    for name, ss in ([(n, [s for r in rs if not r['valid'] for s in r['searches']]) for n, rs in groups[:4]]
                     + [(f'stage {k}', [s for s in F if s['stage'] == k]) for k in sorted({s['stage'] for s in F})]):
        if not ss: continue
        L = lambda p: sum(one_more(s, p) for s in ss)  # noqa: E731
        print(f"| {name} | {len(ss)} | {sum(map(finished, ss))} | {pc(L(PRICE), len(ss))} ({pc(L(1), len(ss))}) | {geo([factor(s, PRICE) for s in ss]):.2f} ({geo([factor(s, 1) for s in ss]):.2f}) | "
              f"{geo([factor(s, PRICE) for s in ss if s['credit']]):.2f} ({geo([factor(s, 1) for s in ss if s['credit']]):.2f}) |")
    print(f"\nTasks without a valid answer in which no search generated a candidate (not in the table): {sum(not r['valid'] and not r['searches'] for r in rows)}")
    P = [(k, v) for r in rows for k, v in r['pieces'].items()]; tested = [(k, v) for k, v in P if not k.startswith('deferred:')]
    print('\n## Solved tasks: the operator calls of the solution, where the true pieces are known\n')
    print(f"- Calls in the solutions of {T['valid']} valid tasks: {sum(r.get('calls', 0) for r in rows)}, bodies of higher-order operators included.")
    print(f"- Calls that a recorded search could have built, each looked up by its own values: {len(tested)}. Found {sum(v == 'found' for _, v in tested)}, "
          f"**lost {sum(v == 'lost' for _, v in tested)}**, stopped at the work limit {sum(v == 'cap' for _, v in tested)}. Deferred by a card: {len(P) - len(tested)}.")
    for k, v in tested:
        if v == 'lost': print(f'  - lost: {k[:160]}')
    print('\n## Operator cards, deferring\n')
    C = [c for s in S for c in s.get('cards', [])]; X = [c for c in C if c.get('today') and c.get('exact')]
    if X:
        gm = lambda k: math.exp(sum(math.log(c['today'] / max(1, c[k])) for c in X) / len(X))  # noqa: E731
        print(f"- True ingredients the cards defer: {sum(c['deferred'] for c in C)} of {sum(c['ingredients'] for c in C)}. Examples: {[x for c in C for x in c['example']][:4]}")
        print(f"- Combinations the cards allow: {pc(sum(c['allowed'] for c in C), sum(c['combos'] for c in C))} (operators the search had started).")
        print(f"- Work until the first true ingredient, today over arm, geometric mean of {len(X)} targets: cards {gm('cards'):.2f}, exact lookup {gm('exact'):.2f}")
        whole = sum(finished(s) for r in rows if not r['valid'] for s in r['searches'])
        print(f"- Failed searches that had finished their last level themselves (no arm gets credit there): {whole} of {T['failed']}. Deferred candidates still have to run, so cards alone cannot complete a level for less.")
    print(f"\n## REJOIN\n\nStages replayed: {T['rj']}. Any fit: {T['rj_fit']}. Last join cut by the budget: {T['rj_cut']}. Already found by an unguarded first pass (not counted): {T['rj_first']}. "
          f"Median new behaviors per stage: {med([j['new'] for r in rows for j in r['rejoin']])}; median share of the continuation's work spent on joins: {med([j['cost'] / max(1, j['work']) for r in rows for j in r['rejoin']]):.3f}\n")
    for r in rows:
        for j in r['rejoin']:
            if j['fit'] or j.get('lost'): print(f"- {r['id']} gain={j.get('gain')} lost={j.get('lost')} valid={j.get('valid')} {j.get('program', '')[:160]}")
    fits = collections.Counter(str(r['via']) for r in rows for j in r['rejoin'] if j['fit'])
    print(f"\nFits of the re-join by who answers the task today: {dict(fits)}. Already answered by COMPOSE-1, so not gained: {fits.get('compose1', 0)}.")
    seen = json.loads((HERE / 'smoke_tasks.json').read_text(encoding='utf-8')); fresh = [r for r in rows if r['sha'] not in seen]
    ok = judge(rows, a.smoke, 'all tasks')
    if len(fresh) < len(rows) and fresh:
        without = judge(fresh, a.smoke, f'without the {len(rows) - len(fresh)} tasks seen in local smokes')
        if without != ok: print('\nThe verdicts differ without the smoke tasks: read them with care.')
    print('\n' + '; '.join(f"**{k}: {'GO' if v else 'NO GO'}**" for k, v in ok.items() if k != 'REACH') + ('' if ok['REACH'] else '. Reach signal: below its mark')
          + (' (smoke: not a result)' if a.smoke else ''))
    return 0 if ok['FILTER'] or ok['REJOIN'] else 3


def geo(v): return math.exp(sum(map(math.log, v)) / len(v)) if v else float('nan')


def one_more(s, price):
    """The lookup compares the whole unfinished last level with the target, for no more than the search spent on its part of it."""
    return bool(s['credit'] and not finished(s) and (s.get('reach') or (s.get('need') is not None and price * s['need'] <= s['last_work'])))


def factor(s, price):
    """Work to decide the levels this search completed: enumerating them all, over enumerating all but the deepest (the lookup needs those
    values) plus the lookups of every level. 1 where a later stage reads the levels, or where none was completed."""
    w = {int(k): v for k, v in (s.get('level_work') or {}).items()}
    if not w or not s['credit']: return 1.0
    return sum(w.values()) / max(1, sum(v for l, v in w.items() if l < max(w)) + price * sum(s['level_query'].values()))


def judge(rows, smoke, title):
    """The frozen bars on these rows: {'FILTER': bool, 'REJOIN': bool, 'REACH': bool}."""
    T = totals(rows); F = [s for r in rows if not r['valid'] for s in r['searches']]; n = max(1, len(F)); least = 1 if smoke else MIN_INGREDIENTS
    more = sum(one_more(s, PRICE) for s in F); g = geo([factor(s, PRICE) for s in F]) if F else 0.0
    lost = T['lost'] + T['planted_lost']; ingr = T['real'] + T['planted_ingredients']; pl = sum(v == 'lost' for r in rows for v in r['pieces'].values())
    A, B = more >= GO_LEVEL * n, g >= GO_FACTOR; none = lost == 0 and pl == 0 and ingr >= least
    mark = lambda x: 'pass' if x else 'FAIL'  # noqa: E731
    print(f'\n## Verdict, {title} ({len(rows)})\n\n| FILTER: (A or B) and C | result | |\n|---|---|---|')
    print(f'| A: one more level decided at the same work | {100 * more / n:.1f} % of {len(F)} failed searches (at least 25 %) | {mark(A)} |')
    print(f'| B: less work for the same levels, geometric mean | {g:.2f} times (at least {GO_FACTOR:.0f}) | {mark(B)} |')
    print(f'| C: true ingredients lost | {lost} of {ingr} in last levels (none, at least {least} checked), {pl} in solutions (none) | {mark(none)} |')
    print(f"\n| REJOIN: both | result | |\n|---|---|---|\n| tasks without an answer today that it fits, same work | {T['rj_gain']}, hidden-valid {T['rj_gain_valid']} (at least {GO_REJOIN}) | {mark(T['rj_gain'] >= GO_REJOIN)} |")
    print(f"| solved tasks lost | {T['rj_lost']} (none) | {mark(T['rj_lost'] == 0)} |")
    print(f"\nReach signal (not part of the GO): {T['reach_valid']} tasks without a valid answer reached with a hidden-valid program; mark {GO_REACH}.")
    return {'FILTER': (A or B) and none, 'REJOIN': T['rj_gain'] >= GO_REJOIN and T['rj_lost'] == 0, 'REACH': T['reach_valid'] >= GO_REACH}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('run'); p.add_argument('out'); p.add_argument('--tasks', required=True); p.add_argument('--secs', type=float, default=10)
    p.add_argument('--workers', type=int, default=1); p.add_argument('--limit', type=int, default=0)
    p = sp.add_parser('verdict'); p.add_argument('out'); p.add_argument('--expect', type=int, required=True); p.add_argument('--unit-ok', type=int, default=1); p.add_argument('--smoke', type=int, default=0)
    a = ap.parse_args(); sys.exit(cmd_run(a) if a.cmd == 'run' else cmd_verdict(a))
