"""PULSAR fast paths reproduce the trusted reference exactly (exnihilo/pulsar.py, docs/PULSAR.md).

Each fast path is compared with cosmos.execute / the reference enumerator / the reference sleep on the same inputs,
including the corners the reference handles: errors kept as UNDEFINED, runtime values whose kind differs from the
inferred kind (d_head of a list of lists), numeric/collection bounds, fuel exhaustion inside higher-order operators.
"""
import contextlib
import random
import unittest

from exnihilo import cosmos, pulsar, search
from exnihilo.cosmos import IDENT, OPS, HIGHER, UNDEFINED, dump, digest, infer, outputs, redundant, size
from exnihilo.domains import installed
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed

ALL_ENUM = ('child_outputs', 'fast_dump', 'scalar_bounds', 'struct_cache')


@contextlib.contextmanager
def flags(*names):
    pulsar.configure(names)
    try: yield
    finally: pulsar.configure(())


@contextlib.contextmanager
def substrate():
    with installed(A3), higher_installed(HIGHER_OPS): yield


TRICKY = [[3, 1, 2], [], [7], [5, 5, 5, 5], [99, 0, 42, 7, 7, 13, 1, 64, 2], [10 ** 11, 10 ** 11, 9], [[1, 2], [3]],
          list(range(200)), [-4, 8, -15, 16, 23, 42], [2.5, 1, 0]]


def random_program(rng, k, n, pool):
    """Random well-typed program of input kind k with about n operators over base + A3 + higher-order ops."""
    p = IDENT
    for _ in range(n):
        cur = infer(p, k, {})
        if cur == 'list' and pool and rng.random() < 0.25:
            op = rng.choice(sorted(HIGHER)); fin, fout = HIGHER[op][:2]
            F = rng.choice([f for f, fk in pool if fout in ('*', fk)] or [None])
            if F is not None: p = [op, F, p]; continue
        q = cosmos.wrap(rng, p, k, {}, [IDENT, ['d_k3', IDENT], ['length', IDENT], ['d_tail', IDENT]])
        if q == p: break
        try: size(q); p = q
        except ValueError: break
    return p


def element_pool():
    return [(['d_mul', ['input'], ['input']], 'number'), (['add', ['input'], ['d_k1', ['input']]], 'number'),
            (['d_even', ['input']], 'bool'), (['d_gt', ['input'], ['d_k5', ['input']]], 'bool'),
            (['d_head', ['d_single', ['input']]], 'number'),
            (['length', ['d_single', ['input']]], 'number')]


def subtrees_bottom_up(q, out):
    if q != IDENT and q[0] in HIGHER:
        for c in q[2:]: subtrees_bottom_up(c, out)
    else:
        for c in q[1:]: subtrees_bottom_up(c, out)
    out.append(q)


class CompositionalEvaluation(unittest.TestCase):
    """M1/M3: outputs built from cached children equal cosmos.outputs (values, serialization, fuel, errors)."""

    def check(self, progs, xs):
        for fl in (('child_outputs',), ('child_outputs', 'fast_dump'), ('child_outputs', 'scalar_bounds'), ALL_ENUM):
            with flags(*fl):
                inp = pulsar.Inputs(xs)
                for p in progs:
                    try: size(p); infer(p, 'list', {})
                    except ValueError: continue
                    cache = {id(IDENT): pulsar.seed_cache(xs)}; order = []
                    subtrees_bottom_up(p, order)
                    for q in order:  # bottom-up: every child is evaluated (and cached) before its parent
                        if q == IDENT: continue
                        out, key, vals, visits = pulsar.evaluate(q, inp, cache)
                        ref = outputs(q, xs)
                        self.assertEqual(dump(out), dump(ref), (fl, q))
                        self.assertEqual(key, dump(ref), (fl, q))
                        cache[id(q)] = (q, vals, visits)

    def test_random_programs(self):
        with substrate():
            rng = random.Random(7); pool = element_pool()
            progs = [random_program(rng, 'list', rng.randint(1, 7), pool) for _ in range(400)]
            self.check(progs, TRICKY)

    def test_runtime_kind_differs_from_inferred_kind(self):
        # d_head of a list of lists returns a list (inferred: number). Standalone it is UNDEFINED (output-kind check),
        # but under `length` the reference passes the raw value on: the cache must keep the raw value.
        with substrate():
            p = ['length', ['d_head', IDENT]]
            self.check([p, ['d_single', ['d_head', IDENT]]], [[[1, 2, 3], [4]], [[5]], [1, 2]])
            self.assertEqual(outputs(p, [[[1, 2, 3], [4]]]), [3])

    def test_fuel_exhaustion_inside_higher_order(self):
        with substrate():
            F = ['d_mul', ['add', ['input'], ['input']], ['input']]
            p = ['h_map', F, ['h_map', F, IDENT]]
            xs = [list(range(20)), list(range(40)), list(range(60)), list(range(5))]
            ref = outputs(p, xs)
            self.assertIn(UNDEFINED, ref); self.assertNotEqual(ref[0], UNDEFINED)  # some inputs run out of fuel
            self.check([p, ['reverse', p], ['h_filter', ['d_even', ['input']], p]], xs)

    def test_scalar_bounds(self):
        for x in (0, -5, 10 ** 12, 10 ** 12 + 1, -10 ** 13, True, False, 2.5, None, 'é', float('nan'), [1, True]):
            def ref():
                cosmos.bounded(x); return dump(x)
            for fl in ((), ('scalar_bounds',), ('fast_dump', 'scalar_bounds')):
                with flags(*fl):
                    for fast in (pulsar.bounded_dump, lambda v: (pulsar.bounded_scalar(v), dump(v))[1]):
                        try: want = ref()
                        except ValueError: want = 'ValueError'
                        try: got = fast(x)
                        except ValueError: got = 'ValueError'
                        self.assertEqual(got, want, (x, fl))

    def test_serialization_boundaries(self):
        """M3/M3b adoption gate: huge ints, nested, empty, mixed and error cases give the reference string or the
        reference exception class."""
        big = 10 ** 400
        vals = [[], {}, [[]], [{}], '', [0], [10 ** 12], [10 ** 12 + 1], [-(10 ** 12)], [big], big, -big, [True, 1], [1, True],
                [False], [None], [1.0], [1, 2.5], [float('inf')], float('nan'), [[1, [2, [3, [4, [5, [6, [7, [8, [9]]]]]]]]]],
                [[[[[[[[[[1]]]]]]]]]], list(range(256)), list(range(257)), ['é', 'a\u0000b'], {'b': 1, 'a': [2]}, {'k': big},
                ['x' * 9000], 'x' * 8192, 'x' * 8193, [[1] * 200] * 200, [10 ** 11] * 256, [[1, 2], 3], (1, 2), [(1, 2)], {1: 2}]
        for x in vals:
            try: cosmos.bounded(x); want = dump(x)
            except Exception as e: want = type(e).__name__
            for fl in (('child_outputs', 'fast_dump'), ('child_outputs', 'fast_dump', 'scalar_bounds'), ('child_outputs', 'scalar_bounds')):
                with flags(*fl):
                    try: got = pulsar.bounded_dump(x)
                    except Exception as e: got = type(e).__name__
                    self.assertEqual(got, want, (repr(x)[:60], fl))
                    try: pulsar.bounded_scalar(x); got2 = dump(x)
                    except Exception as e: got2 = type(e).__name__
                    self.assertEqual(got2, want, (repr(x)[:60], fl))

    def test_behaviour_keys_adversarial(self):
        """Behaviour keys (the OE identity) are byte-identical to dump(outputs) under every fast path, so the equality
        relation between behaviours is unchanged: 1 vs True vs 1.0, [] vs {} vs '', nesting, a record that looks like
        UNDEFINED, numeric/collection bounds and errors."""
        xs = [[1], [True], [1.0], [], [[1]], [[True]], [0], [False], [[], []], [10 ** 12], [10 ** 12 + 1], [1, 2.0]]
        progs = [['reverse', IDENT], ['d_head', IDENT],  # IDENT is never executed by the enumerator (level 0 uses outputs)
                 ['d_single', ['d_head', IDENT]], ['length', IDENT],
                 ['pair', ['d_head', IDENT], ['length', IDENT]], ['histogram', IDENT], ['d_product', IDENT],
                 ['equal', ['d_head', IDENT], ['d_k1', IDENT]], ['render', IDENT], ['unique', IDENT], ['sort', IDENT]]
        with substrate():
            ref_keys = {dump(p): [dump(outputs(p, [x])[0]) for x in xs] for p in progs}
            for fl in (('child_outputs',), ('child_outputs', 'fast_dump'), ('child_outputs', 'fast_dump', 'scalar_bounds')):
                with flags(*fl):
                    inp = pulsar.Inputs(xs)
                    for p in progs:
                        cache = {id(IDENT): pulsar.seed_cache(xs)}; order = []; subtrees_bottom_up(p, order); keys = None
                        for q in order:
                            if q == IDENT: continue
                            out, key, vals, visits = pulsar.evaluate(q, inp, cache); cache[id(q)] = (q, vals, visits)
                        _, dumps, _, _ = pulsar.evaluate_dumps(p, inp, cache)
                        self.assertEqual(dumps, ref_keys[dump(p)], (fl, p))
                        # the equality relation among inputs' behaviours is the reference one
                        self.assertEqual([[a == b for b in dumps] for a in dumps],
                                         [[a == b for b in ref_keys[dump(p)]] for a in ref_keys[dump(p)]], (fl, p))
            self.assertNotEqual(dump([1]), dump([True])); self.assertNotEqual(dump([1]), dump([1.0]))
            self.assertEqual(dump({'__undefined__': True}), dump(UNDEFINED))  # a reference property, kept as is

    def test_bounds_and_errors(self):
        with substrate():
            big = ['d_product', IDENT]  # exceeds the numeric bound on large lists
            progs = [big, ['d_single', big], ['d_head', IDENT], ['d_mod', ['d_head', IDENT], ['d_k0', IDENT]],
                     ['concat', IDENT, IDENT], ['render', IDENT], ['histogram', IDENT], ['graph', IDENT]]
            self.check(progs, TRICKY)


class StructuralCache(unittest.TestCase):
    """M2: size / depth / redundancy / type from cached children equal the reference walks."""

    def test_struct_info_matches_reference(self):
        with substrate():
            rng = random.Random(11); pool = element_pool(); checked = 0
            for _ in range(600):
                p = random_program(rng, 'list', rng.randint(1, 9), pool)
                sinfo = {id(IDENT): pulsar.struct_ref(IDENT, 'list')}
                for F, _ in pool: sinfo[id(F)] = pulsar.struct_ref(F, 'number')
                order = []; subtrees_bottom_up(p, order)
                for q in order:
                    if id(q) in sinfo: continue
                    try: ref = (size(q), redundant(q), infer(q, 'list', {}))
                    except ValueError: ref = 'error'
                    try:
                        info = pulsar.struct_info(q, 'list', sinfo)
                        got = 'fallback' if info is None else (info[0], info[3], info[2])
                    except ValueError: got = 'error'
                    if got != 'fallback': self.assertEqual(got, ref, q); checked += 1
                    if ref != 'error': sinfo[id(q)] = pulsar.struct_ref(q, 'list')
            self.assertGreater(checked, 1000)

    def test_self_pair_and_render_rules(self):
        sinfo = {id(IDENT): pulsar.struct_ref(IDENT, 'list')}
        r = ['reverse', IDENT]; sinfo[id(r)] = pulsar.struct_ref(r, 'list')
        r2 = ['reverse', IDENT]; sinfo[id(r2)] = pulsar.struct_ref(r2, 'list')
        self.assertTrue(pulsar.struct_info(['concat', r, r2], 'list', sinfo)[3])  # equal by value, distinct objects
        rd = ['render', IDENT]; sinfo[id(rd)] = pulsar.struct_ref(rd, 'list')
        self.assertTrue(pulsar.struct_info(['length', rd], 'list', sinfo)[3])
        self.assertFalse(sinfo[id(rd)][3])


class Cap(Exception):
    pass


class Counting(search.Enumerator):
    def _observe(self, r, q, lvl, key):
        if self.n >= self.cap: raise Cap()


def run_enum(cases, cap, flags_on, macros=(), op_cost=None, pool=None):
    with flags(*flags_on):
        e = Counting(cases, macros); e.cap = cap; e.op_cost = dict(op_cost or {})
        if pool is not None: e.pools = pool
        try: e.run(1e9, max_level=12)
        except Cap: pass
    lv = {r: {L: [(dump(q), k) for q, k in items] for L, items in sorted(v.items())} for r, v in e.levels.items()}
    return {'n': e.n, 'seen': {r: sorted(v) for r, v in e.seen.items()}, 'levels': lv, 'state': digest(e.state())}


class EnumeratorEquivalence(unittest.TestCase):
    """The enumerator with any combination of fast paths makes the same decisions in the same order."""

    def compare(self, cases, cap, **kw):
        ref = run_enum(cases, cap, (), **kw)
        for fl in (('child_outputs',), ('struct_cache',), ('child_outputs', 'fast_dump'), ALL_ENUM):
            self.assertEqual(run_enum(cases, cap, fl, **kw), ref, fl)
        return ref

    def test_lists_with_higher_order_substrate(self):
        with substrate():
            pool = {('number', 'number'): [(f, 2) for f, k in element_pool() if k == 'number'],
                    ('number', 'bool'): [(f, 2) for f, k in element_pool() if k == 'bool']}
            xs = [[3, 1, 2], [9, 9, 4, 0], [7], [], [[1], [2, 3]], [5, 2, 8, 6, 1]]
            ref = self.compare({'t': {'train': xs, 'probe': xs}}, 3000, pool=pool)
            self.assertEqual(ref['n'], 3000)

    def test_macros_and_grammar_costs(self):
        with substrate():
            xs = [[3, 1, 2], [9, 9, 4, 0], [7, 7], [5, 2, 8, 6, 1]]
            macros = [('list', ['d_tail', ['reverse', IDENT]], 1), ('list', ['sort', ['unique', IDENT]], 2)]
            self.compare({'t': {'train': xs, 'probe': xs}}, 2000, macros=macros, op_cost={'reverse': 2, 'sum': 3}, pool={})

    def test_several_worlds_and_kinds(self):
        cases = {'a': {'train': ['Red red blue', 'one two three', 'A B A C'], 'probe': ['x']},
                 'b': {'train': [[{'a': 1, 'b': 0}, {'a': 2, 'b': 1}], [{'a': 5, 'b': 1}], [{'a': 0, 'b': 0}, {'a': 1, 'b': 1}]], 'probe': [[]]}}
        self.compare(cases, 1500)


class SleepCorpus(unittest.TestCase):
    """M5: the incremental sleep corpus yields the same campaign state hash as the full rebuild."""

    def campaign(self, fl, trials=400, seed=3):
        with flags(*fl):
            s = cosmos.new_state(seed, cosmos.initial_cases()); s['mode'] = 'portfolio'
            for _ in range(trials): cosmos.step(s, mode='portfolio')
            return digest(s), len(s['lib'])

    def test_portfolio_state_hash(self):
        ref = self.campaign(())
        self.assertEqual(self.campaign(('sleep_corpus',)), ref)
        self.assertEqual(self.campaign(('step_refs',)), ref)
        self.assertEqual(self.campaign(('fit_model_fast',)), ref)
        self.assertEqual(self.campaign(('sleep_corpus', 'step_refs', 'fit_model_fast')), ref)
        self.assertGreater(ref[1], 0)  # sleep promoted abstractions, so the corpus path was exercised


class FitModel(unittest.TestCase):
    def test_fit_model_matches_including_aborts(self):
        items = [('list', ['sort', ['reverse', IDENT]]), ('list', ['length', ['sum', IDENT]]),
                 ('list', ['add', ['length', IDENT], ['sum', IDENT]]), ('list', ['words', IDENT]),  # words on a list: aborts after counting
                 ('text', ['concat', ['words', IDENT], ['chars', ['lower', IDENT]]]), ('nokind', ['reverse', IDENT]),
                 ('list', ['p_x', IDENT]), ('list', ['input', IDENT])]
        kinds = {'list': 'list', 'text': 'text'}
        ref = cosmos.fit_model(items, kinds)
        with flags('fit_model_fast'): self.assertEqual(cosmos.fit_model(items, kinds), ref)
        self.assertIn('input|list', ref)


class Refs(unittest.TestCase):
    def test_refs_iter_matches_refs(self):
        progs = [IDENT, ['p_a', IDENT], ['concat', ['p_b', ['p_a', IDENT]], ['reverse', ['p_c', IDENT]]],
                 ['h_map', ['p_f', ['input']], ['p_g', IDENT]]]
        for p in progs: self.assertEqual(pulsar.refs_iter(p), cosmos.refs(p))
        for bad in ([], [1], 'input', ['concat', [], IDENT]):
            with self.assertRaises(ValueError): cosmos.refs(bad)
            with self.assertRaises(ValueError): pulsar.refs_iter(bad)


class Flags(unittest.TestCase):
    def test_default_off_and_unknown_rejected(self):
        pulsar.configure(())
        self.assertFalse(any(pulsar.FLAGS.values()))
        with self.assertRaises(ValueError): pulsar.configure(['warp_drive'])
        pulsar.configure(())


if __name__ == '__main__':
    unittest.main()


class Profiles(unittest.TestCase):
    def tearDown(self): pulsar.profile('legacy')

    def test_profiles_switch_flags_and_pool(self):
        self.assertEqual(pulsar.profile(), 'legacy')
        self.assertFalse(any(pulsar.FLAGS.values())); self.assertEqual(pulsar.POOL['mode'], 'time')
        pulsar.profile('reference'); self.assertFalse(any(pulsar.FLAGS.values())); self.assertEqual(pulsar.POOL['mode'], 'count')
        pulsar.profile('accelerated')
        self.assertEqual(sorted(k for k, v in pulsar.FLAGS.items() if v), sorted(pulsar.ADOPTED)); self.assertEqual(pulsar.POOL['mode'], 'count')
        with self.assertRaises(ValueError): pulsar.profile('turbo')

    def test_frozen_runners_and_stamp(self):
        for s in ('rs1_confirm.py', 'ca2_confirm.py', 'sealed_panel_dc.py'): self.assertTrue(pulsar.frozen_runner(s), s)
        # pulsar_bench.py became frozen on 2026-12-02: PREREG_PROP1A pins its whole import closure, including it
        self.assertTrue(pulsar.frozen_runner('pulsar_bench.py'))
        self.assertFalse(pulsar.frozen_runner('genesis_witness_check.py'))
        pulsar.profile('accelerated'); st = pulsar.stamp(seed=3, budget={'seconds': 10})
        for k in ('commit', 'dirty', 'profile', 'mechanisms', 'pool', 'seed', 'budget', 'python', 'platform'): self.assertIn(k, st)
        self.assertEqual(st['profile'], 'accelerated'); self.assertEqual(set(st['mechanisms']), set(pulsar.ADOPTED))

    def test_count_pool_is_deterministic_and_keyed_apart(self):
        with substrate():
            legacy_key = search.pool_key(); pulsar.profile('reference')
            self.assertNotEqual(search.pool_key(), legacy_key)
            a = search.make_pools_count(300); b = search.make_pools_count(300)
            self.assertEqual(dump([[list(k), v] for k, v in sorted(a.items())]), dump([[list(k), v] for k, v in sorted(b.items())]))

    def test_accelerated_keeps_campaign_hash(self):
        def run(p):
            pulsar.profile(p); s = cosmos.new_state(5, cosmos.initial_cases()); s['mode'] = 'portfolio'
            for _ in range(300): cosmos.step(s, mode='portfolio')
            return digest(s)
        self.assertEqual(run('accelerated'), run('legacy'))
