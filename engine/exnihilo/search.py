"""Search: library-augmented typed bottom-up enumeration with observational equivalence (moved from examples/libenum.py
on 2026-12-01 so Genesis can live in the core package; examples/libenum.py is an alias, behaviour unchanged).

One optimized enumerator in every arm; arms differ only in the library of unary macros it may apply:
  none          plain typed bottom-up enumeration with observational equivalence (OE)
  compression   task-free library learned from its own discoveries: most frequent recurring subtrees (Stitch-like utility)
  adjacent      the same candidates chosen by the adjacent possible: new input partitions opened one step away (EX NIHILO's sleep)
  sham          random well-typed programs with the same (kind, size) profile as the adjacent library
  memory        remembered abstractions from a lifelong-memory store (experience on other domains; acquisition cost separate)
Learning arms spend the first `learn_frac` of the wall-clock budget enumerating without a library, learn k macros from
what they found, then enumerate again from level 1 with the macros (keeping all behaviours already seen). All of it is
charged to the same budget. A macro is applied by substitution, so every enumerated program stays a base program.
OE uses the roots' training inputs, so pruning is exact only on those inputs. `levels_done` counts COMPLETED levels.
"""
import random
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
from exnihilo import cosmos, pulsar  # noqa: E402
from exnihilo.cosmos import OPS, IDENT, infer, dump, digest, kind, outputs, redundant, size, substitute  # noqa: E402

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError)


_POOLS = {}; POOL_COST = {}; POOL_SECONDS = 5.0


class Enumerator:
    def __init__(self, cases, macros=(), max_size=48, no_higher=False, prune='novelty'):
        self.worlds = {}; self.seen = {}; self.levels = {}; self.trials = []; self.n = 0; self.max_size = max_size
        self.no_higher = no_higher; self.pools = None
        # prune='novelty' (default, historical): cosmos.redundant rejects [op, q, q] and render-under-anything, an
        # anti-reward-hacking rule from Cosmos. prune='semantic': no such rule; observational equivalence alone removes
        # programs that add no behaviour, so x*x, x+x, concat(x, x) stay available (Astra's audit, 2026-12-01).
        self.prune = prune
        self.op_cost = {}  # optional per-operator cost in levels (default 1); a learned grammar sets it (DreamCoder-lite)
        for r, v in sorted(cases.items()):
            k = kind(v['train'][0])
            self.worlds[r] = {'root': r, 'recipe': [], 'kind': k, 'depth': 0, 'train': v['train']}
            self.seen[r] = {dump(outputs(IDENT, v['train']))}
        self.levels = {r: {0: [(IDENT, w['kind'])]} for r, w in self.worlds.items()}
        self.level_of = {r: {next(iter(self.seen[r])): 0} for r in self.worlds}
        self.set_macros(macros)
        # PULSAR fast paths (default OFF; exnihilo/pulsar.py). Caches are keyed by id() of programs kept alive in levels.
        self._m1 = pulsar.on('child_outputs'); self._m2 = pulsar.on('struct_cache')
        if self._m1:
            self._inp = {r: pulsar.Inputs(w['train']) for r, w in self.worlds.items()}
            self._vc = {r: {id(IDENT): pulsar.seed_cache(w['train'])} for r, w in self.worlds.items()}
        self._seeded = None
        if self._m2: self._sc = {r: {id(IDENT): pulsar.struct_ref(IDENT, w['kind'])} for r, w in self.worlds.items()}

    def set_macros(self, macros):
        """macros: list of (input_kind, body) one-hole base programs, applied as single steps. Programs found earlier stay
        in their levels, so a restart from level 1 combines old discoveries with the new macros."""
        # Optional third element = cost in levels (default 1: a macro is one step). CA1 prices knowledge with it.
        self.macros = [(m[0], m[1], infer(m[1], m[0], {}), m[2] if len(m) > 2 else 1) for m in macros]

    def _gen(self, r, lvl):
        lv = self.levels[r]
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 1: continue
            for p, k in lv.get(lvl - self.op_cost.get(op, 1), []):
                if ins[0] in ('*', k): yield [op, p]
        for mk, body, mo, mc in self.macros:
            for p, k in lv.get(lvl - mc, []):
                if mk == k: yield substitute(body, p)
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 2: continue
            rest = lvl - self.op_cost.get(op, 1)
            for a in range(rest):
                for p, k in lv.get(a, []):
                    if ins[0] not in ('*', k): continue
                    for q, k2 in lv.get(rest - a, []):
                        if ins[1] in ('*', k2): yield [op, p, q]
        for op, (ins, o, _) in sorted(OPS.items()):
            if len(ins) != 3: continue
            rest = lvl - self.op_cost.get(op, 1)
            for a in range(rest):
                for b in range(rest - a):
                    c = rest - a - b
                    for p, k in lv.get(a, []):
                        if ins[0] not in ('*', k): continue
                        for q, k2 in lv.get(b, []):
                            if ins[1] not in ('*', k2): continue
                            for u, k3 in lv.get(c, []):
                                if ins[2] in ('*', k3): yield [op, p, q, u]
        if not self.no_higher:
            # Higher-order operators: [op, F, p] costs 1 + ops(F) + ops(p); F comes from a pool of element functions.
            for op, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
                for F, fo in self.pools.get((fin, fout), []):
                    rest = lvl - self.op_cost.get(op, 1) - fo
                    if rest < 0: continue
                    for p, k in lv.get(rest, []):
                        if args[0] in ('*', k): yield [op, F, p]

    def _make_pools(self, seconds, max_ops=3):
        """Element functions for higher-order operators: exact OE enumeration over the element domain 0..99 (charged)."""
        pools = {}
        for name, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
            if (fin, fout) in pools: continue
            if fin != 'number': pools[(fin, fout)] = []; continue
            mini = Enumerator({'e': {'train': list(range(100)), 'probe': [0, 1, 2]}}, no_higher=True)
            mini.run(seconds / max(1, len(cosmos.HIGHER)), max_level=max_ops)
            pools[(fin, fout)] = [(q, lvl) for lvl, items in sorted(mini.levels['e'].items()) if lvl >= 1
                                  for q, k in items if fout == '*' or k == fout]
        return pools

    def run(self, seconds, max_level=12, start=1):
        done = start - 1
        if self.pools is None:
            if cosmos.HIGHER and not self.no_higher:
                # The pool depends only on the substrate, not on the task: built once per process (fixed budget POOL_SECONDS,
                # reported separately as a one-time substrate cost) and reused. Execution profiles 'reference' and
                # 'accelerated' build it by candidate count instead (deterministic; exnihilo/pulsar.py, docs/PULSAR.md).
                key = pool_key()
                if key not in _POOLS:
                    t1 = time.perf_counter()
                    _POOLS[key] = make_pools_count(pulsar.POOL['cap']) if pulsar.POOL['mode'] == 'count' else self._make_pools(POOL_SECONDS)
                    POOL_COST[key] = time.perf_counter() - t1
                self.pools = _POOLS[key]
            else: self.pools = {}
        if self._m2 and self._seeded is not self.pools:  # element-function bodies: typed for their own input kind
            self._seeded = self.pools
            for (fin, fout), items in self.pools.items():
                for F, _ in items:
                    for sc in self._sc.values(): sc.setdefault(id(F), pulsar.struct_ref(F, fin))
        t0 = time.perf_counter()
        for lvl in range(start, max_level + 1):
            gens = {r: self._gen(r, lvl) for r in self.worlds}; live = set(self.worlds); complete = True
            while live:
                if time.perf_counter() - t0 >= seconds: complete = False; break
                for r in sorted(live):
                    for _ in range(64):
                        try: q = next(gens[r])
                        except StopIteration: live.discard(r); break
                        self._try(r, q, lvl)
            if not complete: break
            done = lvl
        return done

    def _observe(self, r, q, lvl, key):
        """Hook after each executed candidate (benchmarks, instrumentation); no-op by default."""

    def _try(self, r, q, lvl):
        if (self._m1 or self._m2) and cosmos._meter.get() is None and not cosmos.SELF_RELATE.get(): return self._try_fast(r, q, lvl)
        try:
            if size(q) > self.max_size or (self.prune == 'novelty' and redundant(q)): return
            k = infer(q, self.worlds[r]['kind'], {})
        except ValueError: return
        out = outputs(q, self.worlds[r]['train']); self.n += 1; key = dump(out)
        self._observe(r, q, lvl, key)
        lv_of = self.level_of.setdefault(r, {})
        if key in self.seen[r]:
            # Fixed after Codex review: a macro that reaches a known behaviour at a CHEAPER level relocates it there, so
            # learned shortcuts make known intermediates cheaper to build on (otherwise learning is handicapped).
            if lvl < lv_of.get(key, 0): lv_of[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
            return
        self.seen[r].add(key); lv_of[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
        ok = not any(isinstance(x, dict) and x.get('__undefined__') for x in out)
        self.trials.append({'trial': self.n, 'world': r, 'program': q, 'ok': ok, 'novel': ok and len({dump(x) for x in out}) > 1,
                            'signature': digest(out), 'work': {'units': 1}})

    def _try_fast(self, r, q, lvl):
        """Same decisions and records as the reference _try below (tests/test_pulsar.py), computed from cached
        children: M2 struct_cache (size, redundancy, type) and M1 child_outputs (outputs, serialization)."""
        wk = self.worlds[r]['kind']; info = None
        try:
            if self._m2: info = pulsar.struct_info(q, wk, self._sc[r])
            if info is not None:
                if info[0] > self.max_size or (self.prune == 'novelty' and info[3]): return
                k = info[2]
            else:
                if size(q) > self.max_size or (self.prune == 'novelty' and redundant(q)): return
                k = infer(q, wk, {})
        except ValueError: return
        if self._m1: out, key, vals, visits = pulsar.evaluate(q, self._inp[r], self._vc[r])
        else: out = outputs(q, self.worlds[r]['train']); key = dump(out)
        self.n += 1
        self._observe(r, q, lvl, key)
        lv_of = self.level_of.setdefault(r, {})
        if key in self.seen[r]:
            if lvl < lv_of.get(key, 0):
                lv_of[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k)); self._remember(r, q, wk, info, vals if self._m1 else None, visits if self._m1 else None)
            return
        self.seen[r].add(key); lv_of[key] = lvl; self.levels[r].setdefault(lvl, []).append((q, k))
        self._remember(r, q, wk, info, vals if self._m1 else None, visits if self._m1 else None)
        ok = not any(isinstance(x, dict) and x.get('__undefined__') for x in out)
        self.trials.append({'trial': self.n, 'world': r, 'program': q, 'ok': ok, 'novel': ok and len({dump(x) for x in out}) > 1,
                            'signature': pulsar.sha(key), 'work': {'units': 1}})

    def _remember(self, r, q, wk, info, vals, visits):
        """Cache entries for a program that entered the levels (it stays referenced there, so its id() is stable)."""
        if self._m1: self._vc[r][id(q)] = (q, vals, visits)
        if self._m2: self._sc[r][id(q)] = pulsar.struct_entry(q, info) if info is not None else pulsar.struct_ref(q, wk)

    def state(self):
        return {'seed': 0, 'trial': self.n, 'worlds': self.worlds, 'lib': {}, 'trials': self.trials}


def pool_key():
    """Legacy (time-budgeted) pools keep the historical key; count-built pools are keyed by their cap as well."""
    key = (tuple(sorted(cosmos.HIGHER)), tuple(sorted(OPS)))
    return key if pulsar.POOL['mode'] == 'time' else key + (('count', pulsar.POOL['cap']),)


class _PoolCap(Exception):
    pass


class _CappedMini(Enumerator):
    def _observe(self, r, q, lvl, key):
        if self.n >= self.cap: raise _PoolCap()


def make_pools_count(cap, max_ops=3):
    """Element-function pools built to a fixed number of executed candidates per element type (deterministic,
    independent of machine speed). Same enumeration as _make_pools, stopped by count instead of by wall clock."""
    pools = {}
    for name, (fin, fout, args, out, _) in sorted(cosmos.HIGHER.items()):
        if (fin, fout) in pools: continue
        if fin != 'number': pools[(fin, fout)] = []; continue
        mini = _CappedMini({'e': {'train': list(range(100)), 'probe': [0, 1, 2]}}, no_higher=True); mini.cap = cap
        try: mini.run(1e9, max_level=max_ops)
        except _PoolCap: pass
        pools[(fin, fout)] = [(q, lvl) for lvl, items in sorted(mini.levels['e'].items()) if lvl >= 1
                              for q, k in items if fout == '*' or k == fout]
    return pools


def pool_fingerprint():
    """Digest of the pool the current profile would use (None if not built yet in this process)."""
    p = _POOLS.get(pool_key())
    return None if p is None else digest([[list(k), v] for k, v in sorted(p.items())])


def _subtrees(q):
    yield q
    for c in q[1:]: yield from _subtrees(c)


def _candidates(enum, max_programs=3000):
    counts = {}
    progs = [(t['world'], t['program']) for t in enum.trials if t.get('novel')][-max_programs:]
    for r, e in progs:
        k = enum.worlds[r]['kind']
        for q in {dump(x): x for x in _subtrees(e) if x != IDENT and size(x) >= 3 and not redundant(x)}.values():
            key = (k, dump(q)); counts.setdefault(key, [q, 0, r])[1] += 1
    return [(k, q, c, r) for (k, _), (q, c, r) in counts.items() if c >= 2]


def learn(enum, selector, k_macros=8, rng=None, profile=None):
    """Task-free library from the enumerator's own discoveries. Returns [(kind, body)]."""
    cands = _candidates(enum); chosen = []
    if selector == 'compression':
        cands.sort(key=lambda x: (-(x[2] - 1) * (size(x[1]) - 1), dump(x[1])))
        return [(k, q) for k, q, c, r in cands[:k_macros]]
    if selector == 'adjacent':
        # As sleep does (fixed after Codex review): partitions on the roots' expanded base conditions (training inputs
        # closed under kind-preserving base operators), and only macros that open >= 1 new distinction (no fallback).
        known = {}; scored = []; conds = {}
        for r, w in enum.worlds.items():
            conds[r] = cosmos.conditions({'worlds': enum.worlds}, r)
            known[r] = {cosmos.partition(outputs(t['program'], conds[r])) for t in enum.trials if t['world'] == r and t.get('novel')}
        for k, q, c, r in sorted(cands, key=lambda x: (-(x[2] - 1) * (size(x[1]) - 1), dump(x[1])))[:80]:
            xs = conds[r]; key = digest(xs)
            try: outk = infer(q, k, {})
            except ValueError: continue
            opened = {p for p in cosmos.child_partitions(q, xs, key, outk) if len(set(p)) > 1 and p not in known[r]}
            if opened: scored.append((len(opened), (c - 1) * (size(q) - 1), dump(q), k, q))
        scored.sort(reverse=True)
        return [(k, q) for _, _, _, k, q in scored[:k_macros]]
    raise ValueError(selector)


def sham_like(rng, macros):
    from exnihilo.memory import sham_program
    out = []
    for k, q in macros:
        p = sham_program(rng, k, size(q))
        if p is not None: out.append((k, p))
    return out


def run_arm(arm, cases, seconds, learn_frac=0.3, k_macros=8, seed=0, memory_macros=None):
    """Returns (pseudo_state, info). All learning happens inside the same wall-clock budget."""
    t0 = time.perf_counter(); info = {'arm': arm, 'macros': []}
    if arm == 'none':
        e = Enumerator(cases); info['levels_done'] = e.run(seconds)
    elif arm == 'memory':
        e = Enumerator(cases, memory_macros or []); info['macros'] = memory_macros or []; info['levels_done'] = e.run(seconds)
    else:
        e = Enumerator(cases); info['phase1_levels'] = e.run(seconds * learn_frac)
        sel = 'adjacent' if arm in ('adjacent', 'sham') else arm
        macros = learn(e, sel, k_macros)
        if arm == 'sham': macros = sham_like(random.Random(seed), macros)
        info['macros'] = macros; e.set_macros(macros)
        info['levels_done'] = e.run(max(0.0, seconds - (time.perf_counter() - t0)))
    info['seconds'] = time.perf_counter() - t0
    return e.state(), info
