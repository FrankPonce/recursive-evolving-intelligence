"""RELATIVE-1 (experiments/RELATIVE-1/RULE.md, "What is built", 5): filters and maps that also read one aggregate of the list.
Made-up tasks only."""
import contextlib
import itertools
import os
import random
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from tests.native_build import BUILT  # noqa: E402
from rei import engine  # noqa: E402,F401
from rei import backend, deduce as D, induce_sm, solver, witness_deduce, work as W  # noqa: E402
from exnihilo import cosmos, search, semantic_memory as SM, typed  # noqa: E402
from exnihilo.cosmos import dump, execute, size, substitute  # noqa: E402

X = ['input']
BACKENDS = ('python', 'native3') if BUILT else ('python',)
LISTS = [[7, 3, 9, 12, 1, 7, 20], [15, 22, 4, 16, 30], [2, 9, 1, 5, 2, 8], [11, 40, 6, 11, 13, 5]]
AGG = {'sum': sum, 'length': len, 'd_max': max, 'd_min': min, 'd_head': lambda s: s[0], 'd_last': lambda s: s[-1]}
PRED = [lambda v, a: v > a, lambda v, a: v < a, lambda v, a: v == a, lambda v, a: v != a, lambda v, a: v >= a, lambda v, a: v <= a]
BODY = [lambda v, a: v - a, lambda v, a: a - v, lambda v, a: v + a, lambda v, a: v // a, lambda v, a: v % a]


def task(f, xs=LISTS): return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


def keep(s, a, k=0): return [v for v in s if PRED[k](v, a)]


# With the switch off: (program, work units) of main's rei/deduce.py (19f7952), plain and with the single-shot profile's core step.
SAMPLE = {'map': lambda x: [3 * v + 1 for v in x], 'filter': lambda x: [v for v in x if v > 8], 'step': lambda x: [v * 2 for v in sorted(x)][:3],
          'relative filter': lambda x: keep(x, x[0]), 'relative map': lambda x: [v - min(x) for v in x], 'reversed': lambda x: keep(x, x[-1])[::-1],
          'none': lambda x: [(v * v + 7 * i) % 23 for i, v in enumerate(x)]}
MAIN = {
    'plain, map': ['["h_map",["add",["d_mul",["input"],["d_k3",["input"]]],["d_k1",["input"]]],["input"]]', 19344223360],
    'plain, filter': ['["h_filter",["d_gt",["input"],["d_k8",["input"]]],["input"]]', 100001568],
    'plain, step': [None, 30008509760],
    'plain, relative filter': [None, 30030529726],
    'plain, relative map': [None, 30005463560],
    'plain, reversed': [None, 30015051696],
    'plain, none': [None, 30000207754],
    'single-shot, map': ['["h_map",["add",["d_mul",["input"],["d_k3",["input"]]],["d_k1",["input"]]],["input"]]', 19998160154],
    'single-shot, filter': ['["h_filter",["d_gt",["input"],["d_k8",["input"]]],["input"]]', 112318176],
    'single-shot, step': [None, 30063967544],
    'single-shot, relative filter': [None, 30099306964],
    'single-shot, relative map': [None, 30281800920],
    'single-shot, reversed': [None, 30119279968],
    'single-shot, none': [None, 30281800920],
}


@contextlib.contextmanager
def switch(on):
    old = D.RELATIVE; D.RELATIVE = on
    try: yield
    finally: D.RELATIVE = old


@contextlib.contextmanager
def single_shot_core():
    old = D.INDUCE; D.INDUCE = induce_sm.SMInducer('SM2')
    try:
        with witness_deduce.installed(): yield
    finally: D.INDUCE = old


def deduced(t, seconds=2.0):
    """(program, work units) of deduce alone in work mode."""
    m = W.Meter()
    with solver.language(), solver.ab_ctx(), W.work_mode(m): return D.deduce(t, [], seconds), m.units()


def sample():
    out = {}
    for core, ctx in (('plain', contextlib.nullcontext), ('single-shot', single_shot_core)):
        with ctx():
            for n, f in SAMPLE.items(): p, u = deduced(task(f), 0.3); out[f'{core}, {n}'] = [None if p is None else dump(p), u]
    return out


class Relative1(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.old = backend.EXPLICIT[0], backend.APPLIED[0]

    @classmethod
    def tearDownClass(cls):
        if cls.old[1] in ('python', 'native3'): backend.apply(cls.old[1])
        backend.EXPLICIT[0] = cls.old[0]

    def test_1_off_is_main(self):
        for b in BACKENDS:
            backend.apply(b); s0 = dict(D.RELATIVE_STATS)
            with switch(False): got = sample()
            self.assertEqual(got, MAIN, b); self.assertEqual(D.RELATIVE_STATS, s0)

    def test_1_the_environment_sets_the_switch(self):
        # on by default since the ADOPT verdict; the solver import runs defaults.apply, which must agree with deduce's own value
        for v, legacy, want in ((None, '', 'True True'), ('0', '', 'False False'), ('1', '', 'True True'), (None, '1', 'False False'), ('1', '1', 'True True')):
            env = {k: x for k, x in os.environ.items() if k != 'REI_RELATIVE'} | ({} if v is None else {'REI_RELATIVE': v}) | {'REI_LEGACY_DEFAULTS': legacy}
            r = subprocess.run([sys.executable, '-c', 'from rei import engine, deduce; a = deduce.RELATIVE; from rei import solver; print(a, deduce.RELATIVE)'], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(r.stdout.strip(), want, r.stderr[-300:])

    def test_2_the_language_and_the_pools_do_not_grow(self):
        def state():
            search._POOLS.clear(); typed._ROW_POOLS.clear()
            return sorted(cosmos.OPS), sorted(cosmos.HIGHER), dump([[list(map(str, k)), [q for q, *_ in v]] for k, v in sorted(search.make_pools_count(300).items(), key=str)])
        kept = dict(search._POOLS), dict(typed._ROW_POOLS); seen = []; real = D._relative_fits

        def watch(*a): seen.append((sorted(cosmos.OPS), sorted(cosmos.HIGHER))); return real(*a)
        try:
            with solver.language(), solver.ab_ctx():
                with switch(False): off = state(); D.deduce(task(SAMPLE['relative filter']), [], 2.0)
                D._relative_fits = watch
                with switch(True): before = state(); p = D.deduce(task(SAMPLE['relative filter']), [], 20.0); after = state()
        finally:
            D._relative_fits = real; search._POOLS.update(kept[0]); typed._ROW_POOLS.update(kept[1])
        self.assertIsNotNone(p); self.assertTrue(seen); self.assertEqual(off, before); self.assertEqual(before, after)
        self.assertTrue(all(s == off[:2] for s in seen))

    def test_3_found_on_both_kernels_within_the_limits(self):
        wanted = {'filter, input': lambda x: keep(x, x[0]), 'map, input': lambda x: [v - min(x) for v in x], 'A - v': lambda x: [max(x) - v for v in x],
                  'filter, one step': lambda x: keep(x[1:], x[1]), 'map, one step': lambda x: [v + x[1] for v in x[1:]],
                  'filter, two steps': lambda x: keep(sorted(x[1:]), min(x[1:]), 3), 'reversed answer': lambda x: keep(x, x[-1])[::-1]}
        fresh = [[5, 9, 2, 7, 30, 5], [14, 3, 21, 14, 6, 2, 19], [8, 8, 1, 25]]; got = {}
        for b in BACKENDS:
            backend.apply(b); got[b] = {}
            for n, f in wanted.items():
                s0 = dict(D.RELATIVE_STATS)
                with switch(True): p, u = deduced(task(f), 12.0 if 'two' in n else 1.5)
                self.assertIsNotNone(p, n); size(p); got[b][n] = dump(p), u
                self.assertEqual(D.RELATIVE_STATS['answers'], s0['answers'] + 1, n)
                self.assertGreater(D.RELATIVE_STATS['tries'], s0['tries']); self.assertTrue(0 < D.RELATIVE_STATS['units'] - s0['units'] < u)
                with solver.language(), solver.ab_ctx():
                    for x in LISTS + fresh: self.assertEqual(execute(p, x, {}), f(x), n)
                with switch(False): self.assertIsNone(deduced(task(f), 0.3)[0], n)
        self.assertEqual(len({dump(g) for g in got.values()}), 1)                    # same programs, same units

    def test_3_every_form_means_what_it_says(self):
        """6 aggregates x (6 comparisons + 5 map bodies), on the input and behind steps: plain Python reading, both kernels, node visits."""
        rng = random.Random(4); lists = [[], [0], [-3, -3]] + [[rng.randint(-60, 60) for _ in range(rng.randint(1, 11))] for _ in range(12)]
        forms = [('filter', b, PRED[i]) for i, b in enumerate(D.RELATIVE_PREDS)] + [('map', b, BODY[i]) for i, b in enumerate(D.RELATIVE_BODIES)]
        self.assertEqual((len(forms), D.AGGREGATES), (11, tuple(AGG))); got = [0]; py = W.counting_execute(lambda k: got.__setitem__(0, got[0] + k))
        if BUILT: backend.apply('native3')
        with solver.language(), solver.ab_ctx():
            K = None
            if BUILT:
                from rei import native_exec as nx
                K = nx.kernel(); self.assertIsNotNone(K)
            for chain, step in ((X, lambda x: x), (['d_tail', X], lambda x: x[1:]), (['d_take', ['d_nsort', X], D.K(4)], lambda x: sorted(x)[:4])):
                for (kind, body, f), g, rev in itertools.product(forms, AGG, (False, True)):
                    p = D.relative_program(kind, body, g, chain, rev); size(p)
                    for x in lists:
                        try:
                            s = step(x) if x or chain != ['d_tail', X] else None; a = AGG[g](s)
                            want = [v for v in s if f(v, a)] if kind == 'filter' else [f(v, a) for v in s]
                            want = want[::-1] if rev else want
                        except (ValueError, IndexError, ZeroDivisionError, TypeError): want = None
                        got[0] = 0
                        try: y = py(p, x, {})
                        except D.ERR: y = None
                        if x: self.assertEqual(y, want, (kind, body, g, chain, rev, x))
                        if K is not None:
                            st, v, n = K.execute_one(p, x, None); self.assertEqual((v if st == 0 else None, n, st == 2), (y, got[0], False))

    def test_3_a_fit_behind_a_step_does_not_replace_an_ordinary_answer_reached_in_time(self):
        """AMENDMENT-1, the narrow guarantee: 'the tail's elements above 9' is an ordinary answer reached within the share; 'above the tail's
        first element' fits too and is met first; deduce returns the ordinary one. Nothing is claimed about fits on the input or later stages."""
        xs = [[50, 8, 3, 50, 12, 7], [40, 9, 40, 2, 11, 30], [3, 8, 60, 3, 10], [25, 9, 9, 5, 25, 14, 6]]; t = task(lambda x: [v for v in x[1:] if v > 9], xs)
        ts = [c['output'] for c in t['cases']]
        for b in BACKENDS:
            backend.apply(b)
            with solver.language(), solver.ab_ctx():
                rel = next(D.relative_candidates(['d_tail', X], [x[1:] for x in xs], ((ts, False),), float('inf')))
                self.assertTrue(D.fits(rel, t['cases']))
            real, met, s0 = D._relative, [], D.RELATIVE_STATS['answers']; D._relative = lambda *a: met.append(real(*a)) or met[-1]
            try:
                with switch(True): p, u = deduced(t, 2.0)
            finally: D._relative = real
            self.assertLess(u, 2.0e11)
            with switch(False): off = deduced(t, 2.0)[0]
            self.assertTrue(any(q is not None for q in met)); self.assertIsNotNone(off); self.assertEqual(p, off); self.assertNotIn('d_scan', dump(p))
            self.assertEqual(D.RELATIVE_STATS['answers'], s0)

    def test_3_the_fallback_answers_when_time_is_up_or_the_search_ends(self):
        backend.apply(BACKENDS[-1]); f = lambda x: keep(x[1:], x[1])  # noqa: E731
        with switch(True):
            p, u = deduced(task(f), 1.5); self.assertIn('d_scan', dump(p)); self.assertGreaterEqual(u, 1.5e11)                              # time up
            real = D.candidates_for, D.INDUCE; D.candidates_for = lambda *a: iter(())
            try: q, v = deduced(task(f), 1000.0)                                                                                              # nothing else to find
            finally: D.candidates_for, D.INDUCE = real
            self.assertEqual(q, p); self.assertLess(v, 1000e11)

    def test_4_a_constant_aggregate_is_rejected(self):
        """Every first element is 10: 'greater than the first' fits, and is the threshold 10 in disguise."""
        xs = [[10, 3, 15, 8, 40], [10, 12, 9, 31], [10, 10, 11, 2, 7]]; cs = [x[1:] for x in xs]
        outs = [keep(x, x[0]) for x in xs]
        with solver.language(), solver.ab_ctx():
            row = lambda ms: [D.run([g, X], ms) for g in ('d_head',)][0]  # noqa: E731
            self.assertTrue(D._relative_fits('filter', D.RELATIVE_PREDS[0], xs, row(xs), outs))
            heads = [p for p in D.relative_candidates(X, xs, ((outs, False),), float('inf')) if '["d_cons",["d_head"' in dump(p)]
            self.assertEqual(heads, [])
            moved = [[a + i for a in x] for i, x in enumerate(xs)]; want = [keep(x, x[0]) for x in moved]
            self.assertTrue([p for p in D.relative_candidates(X, moved, ((want, False),), float('inf')) if '["d_cons",["d_head"' in dump(p)])
            same = [[4, 9], [4, 7], [4, 5, 9]]                                         # no aggregate varies but length, sum, largest, last
            s0 = D.RELATIVE_STATS['tries']; list(D.relative_candidates(X, [c[:1] * 3 for c in same], (([[4]] * 3, False),), float('inf')))
            self.assertEqual(D.RELATIVE_STATS['tries'], s0)                            # every aggregate constant: nothing is even tested
        self.assertEqual(len(cs), 3)

    def test_5_the_rewrites_keep_the_values(self):
        real = D.short_constants; both = 0; rng = random.Random(8)
        lists = [[rng.randint(-30, 30) for _ in range(rng.randint(1, 10))] for _ in range(10)]
        with solver.language(), solver.ab_ctx():
            def val(p, x):
                try: return execute(p, x, {})
                except D.ERR: return None
            steps = D.STRUCT([]); chains = [X] + steps + [substitute(b, a) for a in steps for b in steps][::5]
            for i, chain in enumerate(chains):
                g = D.AGGREGATES[i % 6]; forms = (('filter', D.RELATIVE_PREDS[i % 6]), ('map', D.RELATIVE_BODIES[i % 5]))
                for kind, body in forms:
                    p, r = D.relative_program(kind, body, g, chain), D.relative_program(kind, body, g, chain, True)
                    D.short_constants = lambda q: q
                    try: plain = D.relative_program(kind, body, g, chain)
                    finally: D.short_constants = real
                    size(p); size(r)                                                    # every chain of at most two steps fits
                    for x in lists:
                        a, b, c, d = val(p, x), val(plain, x), val(r, x), val(['reverse', plain], x)
                        if b is not None: self.assertEqual(a, b, dump(plain)); both += 1
                        if d is not None: self.assertEqual(c, d, dump(plain))
        self.assertGreater(both, 500)

    def test_6_learned_kept_and_run_again(self):
        f, g = (lambda x: keep(x, x[0])), (lambda x: keep(x[1:], x[1]))
        backend.apply(BACKENDS[-1]); rei = solver.Rei(memory=True)
        rei.lifelong_one = False                       # the earlier lifelong path and its semantic memory; ONE REI's loop: test_7
        with solver.language(), switch(True):
            ps = [deduced_in(task(h)) for h in (f, g)]
            for p, h in zip(ps, (f, g)):
                self.assertIsNotNone(p); self.assertTrue(solver.memorable(p)); rei.learn(task(h), p, via='deduce')
            stored = [dump(q) for _, q in SM.memories(rei.g)]
            for p in ps: self.assertIn(dump(p), stored)
            new = rei.consolidate(); self.assertIn(dump(ps[0]), [dump(q) for q in new])
            name = next(n for n, e in zip(rei.names(), rei.library) if dump(e) == dump(ps[0]))
            with solver.ab_ctx(), rei._named():
                for x in ([5, 9, 2, 7], [3, 1, 8, 4, 4]):
                    self.assertEqual(execute(ps[0], x, {}), f(x)); self.assertEqual(execute([name, X], x, {}), f(x))
                    self.assertEqual(execute(['reverse', [name, X]], x, {}), f(x)[::-1])

    def test_7_learned_and_kept_by_one_reis_loop(self):
        """the lifelong default (rei/lifelong_one.py): a relative answer becomes a library entry that means the same"""
        f, g = (lambda x: keep(x, x[0])), (lambda x: keep(x[1:], x[1]))
        backend.apply(BACKENDS[-1]); rei = solver.Rei(memory=True)
        self.assertTrue(solver._defaults.lifelong_one(rei))
        with solver.language(), switch(True):
            ps = [deduced_in(task(h)) for h in (f, g)]
            for p, h in zip(ps, (f, g)):
                self.assertIsNotNone(p); rei.learn(dict(task(h), level=0), p, via='deduce')
            self.assertEqual(rei._one.stored, 2); new = rei.consolidate(); self.assertTrue(new)
            xs = [[5, 9, 2, 7], [3, 1, 8, 4, 4], [2, 6, 1, 7, 9]]
            rei.archived = []
            with solver.ab_ctx(), rei._named():
                means = [[execute([n, X], x, {}) for x in xs] for n in new]
            for h in (f, g): self.assertIn([h(x) for x in xs], means)


def deduced_in(t):
    with solver.ab_ctx(), W.work_mode(W.Meter()): return D.deduce(t, [], 1.5)


if __name__ == '__main__':
    unittest.main()
