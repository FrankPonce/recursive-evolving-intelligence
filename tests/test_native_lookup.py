"""NATIVE-LOOKUP: the kernel lookup by table versions (cosmos.Table, rei.native_exec.kernel) can never return a kernel of other tables."""
import copy
import os
import pickle
import random
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import engine  # noqa: E402,F401
from exnihilo import cosmos, strict  # noqa: E402

try:
    from rei import native_exec as nx
except ImportError:
    nx = None

READS = {'copy', 'fromkeys', 'get', 'items', 'keys', 'values'}
SPEC = (('list',), 'list', lambda x: x)


class TestTable(unittest.TestCase):
    def test_every_way_to_change_a_dict_moves_the_version(self):
        ways = {'__setitem__': lambda t: t.__setitem__('b', 2), '__delitem__': lambda t: t.__delitem__('a'), '__ior__': lambda t: t.__ior__({'b': 2}),
                'update': lambda t: t.update(b=2), 'pop': lambda t: t.pop('a'), 'popitem': lambda t: t.popitem(), 'clear': lambda t: t.clear(),
                'setdefault': lambda t: t.setdefault('b', 2), '__init__': lambda t: t.__init__(b=2)}
        for name, change in ways.items():
            t = cosmos.Table(a=1); v = t.version; change(t)
            self.assertNotEqual(t, {'a': 1}, name); self.assertNotEqual(t.version, v, name); self.assertIn(name, vars(cosmos.Table))
        public = {n for n in dir(dict) if not n.startswith('__')}               # a new dict method in a later Python shows up here
        self.assertEqual(public - READS, {n for n in ways if not n.startswith('__')})
        self.assertEqual({n for n in ('__setitem__', '__delitem__', '__ior__', '__init__') if hasattr(dict, n)}, {n for n in ways if n.startswith('__')})

    def test_failures_and_statements(self):
        t = cosmos.Table(a=1); seen = [t.version]
        def gen():
            yield 'b', 2
            raise KeyError('stop')
        with self.assertRaises(KeyError): t.update(gen())
        self.assertEqual(t, {'a': 1})                                           # nothing half done
        t['a'] = 3; seen.append(t.version); del t['a']; seen.append(t.version); t |= {'c': 1}; seen.append(t.version)
        self.assertIs(type(t), cosmos.Table); self.assertEqual(len(set(seen)), 4)
        self.assertNotEqual(cosmos.Table().version, cosmos.Table().version)      # never shared between tables

    def test_copies_are_plain(self):
        t = cosmos.Table(a=1)
        for c in (copy.copy(t), copy.deepcopy(t), pickle.loads(pickle.dumps(t)), t.copy(), dict(t), t | {}):
            self.assertIs(type(c), dict); self.assertEqual(c, t)

    def test_no_code_goes_around_the_methods(self):
        """dict.method(table, ...) and a new binding of the module's tables are the only ways past Table; the second is a plain dict or
        a Table with its own versions, both safe. The first must not occur."""
        bad = []
        for d in ('rei', 'engine', 'experiments', 'tools', 'benchmarks', 'native'):
            for f in (ROOT / d).rglob('*.py'):
                text = f.read_text(encoding='utf-8', errors='replace')
                if f == ROOT / 'engine' / 'exnihilo' / 'cosmos.py': text = text[:text.index('class Table')] + text[text.index('def __reduce_ex__'):]
                bad += [f'{f.name}: {m.group(0)}' for m in re.finditer(r'\bdict\.(__setitem__|__delitem__|__ior__|update|pop|popitem|clear|setdefault|__init__)\(', text)]
        self.assertEqual(bad, [])


@unittest.skipUnless(nx is not None and nx.ready, 'no native build')
class TestLookup(unittest.TestCase):
    def setUp(self):
        self.saved = nx.LOOKUP, dict(cosmos.OPS), dict(cosmos.HIGHER), nx.EXTENDED_HIGHER, cosmos.OPS, cosmos.HIGHER

    def tearDown(self):
        nx.LOOKUP = self.saved[0]; nx.EXTENDED_HIGHER = self.saved[3]; cosmos.OPS, cosmos.HIGHER = self.saved[4:]
        cosmos.OPS.clear(); cosmos.OPS.update(self.saved[1]); cosmos.HIGHER.clear(); cosmos.HIGHER.update(self.saved[2])

    def test_random_changes_give_the_identity_lookups_kernel(self):
        """After every one of 600 random changes, nested contexts included, the fast lookup returns the reference lookup's object."""
        from exnihilo import folds, numeric, positional, substrates
        nx.LOOKUP = 'version'; rnd = random.Random(7); names = sorted(cosmos.OPS); stack = []; kinds = set()
        def agree(): self.assertIs(nx.kernel(), nx._by_identity()); self.assertIs(nx.kernel(), nx._by_identity())
        try:
            for i in range(600):
                r = rnd.randrange(9)
                if r == 0: cosmos.OPS[f'd_x{rnd.randrange(4)}'] = (('list',), 'list', lambda x, i=i: x)
                elif r == 1: cosmos.OPS.pop(f'd_x{rnd.randrange(4)}', None)
                elif r == 2: n = rnd.choice(names); cosmos.OPS[n] = (cosmos.OPS[n][0], cosmos.OPS[n][1], lambda *a: a[0]) if rnd.random() < .5 else self.saved[1][n]
                elif r == 3: nx.EXTENDED_HIGHER = not nx.EXTENDED_HIGHER
                elif r == 4: x = cosmos.HIGHER.get('e_odd'); cosmos.HIGHER.pop('e_odd', None) if x else cosmos.HIGHER.update(e_odd=('list', 'list', ('list',), 'list', lambda f, x: x))
                elif r < 7 and len(stack) < 5:
                    kind, make = rnd.choice([('strict', lambda: strict.installed('strict-v1')), ('folds', folds.installed), ('numeric', numeric.installed), ('positional', positional.installed), ('substrates', lambda: substrates.higher_installed(substrates.HIGHER_OPS))])
                    if kind != 'strict' and kind in [k for k, _ in stack]: continue
                    c = make()
                    try: c.__enter__()
                    except ValueError: continue
                    stack.append((kind, c)); kinds.add(kind)
                elif stack: stack.pop()[1].__exit__(None, None, None)
                agree()
        finally:
            while stack: stack.pop()[1].__exit__(None, None, None)
        agree(); self.assertGreaterEqual(len(kinds), 4)

    def test_plain_or_swapped_tables(self):
        nx.LOOKUP = 'version'; a = nx.kernel(); ops = cosmos.OPS
        cosmos.OPS = dict(ops); cosmos.OPS['reverse'] = SPEC; b = nx.kernel(); self.assertIs(b, nx._by_identity()); self.assertIsNot(a, b)
        cosmos.OPS['reverse'] = ops['reverse']; self.assertIs(nx.kernel(), a)                  # a plain dict is looked up every time
        cosmos.OPS = cosmos.Table(ops); cosmos.OPS['reverse'] = SPEC; self.assertIs(nx.kernel(), nx._by_identity())
        cosmos.OPS = ops; self.assertIs(nx.kernel(), a)

    def test_check_mode_catches_a_change_without_a_version(self):
        nx.LOOKUP = 'check'; nx.kernel(); nx.kernel()
        dict.__setitem__(cosmos.OPS, 'reverse', SPEC)                                          # what no code may do
        with tempfile.TemporaryDirectory() as d:
            nx.LOG = os.path.join(d, 'log')                                                    # the record survives a caller that swallows errors
            try:
                with self.assertRaises(LookupError): nx.kernel()
                self.assertIn('CHANGED WITHOUT A VERSION', Path(nx.LOG).read_text(encoding='utf-8'))
            finally: nx.LOG = os.environ.get('REI_KERNEL_LOOKUP_LOG', '')
        cosmos.OPS['reverse'] = self.saved[1]['reverse']; nx.kernel(); nx.kernel()

    def test_the_switch(self):
        code = "from rei import engine, native_exec as nx; print(nx.LOOKUP)"
        for v, want in ((None, 'version'), ('', 'version'), ('identity', 'identity'), ('check', 'check'), ('yes', None)):
            env = {k: x for k, x in os.environ.items() if k != 'REI_KERNEL_LOOKUP'}
            if v is not None: env['REI_KERNEL_LOOKUP'] = v
            r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True)
            self.assertEqual(r.stdout.strip() or None, want, r.stderr[-300:])


if __name__ == '__main__':
    unittest.main()
