"""Contract of the corrected generic backward engine (examples/prop1_parity.py Gen1Counted):
a witness proposal is accepted only if the operator rebuilds the goal from the proposed sub-goal values and the values
have the kernel's declared argument kinds; rejected proposals do not end the search."""
import contextlib
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import dump, execute  # noqa: E402
import prop1_parity as PP  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3  # noqa: E402

X = ['input']
XS = [[3, 1, 2], [5, 4]]


def table(progs):
    tab = {}
    for q in progs: tab[dump([execute(q, x, {}) for x in XS])] = q
    nums = [([execute(q, x, {}) for x in XS], q) for q in progs if all(PP.is_num(execute(q, x, {})) for x in XS)]
    lists = [([execute(q, x, {}) for x in XS], q) for q in progs if all(isinstance(execute(q, x, {}), list) for x in XS)]
    return tab, nums, lists


class Gen1Contract(unittest.TestCase):
    def setUp(self):
        self.ctx = contextlib.ExitStack(); self.ctx.enter_context(installed(A3)); self.addCleanup(self.ctx.close)
        self.tab, self.nums, self.lists = table([X, ['d_head', X], ['d_tail', X], ['length', X]])

    def solve(self, W, Y):
        B = PP.Gen1Counted(self.tab, self.nums, self.lists, 10 ** 6, W); return B, B.run(Y, 2)[0]

    def test_bogus_witness_rejected_and_search_continues(self):
        Y = [execute(['d_cons', ['length', X], X], x, {}) for x in XS]  # cons(length(x), x)
        bogus = {'op': 'pair', 'ins': ('*', '*'), 'out': 'list', 'form': 'decompose', 'arg': None,
                 'programs': (lambda y: y[0], lambda y: y[-1])}  # proposes pair(head, last): does not rebuild y
        good = {'op': 'd_cons', 'ins': ('number', 'list'), 'out': 'list', 'form': 'decompose', 'arg': None,
                'programs': (lambda y: y[0], lambda y: y[1:])}
        B, q = self.solve([bogus, good], Y)
        self.assertIsNotNone(q)
        self.assertEqual([execute(q, x, {}) for x in XS], Y)
        self.assertGreaterEqual(B.rejected.get('no-rebuild', 0), 1)

    def test_kernel_kind_rejects_untyped_reconstruction(self):
        Y = [[x, x] for x in XS]  # [x, x]: the d_cons head would be a list, which the kernel's d_cons rejects
        cons = {'op': 'd_cons', 'ins': ('number', 'list'), 'out': 'list', 'form': 'decompose', 'arg': None,
                'programs': (lambda y: y[0], lambda y: y[1:])}
        B, q = self.solve([cons], Y)
        self.assertIsNone(q)
        self.assertGreaterEqual(B.rejected.get('arg-kind', 0), 1)

    def test_star_operator_accepts_any_kind_beyond_discovery_slot(self):
        Y = [[x, x[0]] for x in XS]  # pair(x, head(x)): witness discovered on (number, number), used on (list, number)
        pair = {'op': 'pair', 'ins': ('number', 'number'), 'out': 'list', 'form': 'decompose', 'arg': None,
                'programs': (lambda y: y[0], lambda y: y[-1])}
        B, q = self.solve([pair], Y)
        self.assertEqual(q, ['pair', X, ['d_head', X]])

    def test_one_sided_fused_scan_verifies(self):
        Y = [execute(['add', ['d_head', X], ['length', X]], x, {}) for x in XS]
        add = {'op': 'add', 'ins': ('number', 'number'), 'out': 'number', 'form': 'one-sided', 'arg': 1,
               'program': lambda z: z[0] - z[1]}
        B, q = self.solve([add], Y)
        self.assertEqual([execute(q, x, {}) for x in XS], Y)


if __name__ == '__main__':
    unittest.main()
