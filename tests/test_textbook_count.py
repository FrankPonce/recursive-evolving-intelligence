"""TEXTBOOK-COUNT: the counting tool on made-up concepts and a made-up textbook only."""
import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'TEXTBOOK-COUNT'))
import count_textbook as C  # noqa: E402


def swap_ends(x): return x[-1:] + x[1:-1] + x[:1]
def every(x, k): return x[::k]                       # undefined for k = 0
def triangle(x): return [v * (v + 1) // 2 for v in x]
def boom(x): raise KeyError


CONCEPTS = [swap_ends,                               # equal to function 1
            lambda x: x[::3],                        # equal for k = 3
            lambda x: triangle(x)[::-1],             # one step after
            lambda x: triangle(sorted(x)),           # one step before
            lambda x: [v + 4 for v in x],            # an element step: hers
            lambda x: x[1:-1],                       # two steps: hers, and the chance control
            lambda x: [v ^ 5 for v in x],            # only in function 60
            lambda x: [v * v + 3 for v in x]]        # nowhere
SOLVED = [True, False, False, False, True, True, False, False]


def book():
    first = [swap_ends, every, triangle, lambda x: x[1:]]; rest = [boom] * 100
    b = [C.instances(f) for f in first + rest]; b[60] = [lambda x: [v ^ 5 for v in x]]
    return b[:100]


class TextbookCount(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def run(ops, taught):
            cls.taught = taught; cls.steps = len(C.steps(ops)); cls.ok = [sum(C.key(C.safe(t), x) is not None for x in C.inputs()) for t in taught]
            cls.used = {n: ops[n][0] for n in (*C.UNARY, *C.WITH_K, *C.MAPS, *C.FILTERS)}
            cls.with_taught = C.count([taught[0]], [True], book(), taught, ops)
            return C.count(CONCEPTS, SOLVED, book(), [], ops)
        cls.rep = C.vocabulary(run)

    def test_counts(self):
        f, a = self.rep['first 50'], self.rep['all 100']
        self.assertEqual(f['equal'], {'all': 2, 'she solves alone': 1, 'she does not': 1})
        self.assertEqual(f['one step (not equal)'], {'all': 3, 'she solves alone': 1, 'she does not': 2})      # triangle twice, and x[1:-1] from x[1:]
        self.assertEqual(f['of these already hers'], {'all': 1, 'she solves alone': 1, 'she does not': 0})
        self.assertEqual(f['of these not already hers']['all'], 4)
        self.assertEqual(a['equal']['all'], 3); self.assertEqual(a['equal or one step']['all'], 6)
        self.assertEqual(self.rep['already hers']['all'], 2); self.assertEqual(self.rep['chance control (up to two steps, no textbook)']['all'], 1)
        self.assertEqual(f['descriptive']['also agree on 400 further inputs'], 5)

    def test_decision(self):
        d = self.rep['decision']
        self.assertEqual((d['equal or one step, first 50'], d['verdict'], d['not solved alone and not already hers']), (5, 'DEAD', 3))
        self.assertIn('at least 3', d['note']); self.assertEqual(d['distinct behaviors among them'], 5)

    def test_taught_entries_run_and_count_as_hers(self):
        self.assertEqual(len(self.taught), 64); self.assertTrue(all(self.ok)); self.assertEqual(self.with_taught['already hers']['all'], 1)

    def test_vocabulary_is_restored_and_steps_are_first_order(self):
        from exnihilo import cosmos
        self.assertFalse([n for n in cosmos.OPS if n.startswith('d_l') and n != 'd_last'])
        self.assertEqual(self.steps, len(C.UNARY) + 10 * sum(map(len, C.WITH_K.values())))
        self.assertTrue(all(len(a) == 1 for n, a in self.used.items() if n in C.UNARY))

    def test_inputs(self):
        xs = C.inputs(); self.assertEqual(len(xs), 40); self.assertEqual(xs, C.inputs()); self.assertEqual(len({str(x) for x in xs}), 40)
        self.assertTrue(all(3 <= len(x) <= 9 and all(0 <= v <= 99 for v in x) for x in xs))

    def test_values(self):
        self.assertEqual(C.key(C.safe(lambda x: tuple(x)), [1]), '[1]'); self.assertNotEqual(C.key(C.safe(lambda x: True), []), C.key(C.safe(lambda x: 1), []))
        x = [3, 1]; C.key(C.safe(lambda y: y.sort()), x); self.assertEqual(x, [3, 1])          # a function cannot change the input
        T = C.Targets([C.safe(lambda x: x if x[0] else 1 / 0), C.safe(boom)], [[0], [1], [2]])
        self.assertEqual(T.match(lambda j: [[9], [1], [2]][j]), [0])                                                # dropped where undefined; defined nowhere matches nothing

    def test_check(self):
        c = C.check([lambda x: [1], lambda x: list(x), lambda x: x[8:9] or 1 / 0], [True, False, False])
        self.assertEqual((c['constant'], c['identity'], c['concepts with fewer than 30 inputs left']), (1, 1, 1))

    def test_loader(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'textbook.py'; p.write_text('def f(xs, k): return xs[:k]\ndef g(xs): return xs\nFUNCTIONS = [("f", f), {"name": "g", "fn": g}] * 50\n', encoding='utf-8'); sha = hashlib.sha256(p.read_bytes()).hexdigest()
            b = C.load_book(p, sha); self.assertEqual((len(b), len(b[0]), len(b[1]), b[0][2]([5, 6, 7])), (100, 10, 1, [5, 6]))
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()): C.load_book(p, '0' * 64)


if __name__ == '__main__':
    unittest.main()
