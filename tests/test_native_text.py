"""NATIVE-CORE 2a: cosmos.dump and NEURO-C2's property bytes in Rust equal the Python ones."""
import collections
import enum
import json
import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from rei import native_text, neuro_c2, solver, value_pool, work
from exnihilo import cosmos
from tests.native_build import needs_native

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ['', 'a', 'abc', 'A b', '"', '\\', '\n\r\t\b\f', '\x00\x1f', '\x7f', '\x80', '\xe9', '\u20ac', '\u2028', '\uffff', '\U0001f600', 'x\U0010ffffy', '/', "'"]
FLOATS = [0.0, -0.0, 1.0, -1.5, 0.1, 1 / 3, 1e15, 1e16, 1e17, 123456789012345680.0, 1e-4, 1e-5, 9.999e-5, 5e-324, 1.7976931348623157e308, 2.5e-310, 1e22, 1e23, 4.35, 0.30000000000000004]
INTS = [0, 1, -1, 9, 10, 99, 100, 10**12, -10**12, 2**53, 2**63 - 1, -2**63]


class Number(int): pass
class Words(str): pass
class Items(list): pass
class Color(enum.IntEnum): RED = 1


def outcome(f, *a):
    try: return f(*a)
    except Exception as e: return type(e), str(e)


def value(r, depth=0):
    k = r.random()
    if depth < 5 and k < 0.35: return [value(r, depth + 1) for _ in range(r.choice((0, 1, 2, 3, 6)))]
    if depth < 5 and k < 0.45: return {r.choice(TEXTS) + str(r.randrange(30)): value(r, depth + 1) for _ in range(r.randrange(5))}
    if k < 0.70: return r.choice((r.randrange(-9, 10), r.randrange(-10**6, 10**6), r.choice(INTS)))
    if k < 0.80: return r.choice((r.choice(FLOATS), r.uniform(-100, 100), r.randrange(-50, 50) / 4))
    if k < 0.90: return ''.join(r.choice(TEXTS) for _ in range(r.randrange(4)))
    return r.choice((True, False, None))


@needs_native
class NativeText(unittest.TestCase):
    def setUp(self):
        from rei.native_enum import rei_native
        self.rn = rei_native; self.old = native_text.MODE, native_text.LOG, dict(native_text.COUNTS)

    def tearDown(self):
        native_text.MODE, native_text.LOG = self.old[:2]; native_text.COUNTS.update(self.old[2]); native_text.install(self.rn)

    def same(self, x):
        got = self.rn.dump_text(x); self.assertIsNotNone(got, repr(x)); self.assertEqual(got, cosmos.dump_python(x)); self.assertIs(type(got), str)

    def test_plain_values(self):
        for x in [None, True, False, [], {}, (), [[]], (1, (2, 'a')), {'b': 1, 'a': [2, {'z': None, 'y': 1.0}]}, *TEXTS, *FLOATS, *INTS]:
            self.same(x); self.same([x, x]); self.same({'k': x})
        for i in range(0x3000): self.same(chr(i))
        self.same({t: i for i, t in enumerate(TEXTS)})                     # order of the keys: by code point

    def test_random_values(self):
        r = random.Random(7)
        for _ in range(20000): self.same(value(r))

    def same_float(self, f):
        """the same text, or left to Python; returns whether f is a tie: exactly between its text and the next number of as many digits"""
        got, want = self.rn.dump_text([f]), cosmos.dump_python([f]); self.assertEqual(cosmos.dump([f]), want)
        shown = len(Decimal(repr(f)).normalize().as_tuple().digits); exact = Decimal(f).as_tuple().digits
        while exact[-1:] == (0,) and len(exact) > 1: exact = exact[:-1]
        tie = len(exact) == shown + 1 and exact[-1] == 5
        if tie: self.assertIsNone(got, repr(f))
        elif got is None: self.left += 1                                  # so close to a tie that Rust does not decide
        else: self.assertEqual(got, want)
        return tie

    def test_random_floats(self):
        r = random.Random(8); n = 0; self.left = 0
        while n < 60000:
            f = struct.unpack('d', r.randbytes(8))[0]
            if f == f and abs(f) != float('inf'): self.same_float(f); n += 1
        for _ in range(20000): self.same_float(round(r.uniform(-1000, 1000), r.randrange(6)))
        self.assertLess(self.left, 40)

    def test_floats_halfway_between_two_texts(self):
        r = random.Random(11); ties = self.left = 0
        for sign in (1, -1):
            for whole in range(2**50, 2**51, 2**50 // 500):                 # the fault of round 1: -2222406270557316.25
                for part in (0.25, 0.75): ties += self.same_float(sign * (whole + r.randrange(1000) + part))
            for f in (2222406270557316.25, 2.0**-24, 2.0**-25): self.assertTrue(self.same_float(sign * f))
        self.assertGreater(ties, 1000)
        for e in range(-1074, 1024): self.same_float(math.ldexp(1.0, e))
        more = 0
        for e in range(-60, 60):                                          # floats with few binary digits: short exact values
            for _ in range(300):
                z = r.randrange(53); more += self.same_float(math.ldexp((2**52 | r.getrandbits(52)) >> z << z, e - 52))
        self.assertGreater(more, 200)

    def test_unusual_values_are_left_to_python(self):
        loop = []; loop.append(loop); twice = []; twice += [twice, twice]; deep = []
        for _ in range(100): deep = [deep]
        endless = []
        for _ in range(100000): endless = [endless]
        cases = [2**63, -2**63 - 1, 10**400, float('nan'), float('inf'), [1, float('-inf')], Number(3), Words('a'), Items([1]), Color.RED, {1: 2}, {'a': 1, 2: 3}, {None: 1}, {Words('k'): 1},
                 '\ud800', ['a', '\udfff'], {'\ud800': 1}, {1, 2}, b'x', object, 1j, collections.OrderedDict(b=1, a=2), loop, twice, deep, endless]
        for x in cases:
            self.assertIsNone(self.rn.dump_text(x)); self.assertEqual(outcome(cosmos.dump, x), outcome(cosmos.dump_python, x))
        while endless: endless = endless[0]                               # taken apart by hand: no deep recursion in the clean-up

    def props(self, vals, targets): return bytes(value_pool.props_py(v, t) for v, t in zip(vals, targets))

    def test_property_bytes(self):
        r = random.Random(9); small = lambda: r.choice((r.randrange(4), r.randrange(4) / 2, '', 'a', 'ab', 'b', True, False, None, [], [1], [1, 2], [[1], 'a'], {'a': 1}, {}, -0.0, 0.0))
        left = 0
        for _ in range(30000):
            n = r.randrange(1, 5); some = lambda: r.choice((small(), [small() for _ in range(r.randrange(4))], value(r, 3)))
            vals, targets = [some() for _ in range(n)], [some() for _ in range(r.choice((n, n, n + 1)))]
            got = self.rn.prop_bytes(vals, targets)
            if got is None: left += 1
            else: self.assertEqual(got, self.props(vals, targets), (vals, targets)); self.assertIs(type(got), bytes)
        self.assertLess(left, 6000)                                       # only numbers beyond 2**53 are left to Python here
        for vals, targets in (([2**53 + 1], [2**53]), ([(1,)], [1]), ([float('nan')], [1]), ([Number(1)], [1]), (['\ud800'], ['a']), ((1,), [1])):
            self.assertIsNone(self.rn.prop_bytes(vals, targets))

    def test_pool_entries(self):
        r = random.Random(10); targets = [[3, 1, 2], [4, 4], [0]]
        entries = [([str(i)], [[r.randrange(5) for _ in range(r.randrange(5))] for _ in targets], 0) for i in range(300)]
        entries += [([str(i)], [r.randrange(5) for _ in targets], 1) for i in range(100)]; got = {}
        for mode in ('python', 'native', 'check'):
            native_text.MODE = mode; native_text.install(self.rn); p = neuro_c2.Pool(entries, targets); got[mode] = p.sig, p.enc, p.progs
        self.assertEqual(got['native'], got['python']); self.assertEqual(got['check'], got['python'])

    def test_check_mode_reports_a_planted_difference(self):
        class Wrong:
            dump_text = staticmethod(lambda x: 'wrong'); prop_bytes = staticmethod(lambda v, t: b'wrong')
        with tempfile.TemporaryDirectory() as d:
            log = Path(d, 'log'); native_text.MODE, native_text.LOG = 'check', str(log)
            native_text.install(self.rn); self.assertEqual(cosmos.dump([1]), '[1]'); self.assertFalse(log.exists())
            native_text.install(Wrong); self.assertEqual(cosmos.dump([1]), '[1]'); neuro_c2.Pool([(['input'], [1], 0)], [1])
            text = log.read_text(encoding='utf-8'); self.assertIn('DIFFERENT dump', text); self.assertIn('DIFFERENT props', text)

    def test_solves_are_equal(self):
        """answers, routes and charged work of whole solves, in Python, in Rust and with every call compared"""
        solver.BIDIR_ENUMERATOR or solver.Rei()                            # the default backend
        xs = [[3, 1, 2], [5, 4, 9, 9], [7, 2], [1, 0, 6, 8, 2]]
        fs = [lambda x: x[::-1] + x, lambda x: sorted(x) + [len(x)], lambda x: [a * a - b + 7 for a, b in zip(x, x[::-1])]]
        solver.Rei(mode='single-shot').solve({'cases': [{'input': x, 'output': x} for x in xs]}, 0.5); got = {}      # warm: pools built
        with tempfile.TemporaryDirectory() as d:
            native_text.LOG = str(Path(d, 'log')); before = dict(native_text.COUNTS)
            for mode in ('python', 'native', 'check'):
                native_text.MODE = mode; native_text.install(self.rn); got[mode] = []
                for f in fs:
                    m = work.Meter(); rei = solver.Rei(mode='single-shot')
                    with solver.language(), work.work_mode(m):
                        with rei.exam(): a = rei.solve({'cases': [{'input': x, 'output': f(x)} for x in xs]}, 1.0)
                    got[mode].append(json.dumps([a.get('program'), a.get('via'), {k: m.c[k] for k in work.COUNTERS}]))
            self.assertFalse(Path(d, 'log').exists())
        self.assertEqual(got['native'], got['python']); self.assertEqual(got['check'], got['python'])
        self.assertGreater(native_text.COUNTS['dump'], before['dump'] + 1000); self.assertEqual(native_text.COUNTS['different'], before['different'])

    def test_switches(self):
        code = 'from exnihilo import cosmos; from rei import native_enum, native_text; print(native_text.MODE, cosmos.DUMP_NATIVE is not None)'
        env = {k: v for k, v in os.environ.items() if not k.startswith('REI_')}
        go = lambda c=code, **e: subprocess.run([sys.executable, '-c', 'import rei.engine; ' + c], cwd=ROOT, env=dict(env, **e), capture_output=True, text=True)
        self.assertEqual(go().stdout.strip(), 'native True'); self.assertEqual(go(REI_TEXT='check').stdout.strip(), 'check True')
        self.assertEqual(go(REI_TEXT='python').stdout.strip(), 'python False'); self.assertEqual(go(REI_LEGACY_DEFAULTS='1').stdout.strip(), 'python False')
        self.assertEqual(go(REI_LEGACY_DEFAULTS='1', REI_TEXT='native').stdout.strip(), 'native True'); self.assertNotEqual(go(REI_TEXT='rust').returncode, 0)
        python = 'from rei import backend; backend.apply("python"); ' + code
        self.assertEqual(go(python).stdout.strip(), 'native False')         # the Python backend stays Python, also when native_enum comes later


if __name__ == '__main__': unittest.main()
