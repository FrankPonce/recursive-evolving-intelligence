"""LIB-BOUND (rei/libbound.py): caps, probation, redundancy, demotion without deletion, the incumbent reserve, persistence."""
import pickle
import unittest

X = ['input']
XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [6, 0, 4, 4]]


def _rei():
    from rei.solver import Rei
    from rei import context as CX
    rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act='act', r=16)
    CX.set_session(rei, 's1', 'A')
    return rei


def _store(rei, programs):
    from rei import context as CX
    from rei.solver import ab_ctx, language
    from exnihilo.cosmos import execute
    with language():
        for p in programs:
            with ab_ctx():
                cases = [{'input': x, 'output': execute(p, x, {})} for x in XS]
            CX.store(rei, {'cases': cases}, p, 'unit', 'unit')


PROGS = [['reverse', X], ['d_nsort', X], ['d_tail', X], ['d_init', X], ['unique', X], ['d_scan', X], ['delta', X],
         ['d_every2', X], ['reverse', ['d_nsort', X]], ['d_tail', ['d_nsort', X]], ['d_init', ['reverse', X]],
         ['d_scan', ['reverse', X]], ['reverse', ['reverse', ['reverse', X]]]]        # the last is redundant with the first


class TestSelection(unittest.TestCase):
    def test_caps_probation_redundancy(self):
        from rei import libbound as LB
        from rei.solver import language
        rei = _rei(); _store(rei, PROGS)
        cfg = LB.Config()
        task = {'cases': [{'input': x, 'output': sorted(x)[1:]} for x in XS]}
        ranked = list(rei.ctx['store'])
        with language():
            chosen = LB.select_procedures(rei, task, ranked, cfg)
        self.assertLessEqual(len(chosen), cfg.caps['procedures'])
        self.assertLessEqual(len(chosen), cfg.probation['procedures'])           # nothing proven yet: probation slots only
        st = LB.state(rei)
        for e in ranked[:6]:
            st['items'].setdefault('m:' + e['id'], {'uses': 0, 'misses': 0, 'demoted': False})['uses'] = 1
        with language():
            chosen = LB.select_procedures(rei, task, ranked, cfg)
        self.assertLessEqual(len(chosen), cfg.caps['procedures'])
        self.assertGreater(len(chosen), cfg.probation['procedures'])
        with language():
            from rei import context as CX
            from rei.solver import ab_ctx
            from exnihilo.cosmos import dump
            with ab_ctx():
                sigs = [dump([CX.run(rei, e['program'], x, e['deps']) for x in XS]) for e in chosen]
        self.assertEqual(len(sigs), len(set(sigs)))                               # no two chosen items behave identically

    def test_demotion_never_deletes_and_persists(self):
        from rei import libbound as LB
        rei = _rei(); _store(rei, PROGS[:4]); cfg = LB.Config()
        acts = list(rei.ctx['store'])
        names = ['d_m' + e['id'][:10] for e in acts]
        for _ in range(cfg.demote_after):
            LB.record(rei, cfg, ['reverse', X], set(), acts, names)                 # a program calling none of them
        st = LB.state(rei)
        self.assertTrue(all(st['items']['m:' + e['id']]['demoted'] for e in acts))
        self.assertEqual(len(rei.ctx['store']), 4)                                 # demoted, not deleted
        r2 = pickle.loads(pickle.dumps(rei))
        self.assertTrue(all(r2.ctx['libbound']['items']['m:' + e['id']]['demoted'] for e in acts))


class TestReserve(unittest.TestCase):
    def test_bounded_phase_leaves_the_reserve(self):
        from rei import context as CX, libbound as LB
        from rei.solver import language
        rei = _rei(); _store(rei, PROGS[:3])
        calls = []

        def fake_solve(task, seconds, offer=None):
            calls.append(round(seconds, 6))
            return {'program': None, 'via': None, 'ok': lambda c: False}
        rei._solve = fake_solve
        CX.LIB_BOUND = LB.Config(reserve=0.4)
        try:
            task = {'cases': [{'input': x, 'output': [99] * len(x)} for x in XS]}
            with language():
                rei.solve(task, 10.0)
        finally:
            CX.LIB_BOUND = None
        self.assertEqual(len(calls), 2)                    # bounded phase, then the incumbent reserve
        self.assertLessEqual(calls[0], 6.0 + 1e-6)          # at most (1 - reserve) of the allowance
        self.assertGreater(calls[1], 3.0)                  # the reserve is still there for the incumbent
        self.assertEqual(LB.state(rei)['solves']['none'], 1)


class TestV2Split(unittest.TestCase):
    """v2: one phase with the whole allowance when the bound cut nothing; the split only when something was removed."""

    def _run(self, keep_all, version=2):
        from rei import context as CX, libbound as LB
        from rei.solver import language
        rei = _rei(); _store(rei, PROGS[:3])
        acts = list(rei.ctx['store'])
        calls = []

        def fake_solve(task, seconds, offer=None):
            calls.append((round(seconds, 6), set(offer or ())))
            return {'program': None, 'via': None, 'ok': lambda c: False}
        rei._solve = fake_solve
        real_a, real_p = LB.select_abstractions, LB.select_procedures
        LB.select_abstractions = lambda rei_, task, vocab, cfg: sorted(vocab)
        LB.select_procedures = lambda rei_, task, ranked, cfg: list(ranked) if keep_all else list(ranked)[:1]
        CX.LIB_BOUND = LB.Config(reserve=0.4, version=version)
        stat = {}
        try:
            task = {'cases': [{'input': x, 'output': [99] * len(x)} for x in XS]}
            with language():
                LB.solve(rei, task, 10.0, set(), acts, acts, stat)
        finally:
            CX.LIB_BOUND = None; LB.select_abstractions, LB.select_procedures = real_a, real_p
        return calls, stat, LB.state(rei)

    def test_nothing_cut_is_one_phase_with_the_whole_allowance(self):
        calls, stat, st = self._run(keep_all=True)
        self.assertEqual(len(calls), 1)
        self.assertAlmostEqual(calls[0][0], 10.0)
        self.assertEqual(stat['libbound_phase'], 'single')
        self.assertEqual(st['solves'].get('single'), 1)

    def test_something_cut_still_splits(self):
        calls, stat, _ = self._run(keep_all=False)
        self.assertEqual(len(calls), 2)
        self.assertLessEqual(calls[0][0], 6.0 + 1e-6)
        self.assertGreater(calls[1][0], 3.0)

    def test_version_1_always_splits(self):
        calls, _, _ = self._run(keep_all=True, version=1)
        self.assertEqual(len(calls), 2)

    def test_cut_nothing(self):
        from rei import libbound as LB
        e1, e2 = {'id': 'a'}, {'id': 'b'}
        self.assertTrue(LB.cut_nothing(['x', 'y'], [e1, e2], {'x'}, [e1]))
        self.assertFalse(LB.cut_nothing(['x'], [e1, e2], {'x', 'y'}, [e1]))
        self.assertFalse(LB.cut_nothing(['x', 'y'], [e1], {'x'}, [e1, e2]))


if __name__ == '__main__':
    unittest.main()
