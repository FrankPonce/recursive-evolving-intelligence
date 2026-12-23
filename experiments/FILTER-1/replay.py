"""FILTER-1 replay (PLAN.md): how much enumeration work would an argument lookup save, and does it lose anything? The solver is
not changed: every task is solved as usual (single-shot profile, work budget, Python reference), its enumerators are recorded, and
the lookup is replayed on them after the solve.

    python replay.py run OUT --tasks all.jsonl --secs 10 --workers N      one row per task in OUT/rows-w<k>.jsonl
    python replay.py verdict OUT --expect N [--unit-ok 1]                 the frozen GO test (exit 0 = GO, 3 = NO GO, 1 = invalid)

The lookup (class Lookup): for one operator and one level, the argument combinations that can give the target. Arguments are grouped
by their value on ONE example, the operator is evaluated once per distinct value tuple of that example, only the groups that give the
target survive, and only those are split by the next example. No property of any operator is assumed: the test is the operator itself,
so it is exact, and a new operator needs nothing. Survivors are checked by the normal evaluation."""
import argparse
import collections
import json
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
GO_SAVED, GO_REACH, MIN_INGREDIENTS, PRICE = 0.30, 5, 1000, 3       # PRICE: G1 counts the lookup at three times its modeled cost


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
    def __init__(self, e, stage): self.e, self.stage, self.seg, self.log, self.snap, self.used_at = e, stage, 0, {}, None, 0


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
        from exnihilo import backward, decompose, reasoning, search
        from rei import compose1, solver
        rec, m = self, self.m
        self._staged(reasoning, 'run', None); self._staged(solver.Rei, '_bidir', 'bidir'); self._staged(compose1, 'stage', 'compose1')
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


# ---- one task --------------------------------------------------------------------------------------------------------
def opname(op): return 'macro' if isinstance(op, tuple) else op


def replay(s, task, solved):
    import math
    from exnihilo import cosmos, pulsar
    from exnihilo.cosmos import dump
    e = s.e; seg, last = max(s.log); L = s.log[(seg, last)]
    out = {'stage': s.stage, 'last': last, 'cands': sum(map(len, s.log.values())), 'work': sum(c[1] for v in s.log.values() for c in v),
           'last_work': sum(c[1] for c in L), 'credit': creditable(s), 'repeated': 0}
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
        table = {}; out['earlier_hits'] = 0
        for l in range(1, last): out['earlier_hits'] += len(level(look, l, ops, want, order))
        out['query_earlier'] = look.units; q0 = look.units
        hits = level(look, last, covered, want, order, table=table); out['query_last'] = look.units - q0; out['table'] = table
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
            got = {dump(p) for p in level(lk, last, covered, dumps, order_of(dumps))}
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


def one(rei, task, secs):
    from rei import work as W
    m = W.Meter(); t0 = time.perf_counter(); row = {'id': task['id']}; rec = Recorder(m)
    with W.work_mode(m), rei.exam():
        with rec: o = rei.solve({'cases': task['cases']}, secs)
    p = o.get('program'); row['solve_wall'] = round(time.perf_counter() - t0, 2)
    row.update(units=m.units(), found=p is not None, via=o.get('via'), program=None if p is None else json.dumps(p),
               valid=bool(p is not None and task.get('hidden') and o['ok'](task['hidden'])), body_work=rec.body)
    row['searches'] = [replay(s, task, row['valid']) for s in rec.s.values() if s.log]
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
        c['reach_valid'] += good; c['reach_wrong'] += wrong and not good and not r['found']
    return c


def cmd_verdict(a):
    rows = [json.loads(x) for f in sorted(Path(a.out).glob('rows-w*.jsonl')) for x in open(f, encoding='utf-8') if x.strip()]
    bad = [f"{r['id']}: {r['error']}" for r in rows if r.get('error')]; ids = [r['id'] for r in rows]
    if len(set(ids)) != len(ids): bad.append('repeated task ids')
    if len(rows) != a.expect: bad.append(f'{len(rows)} rows, {a.expect} expected')
    if not a.unit_ok: bad.append('unit gate failed')
    print('# FILTER-1 replay\n')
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
    tests = [('G1 saved share of enumeration work', f"{pc(T['credit'] - PRICE * T['query'], T['enum'])} with the lookup at {PRICE} times its price, {pc(T['saved'], T['enum'])} at its price (the first at least 30 %)", T['credit'] - PRICE * T['query'] >= GO_SAVED * T['enum']),
             ('G2 true ingredients lost', f"{lost} of {ingr} (none lost, at least {MIN_INGREDIENTS} checked)", lost == 0 and ingr >= (1 if a.smoke else MIN_INGREDIENTS)),
             ('G3 unsolved tasks reached with a valid program', f"{T['reach_valid']} (at least {GO_REACH})", T['reach_valid'] >= GO_REACH)]
    print('\n| test | result | |\n|---|---|---|')
    for n, v, ok in tests: print(f"| {n} | {v} | {'pass' if ok else 'FAIL'} |")
    go = all(t[2] for t in tests); print(f"\n**{'GO' if go else 'NO GO'}**" + (' (smoke: not a result)' if a.smoke else '')); return 0 if go else 3


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='cmd', required=True)
    p = sp.add_parser('run'); p.add_argument('out'); p.add_argument('--tasks', required=True); p.add_argument('--secs', type=float, default=10)
    p.add_argument('--workers', type=int, default=1); p.add_argument('--limit', type=int, default=0)
    p = sp.add_parser('verdict'); p.add_argument('out'); p.add_argument('--expect', type=int, required=True); p.add_argument('--unit-ok', type=int, default=1); p.add_argument('--smoke', type=int, default=0)
    a = ap.parse_args(); sys.exit(cmd_run(a) if a.cmd == 'run' else cmd_verdict(a))
