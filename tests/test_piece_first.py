"""COMPONENT-1's piece-first search (rei/lessons.py): only programs calling every piece are returned, smallest first;
pieces as whole loop bodies; the cap; learn_staged without a stage equals killtest.learn. No solving."""
import types
import unittest

from rei import engine  # noqa: F401
from rei import lessons as LS

X = ['input']


class Meter:
    def __init__(self, per=0.0):
        self.u = 0.0; self.per = per; self.c = {}

    def charge(self, k, n=1):
        self.c[k] = self.c.get(k, 0) + n
        if k == 'generated':
            self.u += self.per

    def units(self):
        return self.u


OPS = {'sum': (('list',), 'number', sum), 'length': (('list',), 'number', len),
       'add': (('number', 'number'), 'number', lambda a, b: a + b), 'reverse': (('list',), 'list', lambda x: x[::-1]),
       'P': (('list',), 'list', lambda x: [v * 2 for v in x])}          # the piece: doubles every element
CASES = [{'input': xs, 'output': sum(2 * v for v in xs)} for xs in ([1, 2], [3], [4, 5, 6])]


class PieceFirst(unittest.TestCase):
    def test_returns_a_program_using_the_piece(self):
        p, done, n = LS.piece_first(CASES, {'P'}, OPS, Meter(), scale=1)
        self.assertEqual(p, ['sum', ['P', X]])

    def test_never_returns_a_program_without_every_piece(self):
        cases = [{'input': xs, 'output': sum(xs)} for xs in ([1, 2], [3], [4, 5, 6])]   # sum(x) fits without the piece
        p, done, n = LS.piece_first(cases, {'P'}, OPS, Meter(), scale=1)
        self.assertTrue(p is None or 'P' in str(p))

    def test_two_pieces_must_both_appear(self):
        ops = dict(OPS, Q=(('list',), 'number', len))
        cases = [{'input': xs, 'output': sum(2 * v for v in xs) + len(xs)} for xs in ([1, 2], [3], [4, 5, 6])]
        p, done, n = LS.piece_first(cases, {'P', 'Q'}, ops, Meter(), scale=1)
        self.assertIn('P', str(p)); self.assertIn('Q', str(p))

    def test_piece_as_loop_body(self):
        ops = {'sum': OPS['sum'], 'B': (('number',), 'number', lambda v: v * v)}
        higher = {'h_map': ('number', 'number', ('list',), 'list', lambda f, x: [f(e) for e in x])}
        cases = [{'input': xs, 'output': sum(v * v for v in xs)} for xs in ([1, 2], [3], [4, 5])]
        p, done, n = LS.piece_first(cases, {'B'}, ops, Meter(), scale=1, higher=higher)
        self.assertEqual(p, ['sum', ['h_map', ['B', X], X]])

    def test_cap_stops_beyond_always(self):
        cases = [{'input': xs, 'output': -1} for xs in ([1, 2], [3])]                 # unreachable target
        p, done, n = LS.piece_first(cases, {'P'}, OPS, Meter(per=1.0), cap=5, always=2, max_ops=4, scale=1)
        self.assertIsNone(p); self.assertEqual(done, 2)                               # size 3 started, cap hit, not done


class Need(unittest.TestCase):
    """CARRY-0: need=(lo, hi), one or two of the offered names; None keeps COMPONENT-1's every-piece rule."""
    def test_one_of_several_is_enough(self):
        ops = dict(OPS, Q=(('list',), 'list', lambda x: x[1:]), R=(('list',), 'list', lambda x: x[:1]))
        p, done, n = LS.piece_first(CASES, {'P', 'Q', 'R'}, ops, Meter(), scale=1, need=(1, 2))
        self.assertEqual(p, ['sum', ['P', X]])
        p, done, n = LS.piece_first(CASES, {'P', 'Q', 'R'}, ops, Meter(), scale=1, max_ops=3)   # every piece: not at 3
        self.assertIsNone(p)

    def test_never_more_than_hi_and_never_none(self):
        ops = dict(OPS, Q=(('list',), 'list', lambda x: x[::-1]), R=(('list',), 'list', lambda x: list(x)))
        cases = [{'input': xs, 'output': sum(xs)} for xs in ([1, 2], [3], [4, 5, 6])]       # sum fits with no piece
        p, done, n = LS.piece_first(cases, {'P', 'Q', 'R'}, ops, Meter(), scale=1, need=(1, 1))
        self.assertIsNotNone(p)
        used = {q for q in ('P', 'Q', 'R') if f"'{q}'" in repr(p)}
        self.assertEqual(len(used), 1)


class KeptNames(unittest.TestCase):
    def test_kept_piece_names(self):
        for n in ('d_l0123abcd', 'd_tdeadbeef'):
            self.assertTrue(LS.kept_piece_name(n))
        for n in ('d_last', 'd_tail', 'd_take', 'd_tb_sort_k3', 'd_l0123abcdx', 'd_lxyzxyzxy'):
            self.assertFalse(LS.kept_piece_name(n))

    def test_live_table_with_and_without_the_fix(self):
        from exnihilo import cosmos
        add = {n: (('list',), 'list', list) for n in ('d_last', 'd_tail', 'd_take', 'd_l0123abcd', 'd_tdeadbeef')}
        saved = dict(cosmos.OPS); cosmos.OPS.update(add)
        try:
            old = LS.live_first_order({'d_tdeadbeef'})
            new = LS.live_first_order({'d_tdeadbeef'}, exact=True)
            dflt = LS.live_first_order({'d_tdeadbeef'})
        finally:
            cosmos.OPS.clear(); cosmos.OPS.update(saved)
        self.assertEqual(LS.KEPT_NAME_FIX[0], False)
        self.assertEqual({'d_last', 'd_tail', 'd_take', 'd_l0123abcd'} & set(old), set())   # COMPONENT-1 as measured
        self.assertIn('d_tdeadbeef', old)
        self.assertEqual({'d_last', 'd_tail', 'd_take', 'd_tdeadbeef'} & set(new), {'d_last', 'd_tail', 'd_take', 'd_tdeadbeef'})
        self.assertNotIn('d_l0123abcd', new)
        self.assertEqual(old, dflt)


class Staged(unittest.TestCase):
    def test_no_stage_is_killtest_learn(self):
        class S:
            calls = []

            @staticmethod
            def solve(rei, cases, secs):
                S.calls.append((len(cases), secs))
                return {'program': ['x'], 'via': 'deduce', 'ok': lambda cs: all(c['output'] == 1 for c in cs)}, 1.0

            @staticmethod
            def ok(r, cases):
                return bool(cases) and r['ok'](cases)
        good = [{'input': [i], 'output': 1} for i in range(3)]
        p, rec, spent, cases = LS.learn_staged(types.SimpleNamespace(), S, good, good, good, good, 10.0, 5.0)
        self.assertEqual(S.calls, [(3, 10.0)]); self.assertEqual(rec['via'], 'deduce'); self.assertTrue(rec['gate_pass'])
        self.assertIsNone(rec['pre'])

    def test_learn_step_entry_point(self):
        """learn_step (the entry for other runners): pieces only with the stage on and at least one own piece
        (the default is tested in test_pieces_default.py)."""
        seen = []
        old = LS.learn_staged
        LS.learn_staged = lambda *a, **k: seen.append(k['pieces']) or ('p', {}, 0.0, [])
        try:
            LS.learn_step(None, None, [], [], [], [], 10.0, 5.0)
            LS.learn_step(None, None, [], [], [], [], 10.0, 5.0, own={'f1'}, pieces=False)
            LS.learn_step(None, None, [], [], [], [], 10.0, 5.0, own=(), pieces=True)
            LS.learn_step(None, None, [], [], [], [], 10.0, 5.0, own=['f1', 'f2'], pieces=True)
        finally:
            LS.learn_staged = old
        self.assertEqual(seen, [None, None, None, {'f1', 'f2'}])


if __name__ == '__main__':
    unittest.main()
