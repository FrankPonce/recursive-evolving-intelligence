"""BARE-STEP's corrected scorer: each program runs with the operators of the stage that found it. Made-up concepts only."""
import sys
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'experiments' / 'BARE-STEP'
sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parents[1]))
import score as OLD  # noqa: E402
import score_corrected as S  # noqa: E402


class Corrected(unittest.TestCase):
    def test_each_program_runs_with_the_operators_of_its_own_stage(self):
        """BARE-STEP's first scoring was INVALID: programs with e_scan0 (macfac-v1, conceptgraph-v1) were re-run without it."""
        I = ['input']; xs = [[3, 10, 2], [5, 1], [9, 9, 30, 4]]; rows = [[[3, 1], [2]], [[5], [4, 9]]]
        def runmax(x):
            return [max([0] + x[:i + 1]) for i in range(len(x))]
        scan = ['e_scan0', ['d_max', I], I]
        J = [(scan, runmax, 'macfac-v1', xs), (scan, runmax, 'conceptgraph-v1', xs), (scan, runmax, 'multihyp:macfac-v1', xs), (scan, runmax, 'decompose-v1', xs),
             (['h_map', ['d_div', I, ['c_2']], I], lambda x: [v // 2 if v % 2 == 0 else v / 2 for v in x], 'decompose-v1', xs),
             (['h_map', ['add', I, ['c_37']], I], lambda x: [v + 37 for v in x], 'const1', xs),
             (['h_map', ['add', I, ['c_37']], I], lambda x: [v + 37 for v in x], 'multihyp:const1', xs),
             (['e_map', ['reverse', I], I], lambda x: [r[::-1] for r in x], 'compose1', rows)]
        jobs = [(['reverse', p], [{'input': x, 'output': f(x)[::-1]} for x in X], [f(x) for x in X], via) for p, f, via, X in J]
        for (p, _, _, via), j in zip(jobs, S.judge(jobs)):
            self.assertEqual((j['whole'], j['alone'], j['unknown'], j['unknown_pieces']), (True, True, False, 0), (via, p))
        # the operators are the stage's own: the same program from a stage that does not have them is reported
        r, = S.judge([(scan, [{'input': x, 'output': runmax(x)} for x in xs], [runmax(x) for x in xs], 'deduce')])
        self.assertEqual((r['whole'], r['unknown']), (False, True))

    def test_the_operators_are_removed_again(self):
        from exnihilo import cosmos
        before = (set(cosmos.HIGHER), set(cosmos.OPS))
        S.judge([(['reverse', ['input']], [{'input': [1, 2], 'output': [2, 1]}], [[1, 2]], v) for v in ('macfac-v1', 'compose1', 'decompose-v1', 'multihyp:deduce', None)])
        self.assertEqual((set(cosmos.HIGHER), set(cosmos.OPS)), before)

    def test_same_as_the_first_scorer_where_that_one_was_right(self):
        xs = [[3, 10, 2], [5, 1], [9, 9, 30, 4]]; inc = ['h_map', ['add', ['input'], ['c_1']], ['input']]
        alone = [[v + 1 for v in x] for x in xs]; hid = [{'input': x, 'output': y[::-1]} for x, y in zip(xs, alone)]
        P = [['reverse', inc], inc, ['h_map', ['add', ['input'], ['c_1']], ['reverse', ['input']]], ['delta', ['input']], ['no_such_op', ['input']]]
        old = OLD.judge([(p, hid, alone) for p in P]); new = S.judge([(p, hid, alone, 'deduce') for p in P])
        self.assertEqual([{k: n[k] for k in o} for o, n in zip(old, new)], old)
        self.assertEqual([n['unknown'] for n in new], [False] * 4 + [True])
        self.assertIs(S.summary, OLD.summary)                                   # rule, thresholds and the 2 % check are the frozen ones


if __name__ == '__main__':
    unittest.main()
