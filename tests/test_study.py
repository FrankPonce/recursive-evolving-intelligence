import tempfile
import unittest
from pathlib import Path


def _task(f, xs):
    return {'cases': [{'input': x, 'output': f(x)} for x in xs],
            'hidden': [{'input': [99, 1, 50], 'output': f([99, 1, 50])}]}


class StudyTest(unittest.TestCase):
    def test_queue_keeps_visible_cases_only_and_persists(self):
        from rei.life import start
        from rei.solver import Rei
        from rei import study as S
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rei'; start(path)
            rei = Rei(memory=False, persistent=True, lineage=path)
            t = _task(lambda x: sorted(x)[::-1], [[3, 1, 2], [5, 4, 9]])
            iid = S.enqueue(rei, t, 'unit', {'mode': 'reasoning', 'seconds': 10.0, 'fit': False})
            item = rei.g.state['rei']['study']['items'][iid]
            self.assertNotIn('hidden', item)
            self.assertNotIn('99', str(item['cases']))                 # the hidden input never enters her state
            self.assertEqual(item['status'], 'unresolved')
            rei.commit('test', {})
            again = Rei(memory=False, persistent=True, lineage=path)
            self.assertIn(iid, again.g.state['rei']['study']['items'])

    def test_judge_detects_disagreement_without_answers(self):
        from rei import study as S
        cases = [{'input': [10, 20, 30], 'output': [20, 40, 60]}, {'input': [5, 7], 'output': [10, 14]}]
        run = lambda p, x: [p(v) for v in x]
        same = [lambda v: 2 * v, lambda v: v + v]
        trick = [lambda v: 2 * v, lambda v: 2 * v if v < 100 else v]   # agree on the visible range only
        self.assertEqual(S.judge(same, cases, run)[0], 'supported')
        self.assertEqual(S.judge(same[:1], cases, run)[0], 'tentative')  # one unchallenged hypothesis is not support
        self.assertEqual(S.judge(trick, cases, run)[0], 'contested')
        self.assertEqual(S.judge([], cases, run)[0], 'unresolved')

    def test_study_learns_supported_only(self):
        from rei.solver import Rei, language, ab_ctx, _fits
        from rei import study as S, deduce as D
        rei = Rei(memory=False, components=('deduce', 'bidir'))

        def deduce_strategy(r, task, secs):
            with ab_ctx():
                p = D.deduce(task, [], secs)
                p = p if p is not None and _fits(p, task['cases']) else None

            def run(q, x):
                from exnihilo.cosmos import execute
                with ab_ctx(): return execute(q, x, {})
            return p, run
        with language():
            S.enqueue(rei, _task(lambda x: [v + 3 for v in x][::-1], [[3, 1, 2], [5, 4, 9, 0], [7, 7, 1]]), 'unit', {'mode': 'reasoning', 'seconds': 0})
            rep = S.study(rei, 5.0, [deduce_strategy])
        self.assertEqual(rep['studied'], 1)
        self.assertEqual(rep['tentative'], 1)            # a single strategy's single program: tentative, not learned
        self.assertEqual(len(rei.solutions), 0)


if __name__ == '__main__':
    unittest.main()
