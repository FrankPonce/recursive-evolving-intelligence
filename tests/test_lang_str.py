"""LANG-STR on the shared type system (rei/lang_str.py, rei/seqtypes.py, rei/seqops.py): exact Python semantics through
rei/to_python.py (kernel vs compiled on enumerated programs), activation by declared type, switch-off identity,
deterministic pools, and the bidir sequence backward step reaching string programs beyond the forward table."""
import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import engine  # noqa: E402,F401
from rei import lang_str as LS  # noqa: E402
from rei import seqtypes as ST  # noqa: E402
from rei import to_python as TP  # noqa: E402

CHARS = 'abcXYZ019 ,.-_!aeiouß'


def rand_text(rng):
    return ''.join(rng.choice(CHARS) for _ in range(rng.randint(0, 9)))


def rand_value(rng, t):
    if t == ST.Str: return rand_text(rng)
    if t == ST.Int: return rng.randint(-5, 12)
    if t == ST.Char: return rng.choice(CHARS)
    if t == ST.Seq(ST.Str): return [rand_text(rng) for _ in range(rng.randint(0, 4))]
    if isinstance(t, ST.Tup): return [rand_value(rng, i) for i in t.items]
    return [rng.randint(-9, 9) for _ in range(rng.randint(0, 5))]


def outcome(f, x):
    try:
        v = f(x)
        return ('ok', json.dumps(v, sort_keys=True), repr(v))
    except (ValueError, TypeError, KeyError, OverflowError, ZeroDivisionError, IndexError) as e:
        return ('err', type(e).__name__, str(e))


def typed_task(pairs, tin, tout):
    return ST.declare([{'input': a, 'output': b} for a, b in pairs], ST.parse_type(tin), ST.parse_type(tout))


class LangStrTest(unittest.TestCase):
    def _programs(self, ctx, task, seconds=0.6):
        from exnihilo import search, pulsar
        pulsar.profile('accelerated')
        xs = [c['input'] for c in task['cases']]
        with LS.task_context(task), ctx():
            e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(seconds)
            return [t['program'] for t in e.trials]

    def test_differential_kernel_vs_compiled(self):
        from rei.solver import language, ab_ctx
        from exnihilo import reasoning
        from exnihilo.cosmos import execute
        from exnihilo.lineage import Lineage
        g = Lineage(str(engine.LINEAGE)).fork()
        rng = random.Random(20261220)
        tasks = [typed_task([('ab c', 'AB C'), ('Hello, World', 'HELLO, WORLD'), ('x1-y_', 'X1-Y_')], 'Str', 'Str'),
                 typed_task([(['hello', 'l'], 'heo'), (['a b', ' '], 'ab')], 'Pack[Str,Char]', 'Str'),
                 typed_task([(['a,b', ','], ['a', 'b']), (['x', ','], ['x'])], 'Pack[Str,Str]', 'Seq[Str]')]
        total = 0
        with language():
            for profile, ctx in (('own', ab_ctx), ('reibest', lambda: reasoning._context('decompose-v1', g))):
                for task in tasks:
                    ti, _ = ST.task_types(task)
                    progs = [p for p in self._programs(ctx, task) if LS.uses_layer(p)]
                    self.assertGreater(len(progs), 30)
                    mism = 0
                    for p in progs:
                        f = TP.load(TP.compile_program(p, profile))
                        for _ in range(5):
                            x = ST.encode(rand_value(rng, ti), ti)
                            with LS.task_context(task), ctx():
                                want = outcome(lambda v: execute(p, v, {}), x)
                            if want != outcome(f, x):
                                mism += 1
                    self.assertEqual(mism, 0, (profile, task['types']))
                    total += len(progs)
        self.assertGreater(total, 300)

    def test_tables(self):
        self.assertEqual(TP.check_tables_str(), [])
        self.assertEqual(TP.check_tables(), [])

    def test_activation_by_type(self):
        from exnihilo import cosmos, typed
        before = (set(cosmos.OPS), set(cosmos.HIGHER))
        for t in ({'cases': [{'input': [1, 2], 'output': [2, 1]}]}, typed_task([([1, 2], [2, 1])], 'Seq[Int]', 'Seq[Int]')):
            with LS.task_context(t) as pl:
                self.assertEqual((set(cosmos.OPS), set(cosmos.HIGHER)), before)
        with LS.task_context(typed_task([([[1, 2], 1], 2)], 'Pack[Seq[Int],Int]', 'Int')):
            self.assertEqual(set(cosmos.OPS) - before[0], {'d_a0l', 'd_a1n'})
        with LS.task_context(typed_task([('ab', 2)], 'Str', 'Int')):
            self.assertEqual(set(cosmos.OPS) - before[0], set(LS.LAYER))
            self.assertEqual(set(cosmos.HIGHER) - before[1], set(typed.SPECS) - before[1])
        self.assertEqual((set(cosmos.OPS), set(cosmos.HIGHER)), before)

    def test_pools_independent_of_per_task_ops(self):
        from rei.solver import language, ab_ctx
        from exnihilo import search, pulsar
        pulsar.profile('accelerated')
        a = typed_task([('ab', 'b')], 'Str', 'Str')
        b = typed_task([(['ab', 1], 'b')], 'Pack[Str,Int]', 'Str')
        with language(), ab_ctx():
            with LS.task_context(a):
                ka = search.pool_key(); pa = search.make_pools_count(300)
            with LS.task_context(b):
                kb = search.pool_key(); pb = search.make_pools_count(300)
        self.assertEqual(ka, kb)
        self.assertEqual(json.dumps(sorted(map(list, pa.items()))), json.dumps(sorted(map(list, pb.items()))))
        self.assertTrue(any('d_cup' in json.dumps(q) for q, _ in pa[('number', 'number')]))

    def test_backward_in_bidir(self):
        """Programs beyond the forward table via the sequence backward step; they generalize to unseen cases and compile
        exactly (scored on raw strings through the boundary wrapper)."""
        from rei import solver
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        cases = [
            ([('a b c', 'c b a'), ('hello big world', 'world big hello')], 'Str', 'Str', ('one two three', 'three two one')),
            ([('a b', 'a_b'), ('x  y z', 'x__y_z')], 'Str', 'Str', ('p q  r', 'p_q__r')),
            ([(['banana', 'a'], 'bnn'), (['hello', 'l'], 'heo')], 'Pack[Str,Char]', 'Str', (['mississippi', 's'], 'miiippi')),
        ]
        old = solver.LANG_STR; solver.LANG_STR = True
        try:
            rei = Rei(components=('bidir',))
            with language():
                for pairs, tin, tout, held in cases:
                    t = typed_task(pairs, tin, tout)
                    with work_mode(Meter()), rei.exam():
                        r = rei.solve(t, 3.0)
                    self.assertIsNotNone(r['program'], pairs)
                    ti, to = ST.parse_type(tin), ST.parse_type(tout)
                    h = [{'input': ST.encode(held[0], ti), 'output': ST.encode(held[1], to)}]
                    self.assertTrue(r['ok'](t['cases'] + h), r['program'])
                    src = TP.compile_program(r['program'], 'own') + TP.boundary_wrapper(ti, to)
                    f = TP.load(src, 'rei_entry')
                    args = held[0] if isinstance(ti, ST.Tup) else [held[0]]
                    self.assertEqual(f(*args), held[1])
        finally:
            solver.LANG_STR = old

    def test_raw_strings_through_the_real_solve_path(self):
        """Raw strings through Rei.solve, with declared types (the ARGCOMP-1 / CS-1 defect: these were never encoded)
        and without: the solver gets code points, the program is right on unseen raw cases, and a declared Char output
        is honoured (inference alone would call it Str). Nothing here encodes the task beforehand."""
        from rei import solver
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        up = [{'input': a, 'output': a.upper()} for a in ('ab c', 'Hello', 'x1y')]
        first = [{'input': a, 'output': a[0]} for a in ('abc', 'zed', 'q9')]
        cases = [(up, 'Str', 'Str', {'input': 'mixed Case 7', 'output': 'MIXED CASE 7'}),
                 (up, None, None, {'input': 'mixed Case 7', 'output': 'MIXED CASE 7'}),
                 (first, 'Str', 'Char', {'input': 'hello', 'output': 'h'})]
        seen, real, old = [], Rei._solve, solver.LANG_STR

        def spy(self, task, seconds, offer=None):
            seen.append(task['cases'][0]); return real(self, task, seconds, offer)
        solver.LANG_STR = True; Rei._solve = spy
        try:
            rei = Rei(memory=False)
            with language():
                for cs, tin, tout, held in cases:
                    task = {'cases': cs}
                    if tin: task['types'] = {'scheme': ST.SCHEME, 'in': tin, 'out': tout}
                    seen.clear()
                    with work_mode(Meter()), rei.exam():
                        r = rei.solve(task, 3.0)
                    self.assertFalse(ST.has_str(seen[0]['input']) or ST.has_str(seen[0]['output']), (tin, tout))
                    self.assertEqual(type(seen[0]['output']) is int, tout == 'Char')
                    self.assertIsNotNone(r['program'], (tin, tout))
                    self.assertTrue(r['ok'](cs + [held]), r['program'])
        finally:
            solver.LANG_STR = old; Rei._solve = real

    def test_solver_switch_off_untouched(self):
        from rei import solver
        self.assertFalse(solver.LANG_STR)


if __name__ == '__main__':
    unittest.main()
