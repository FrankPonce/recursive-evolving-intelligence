"""NATIVE-CORE 2b: the work meter in Rust does exactly what work.Meter does."""
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rei import native_meter, solver, work
from tests.native_build import needs_native

ROOT = Path(__file__).resolve().parents[1]
KEYS = work.COUNTERS + work.RECORDED + ('exhausted',)


def outcome(f, *a, **k):
    try: v = f(*a, **k); return 'returned', type(v), v
    except BaseException as e: return 'raised', type(e), str(e)


def solves(mode):
    """three whole solves with the meter in `mode`: answer, route, every counter, units, and where the allowance ended"""
    from rei.native_enum import rei_native
    solver.BIDIR_ENUMERATOR or solver.Rei(); native_meter.MODE = mode; native_meter.install(rei_native)
    xs = [[3, 1, 2], [5, 4, 9, 9], [7, 2], [1, 0, 6, 8, 2]]; out = []
    for f in (lambda x: x[::-1] + x, lambda x: sorted(x) + [len(x)], lambda x: [a * a - b + 7 for a, b in zip(x, x[::-1])]):
        m = work.Meter(); rei = solver.Rei(mode='single-shot')
        if isinstance(m, rei_native.MeterCore) != (mode == 'native'): raise AssertionError(f'{mode}: a meter of class {type(m)}')
        with solver.language(), work.work_mode(m), rei.exam(): a = rei.solve({'cases': [{'input': x, 'output': f(x)} for x in xs]}, 1.0)
        out.append({'program': a.get('program'), 'via': a.get('via'), 'counters': dict(m.c), 'units': m.solves[0]['units'], 'exhausted_at': m.solves[0]['exhausted_at']})
    return out


@needs_native
class NativeMeter(unittest.TestCase):
    def setUp(self):
        from rei.native_enum import rei_native
        self.rn = rei_native; self.old = native_meter.MODE, native_meter.LOG, dict(native_meter.COUNTS), work.NEW_METER[0]; self.mode('native')

    def tearDown(self):
        native_meter.MODE, native_meter.LOG = self.old[:2]; native_meter.COUNTS.update(self.old[2]); work.NEW_METER[0] = self.old[3]

    def mode(self, m): native_meter.MODE = m; native_meter.install(self.rn)

    def pair(self, rates=None):
        fast = work.Meter(rates); native_meter.uninstall(); python = work.Meter(rates); native_meter.install(self.rn)
        self.assertIs(type(python), work.PLAIN_METER); self.assertIsInstance(fast, self.rn.MeterCore); self.assertIsInstance(fast, work.Meter)
        return python, fast

    def equal(self, a, b):
        self.assertEqual(list(a.c.items()), list(b.c.items())); self.assertEqual([type(v) for v in a.c.values()], [type(v) for v in b.c.values()])
        self.assertEqual((a.limit, a.defer, a.units_rate, a.rates), (b.limit, b.defer, b.units_rate, b.rates))

    def both(self, a, b, name, *args, **kw):
        x, y = outcome(getattr(a, name), *args, **kw), outcome(getattr(b, name), *args, **kw)
        self.assertEqual(x, y, (name, args)); self.equal(a, b); return x

    def test_random_histories(self):
        r = random.Random(3); raised = labels = 0; seen = set()
        for history in range(300):
            a, b = self.pair(None if history % 3 else work.PROVISIONAL_RATES)
            if history % 10 == 0:
                for m in (a, b): m.c['generated'] += 4 * 2**53 // m.units_rate['generated']      # a long life: beyond exact floats
            for _ in range(120):
                k = r.random()
                if k < 0.6:
                    x = self.both(a, b, 'charge', r.choice(KEYS), *r.choice(((), (1,), (r.randrange(1000),), (0,), (-r.randrange(5),))))
                    if x[0] == 'raised': raised += 1; seen.add(x[2])
                elif k < 0.7: x = self.both(a, b, 'check'); labels += x[0] == 'raised'
                elif k < 0.78: self.both(a, b, 'units')
                elif k < 0.86: self.both(a, b, 'seconds')
                elif k < 0.93: v = r.choice((None, a.units(), a.units() + r.randrange(10**9), a.units() - 1)); a.limit = v; b.limit = v
                elif k < 0.97: v = r.randrange(3); a.defer = v; b.defer = v
                else:
                    key, n = r.choice(KEYS), r.randrange(50)                                      # others change the dictionary directly
                    for m in (a, b): m.c[key] += n
        self.assertGreater(raised, 1000); self.assertGreater(labels, 100); self.assertEqual(seen, set(work.COUNTERS))
        x, y = a.snapshot(), b.snapshot(); self.assertEqual(json.dumps(x), json.dumps(y))

    def test_unusual_values_go_to_python(self):
        huge = 2**70
        for change in (lambda m: setattr(m, 'limit', huge), lambda m: setattr(m, 'limit', 1.5), lambda m: setattr(m, 'limit', True), lambda m: setattr(m, 'limit', 'x'),
                       lambda m: m.c.update(generated=huge), lambda m: m.c.update(generated=1.5), lambda m: m.c.update(generated=True), lambda m: m.c.pop('retrieval'),
                       lambda m: setattr(m, 'units_rate', dict(m.units_rate, executed=0.5)), lambda m: setattr(m, 'units_rate', dict(m.units_rate, executed=huge)),
                       lambda m: setattr(m, 'units_rate', {}), lambda m: setattr(m, 'defer', huge), lambda m: setattr(m, 'defer', None), lambda m: setattr(m, 'c', dict(m.c, executed=5)), lambda m: None):
            for call in (('charge', 'generated'), ('charge', 'generated', 2.5), ('charge', 'generated', huge), ('charge', 'generated', True), ('charge', 'generated', 'x'), ('charge', 'generated', 2**63 - 1),
                         ('charge', 'no such counter'), ('charge', 7), ('charge', ['x']), ('charge', 'visits_actual', 3), ('charge', 'retrieval'), ('charge',), ('units',), ('check',), ('seconds',)):
                a, b = self.pair()
                for m in (a, b): m.limit = 10**6; change(m)
                x, y = outcome(getattr(a, call[0]), *call[1:]), outcome(getattr(b, call[0]), *call[1:])
                if len(call) > 1 or call[0] != 'charge': self.assertEqual(x, y, call)
                else: self.assertEqual(x[:2], y[:2])                          # no argument at all: the same class of error, another text
                self.equal(a, b)
        a, b = self.pair(); self.both(a, b, 'charge', 'executions', n=4); self.both(a, b, 'charge', k='executions', n=4)
        self.both(a, b, 'charge', ''.join(['execu', 'tions'])); a.limit = b.limit = 1
        self.assertEqual(self.both(a, b, 'charge', ''.join(['execu', 'tions']))[0], 'raised')

    def test_replaced_methods_and_classes(self):
        """what the memo of concepts, the cancelable cover member and Gate 0 do with a meter"""
        for m in self.pair():
            log = []; real = m.charge; self.assertTrue(work.own_methods(m)); self.assertTrue(work.own_methods(m, ('charge',)))
            def logging(k, n=1): log.append((k, n)); real(k, n)
            m.charge = logging; m.charge('executions', 3); self.assertFalse(work.own_methods(m)); del m.charge
            self.assertEqual((log, m.c['executions']), ([('executions', 3)], 3)); self.assertTrue(work.own_methods(m)); cls = type(m)

            class Cancelable(cls):
                def charge(self, k, n=1):
                    if self.stop: raise work.WorkExhausted('cancelled')
                    return cls.charge(self, k, n)
            m.stop = False; m.__class__ = Cancelable; m.charge('executions'); self.assertEqual(m.c['executions'], 4); self.assertFalse(work.own_methods(m)); m.stop = True
            with self.assertRaisesRegex(work.WorkExhausted, 'cancelled'): m.charge('executions')
            m.__class__ = cls; m.charge('executions'); self.assertEqual(m.c['executions'], 5); self.assertTrue(work.own_methods(m))

        class Tracked(work.Meter):
            made = []
            def __init__(self, *a): super().__init__(*a); Tracked.made.append(self)
        t = Tracked(); t.charge('executed'); self.assertIs(type(t), Tracked); self.assertTrue(work.own_methods(t)); old = work.Meter
        try: work.Meter = Tracked; self.assertIs(type(work.Meter()), Tracked); self.assertEqual(len(Tracked.made), 2)
        finally: work.Meter = old
        self.assertFalse(work.own_methods(object()))

    def test_native_searches_accept_it(self):
        from rei import native_factorial
        for m in self.pair():
            with work.work_mode(m): self.assertIsNone(native_factorial._meter_state()[1])

    def test_check_mode(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, 'log'); native_meter.LOG = str(log); self.mode('check'); m = work.Meter(); m.limit = 10**7; n = native_meter.COUNTS['calls']
            with self.assertRaises(work.WorkExhausted):
                for _ in range(1000): m.charge('executions'); m.seconds()
            self.assertTrue(work.own_methods(m)); self.assertGreater(native_meter.COUNTS['calls'], n); self.assertFalse(log.exists())
            fast = native_meter._CLASSES[self.rn.MeterCore, 'native']

            class Wrong(fast):
                def units(self): return super().units() + 1
            w = native_meter._checked(Wrong)(); w.units(); self.assertIn('DIFFERENT units', log.read_text(encoding='utf-8'))

    def test_solves_are_equal(self):
        """answers, routes, charged work and where the allowance ends, in Python, in Rust and with every call compared"""
        got = {}
        with tempfile.TemporaryDirectory() as d:
            native_meter.LOG = str(Path(d, 'log')); before = native_meter.COUNTS['calls']
            for mode in ('python', 'python', 'native', 'check'): got[mode] = solves(mode)       # twice Python: see the next test
            self.assertFalse(Path(d, 'log').exists())
        self.assertEqual(got['native'], got['python']); self.assertEqual(got['check'], got['python']); self.assertGreater(native_meter.COUNTS['calls'], before + 1000)

    def test_solves_are_equal_in_any_order(self):
        """Job core3: cache_build_calls was 6 in Python, 4 in Rust. It counts uncharged builds of process-wide caches, so the arm that runs first makes them.
        Fresh processes, one per order: Python alone shows that dependence, and at the same place in the order Rust gives every counter Python gives."""
        env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}; got = {}
        for order in ('python python', 'python native', 'native python', 'native native'):
            code = f'import json; from tests.test_native_meter import solves; print("ROWS" + json.dumps([solves(m) for m in {order.split()!r}]))'
            r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr[-2000:])
            got[order] = json.loads(r.stdout.split('ROWS')[1])
        first, second = got['python python']; changed = {k for a, b in zip(first, second) for k in a['counters'] if a['counters'][k] != b['counters'][k]}
        print('ORDER counters that differ between two Python passes in one process:', sorted(changed), 'cache_build_calls', [[r['counters']['cache_build_calls'] for r in x] for x in (first, second)], file=sys.stderr)
        self.assertIn('cache_build_calls', changed); self.assertLessEqual(changed, set(work.RECORDED))      # history alone, and never charged work
        for order, rows in got.items():
            for place in (0, 1): self.assertEqual(rows[place], got['python python'][place], (order, place))

    def test_switches(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
        code = 'from rei import native_enum, work; m = work.Meter(); print(isinstance(m, native_enum.rei_native.MeterCore), type(m).__name__)'
        go = lambda c=code, **e: subprocess.run([sys.executable, '-c', c], cwd=ROOT, env=dict(env, **e), capture_output=True, text=True)
        self.assertEqual(go().stdout.strip(), 'True Fast'); self.assertEqual(go(REI_METER='check').stdout.strip(), 'False Checked')
        self.assertEqual(go(REI_METER='python').stdout.strip(), 'False Meter'); self.assertEqual(go(REI_LEGACY_DEFAULTS='1').stdout.strip(), 'False Meter')
        self.assertEqual(go(REI_LEGACY_DEFAULTS='1', REI_METER='native').stdout.strip(), 'True Fast'); self.assertNotEqual(go(REI_METER='rust').returncode, 0)
        self.assertEqual(go('from rei import backend; backend.apply("python"); ' + code).stdout.strip(), 'False Meter')


if __name__ == '__main__': unittest.main()
