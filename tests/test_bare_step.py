"""BARE-STEP generator and scorer, on made-up concepts only."""
import sys
import unittest
from pathlib import Path

D = Path(__file__).resolve().parents[1] / 'experiments' / 'BARE-STEP'
sys.path.insert(0, str(D)); sys.path.insert(0, str(D.parents[1]))
import generate as G  # noqa: E402
import score as S  # noqa: E402

FNS = {'T0:c1': lambda x: [v + 1 for v in x], 'T0:c2': lambda x: [v for v in x if v > 20], 'T0:c3': lambda x: [7]}


class BareStep(unittest.TestCase):
    def test_generator(self):
        tasks, key, info = G.build(FNS, {k: 'E12' for k in FNS}, lambda k: None, 's')
        self.assertEqual(info['dropped'], 1)                                    # a constant concept cannot be wrapped usefully
        self.assertEqual(sorted(key.values()), sorted(FNS))
        self.assertFalse(any('T0' in t['id'] or 'T0' in t['concept'] for t in tasks))
        for c in {t['concept'] for t in tasks}:
            for s in G.SETS:
                T = [t for t in tasks if (t['concept'], t['set']) == (c, s)]
                self.assertEqual(len({repr([k['input'] for k in t['cases']]) for t in T}), 1)      # same inputs in every arm
                self.assertEqual(sum(t['arm'] == 'B' for t in T), 1); self.assertGreaterEqual(len(T), 4)
                for t in T:
                    self.assertEqual((len(t['cases']), len(t['hidden']), len(t['alone'])), (8, 32, 32))
                    self.assertFalse({repr(k['input']) for k in t['cases']} & {repr(k['input']) for k in t['hidden']})

    def test_steps_are_one_node_operators(self):
        from exnihilo.cosmos import execute
        from rei.solver import ab_ctx, language
        with language(), ab_ctx():
            for steps in G.STEPS.values():
                for n, f in steps.items():
                    for x in ([3, 10, 3, 2], [5, 1], [-4, 0, 7, 7, 30]):
                        self.assertEqual(execute([n, ['input']], list(x), {}), f(list(x)), n)

    def test_judge(self):
        xs = [[3, 10, 2], [5, 1], [9, 9, 30, 4]]
        inc = ['h_map', ['add', ['input'], ['c_1']], ['input']]
        rev = lambda x: [v + 1 for v in x][::-1]
        hid = [{'input': x, 'output': rev(x)} for x in xs]; alone = [[v + 1 for v in x] for x in xs]
        a, b, c = S.judge([(['reverse', inc], hid, alone),                                           # the concept is a part
                           (['h_map', ['add', ['input'], ['c_1']], ['reverse', ['input']]], hid, alone),  # the step was moved inside: still a piece
                           (['no_such_op', ['input']], hid, alone)])
        self.assertEqual((a['whole'], a['alone'], a['part_size'] < a['size']), (True, True, True))
        self.assertEqual((b['whole'], b['alone'], b['part_size'] < b['size']), (True, True, True))
        gaps = [{'input': x, 'output': [q - p for p, q in zip(x, x[1:])]} for x in xs]                  # differences of (x + 1) = differences of x
        d, = S.judge([(['delta', ['input']], gaps, alone)])
        self.assertEqual((d['whole'], d['alone']), (True, False))                                       # right, and the concept is nowhere in it
        self.assertEqual((c['whole'], c['alone']), (False, False))

    def test_step_in_the_middle_and_library_call(self):
        H = {'h_map', 'h_filter'}; X = ['input']
        concept = ['h_map', ['f'], ['h_filter', ['g'], X]]
        self.assertIn(concept, S.pieces(['h_map', ['f'], ['reverse', ['h_filter', ['g'], X]]], H))
        self.assertEqual(S.unfold(['reverse', ['L', ['sort', X]]], {'L': ['h_map', ['h', X], X]}, H), ['reverse', ['h_map', ['h', X], ['sort', X]]])

    def test_cut_task_lists(self):
        tasks, _, _ = G.build(FNS, {k: 'E12' for k in FNS}, lambda k: None, 's')
        def run(T, smoke):
            T = [dict(t) for t in T]
            rows = {t['id']: {'found': True, 'hidden_kernel': True} for t in T}
            return S.summary(T, rows, {t['id']: {'whole': True, 'alone': True, 'size': 3, 'part_size': 2} for t in T}, smoke)
        self.assertEqual(S.cut_concepts(tasks), [])
        self.assertEqual(run(tasks, False)['integrity']['concepts_with_cut_task_lists'], 0)
        one = tasks[0]['concept']
        cuts = {'only bare': [t for t in tasks if t['arm'] == 'B'], 'no bare': [t for t in tasks if t['arm'] != 'B'],
                'one concept bare only': [t for t in tasks if t['concept'] != one or t['arm'] == 'B'],
                'one task gone': tasks[1:], 'one set gone': [t for t in tasks if t['set'] != 12], 'nothing': []}
        cuts.update({f'first {n}': tasks[:n] for n in range(1, len(tasks))})
        for name, T in cuts.items():
            self.assertEqual(run(T, True)['verdict'], 'SMOKE ONLY', name)
            full = run(T, False); self.assertEqual(full['verdict'], 'INVALID', name)
            if T:
                self.assertGreater(full['integrity']['concepts_with_cut_task_lists'], 0, name)

    def test_cut_list_is_invalid_even_when_every_other_condition_holds(self):
        T = [{'id': f'{c}|{s}|{a}', 'concept': f'k{c:02d}', 'group': 'E12', 'set': s, 'arm': a, 'step': a} for c in range(23) for s in G.SETS for a in 'BIN']
        def go(T):
            T = [dict(t) for t in T]
            return S.summary(T, {t['id']: {'found': True, 'hidden_kernel': True} for t in T},
                             {t['id']: {'whole': True, 'alone': True, 'size': 3, 'part_size': 2} for t in T})['verdict']
        self.assertEqual(go(T), 'FINDING')
        self.assertEqual(go([t for t in T if t['concept'] != 'k00' or t['arm'] == 'B']), 'INVALID')
        self.assertEqual(go(T[1:]), 'INVALID')

    def test_rule(self):
        def sh(b, s, a, si, sn, n=24):
            return {i: {'B': i < b, 'S': i < s, 'A': i < a, 'SI': i < si, 'SN': i < sn} for i in range(n)}
        self.assertEqual(S.verdict(sh(12, 12, 7, 12, 12))[0], 'FINDING')
        self.assertEqual(S.verdict(sh(12, 11, 5, 12, 11))[0], 'SEPARATE THE PART')
        self.assertEqual(S.verdict(sh(12, 6, 5, 11, 4))[0], 'UNDO THE STEP')
        self.assertEqual(S.verdict(sh(12, 6, 5, 6, 5))[0], 'LENGTH')
        for bad in (dict(complete=False), dict(disagree=0.03)):
            self.assertEqual(S.verdict(sh(12, 6, 5, 6, 5), **bad)[0], 'INVALID')
        self.assertEqual(S.verdict(sh(7, 0, 0, 0, 0))[0], 'INVALID')
        self.assertEqual(S.verdict(sh(12, 6, 5, 6, 5, n=19))[0], 'INVALID')


if __name__ == '__main__':
    unittest.main()
