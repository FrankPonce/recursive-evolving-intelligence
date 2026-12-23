"""ONE+MEMORY (rei/onerei_memory.py): storing visible fits, recall (exact, charged, capped), eligibility for activation,
and memories present only inside the four stages."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']


def task(f, xs=([3, 1, 2], [5, 4, 9, 7], [8, 6])):
    return {'cases': [{'input': list(x), 'output': f(list(x))} for x in xs]}


class _L:
    """the parts of a Learner the memory functions use"""
    def __init__(self, rei):
        self.rei, self.memories = rei, []


class MemoryTest(unittest.TestCase):
    def setUp(self):
        from rei import onerei
        from rei.solver import Rei
        self.saved = onerei.MEMORY
        self.rei = Rei(mode='single-shot')

    def tearDown(self):
        from rei import onerei
        onerei.MEMORY = self.saved

    def test_store_keeps_only_reproducing_visible_fits(self):
        from rei import onerei_memory as OM
        from rei.solver import language
        L = _L(self.rei)
        with language():
            self.assertIsNotNone(OM.store(L, task(lambda x: x[::-1]), ['reverse', X]))
            self.assertIsNone(OM.store(L, task(lambda x: x[::-1]), ['reverse', X]))          # once per program
            self.assertIsNone(OM.store(L, task(lambda x: sorted(x)), ['reverse', X]))        # does not reproduce
        self.assertEqual(len(L.memories), 1)
        self.assertEqual(set(L.memories[0]), {'id', 'program', 'deps', 'sig', 'tag'})      # nothing hidden kept

    def test_exact_recall_and_same_task(self):
        from rei import onerei_memory as OM
        from rei.solver import language
        L = _L(self.rei); t = task(lambda x: x[::-1])
        with language():
            OM.store(L, t, ['reverse', X])
            ex, ranked, rec = OM.recall(L, t, 10 ** 12)
            self.assertIsNotNone(ex); self.assertTrue(rec['exact_same_task'])
            other = task(lambda x: x[::-1], xs=([1, 2, 3, 4], [9, 0]))
            ex, ranked, rec = OM.recall(L, other, 10 ** 12)
            self.assertIsNotNone(ex); self.assertFalse(rec['exact_same_task'])               # related, not the same task

    def test_eligibility_kind_constant_duplicates_and_cap(self):
        from rei import onerei_memory as OM
        from rei.solver import language
        L = _L(self.rei)
        progs = {'rev': ['reverse', X], 'rev3': ['reverse', ['reverse', ['reverse', X]]], 'tail': ['d_tail', X],
                 'init': ['d_init', X], 'sort': ['d_nsort', X], 'dup': ['concat', X, X], 'len': ['length', X]}
        with language():
            for p in progs.values():
                L.memories.append({'id': OM.signature([{'input': repr(p), 'output': 0}]), 'program': p, 'deps': {}, 'sig': 's', 'tag': None})
            t = task(lambda x: x[1:][::-1])
            ex, ranked, rec = OM.recall(L, t, 10 ** 12)
        self.assertIsNone(ex)
        self.assertLessEqual(len(ranked), OM.R)
        names = [m['program'] for m in ranked]
        self.assertNotIn(['length', X], names)                                               # int output: wrong kind
        self.assertFalse(progs['rev'] in names and progs['rev3'] in names)                    # identical outputs: one

    def test_recall_is_charged_and_capped(self):
        from rei import onerei_memory as OM, work as W
        from rei.solver import language
        L = _L(self.rei)
        with language():
            for i in range(30):
                L.memories.append({'id': f'{i:016x}', 'program': ['d_tail', ['reverse', X]], 'deps': {}, 'sig': 's', 'tag': None})
            t = task(lambda x: sorted(x))
            with W.work_mode(W.Meter()):
                _, _, rec = OM.recall(L, t, 10 ** 12)
            self.assertGreater(rec['recall_units'], 0); self.assertFalse(rec['recall_cap_hit'])
            with W.work_mode(W.Meter()):
                _, _, rec = OM.recall(L, t, 10)                                              # a tiny allowance
            self.assertTrue(rec['recall_cap_hit']); self.assertLess(rec['recall_tried'], 30)

    def test_memories_only_inside_the_four_stages(self):
        from exnihilo import cosmos, reasoning
        from rei import deduce as D, onerei_memory as OM
        m = {'id': 'ab' * 8, 'program': ['reverse', X], 'deps': {}, 'sig': 's', 'tag': None}
        seen = {}
        real_deduce, real_macfac, real_cg = D.deduce, reasoning.PEERS['macfac-v1'], reasoning.PEERS['conceptgraph-v1']
        D.deduce = lambda *a, **k: seen.setdefault('deduce', OM.op_name(m) in cosmos.OPS)
        reasoning.PEERS['macfac-v1'] = lambda *a, **k: seen.setdefault('macfac', OM.op_name(m) in cosmos.OPS)
        reasoning.PEERS['conceptgraph-v1'] = lambda *a, **k: seen.setdefault('cg', OM.op_name(m) in cosmos.OPS)
        try:
            units = {}
            with OM.staged(self.rei, [m], units):
                D.deduce(); reasoning.PEERS['macfac-v1'](); reasoning.PEERS['conceptgraph-v1']()
                self.assertNotIn(OM.op_name(m), cosmos.OPS)                                  # not between stages
        finally:
            D.deduce, reasoning.PEERS['macfac-v1'], reasoning.PEERS['conceptgraph-v1'] = real_deduce, real_macfac, real_cg
        self.assertEqual(seen, {'deduce': True, 'macfac': False, 'cg': True})
        self.assertIs(D.deduce, real_deduce); self.assertNotIn('_bidir', self.rei.__dict__)

    def test_learner_with_memory_end_to_end(self):
        from rei import onerei, work as W
        from rei.solver import language
        onerei.MEMORY = True
        L = onerei.Learner(self.rei, on=True)
        t = task(lambda x: x[::-1])
        with language():
            with W.work_mode(W.Meter()):                  # a work budget, not 2 s of wall time: independent of machine load
                r, rec = L.solve(t, 2.0)
            self.assertEqual(rec['store'], 0)
            L.learn(t, r['program'])
            self.assertEqual(len(L.memories), 1)
            with W.work_mode(W.Meter()):
                r2, rec2 = L.solve(t, 2.0)
            self.assertEqual(r2['via'], 'recall'); self.assertTrue(rec2['exact_same_task']); self.assertTrue(r2['ok'](t['cases']))
            t3 = task(lambda x: x[::-1][1:])
            with W.work_mode(W.Meter()):
                r3, rec3 = L.solve(t3, 2.0)
            self.assertIn('stage_units', rec3); self.assertLessEqual(len(rec3['activated']), 4)
            if r3['program'] is not None:
                self.assertTrue(r3['ok'](t3['cases']))

    def test_guard_refuses_near_the_end_of_the_allowance(self):
        from rei import onerei_memory as OM, work as W
        from rei.solver import language
        m = {'id': 'cd' * 8, 'program': ['reverse', X], 'deps': {}, 'sig': 's', 'tag': None}
        with language():
            self.assertEqual(OM.run_guarded(m, [1, 2, 3]), [3, 2, 1])                   # no work budget: always runs
            OM._COST.clear(); OM._COST[m['id']] = 1e8
            meter = W.Meter()
            with W.work_mode(meter):
                meter.limit = meter.units() + 10 ** 10                                 # plenty left: runs
                self.assertEqual(OM.run_guarded(m, [1, 2, 3]), [3, 2, 1])
                meter.limit = meter.units() + 7e8                                    # 2 x 1e8 x 3 elements = 6e8: runs
                self.assertEqual(OM.run_guarded(m, [1, 2, 3]), [3, 2, 1])
                meter.limit = meter.units() + 7e8                                    # 10 elements: needs 2e9, refuses
                with self.assertRaises(ValueError):
                    OM.run_guarded(m, list(range(10)))
                meter.limit = None

    def test_off_is_unchanged(self):
        from rei import onerei
        onerei.MEMORY = False
        L = onerei.Learner(self.rei, on=True)
        L.learn(task(lambda x: x[::-1]), ['reverse', X])
        self.assertEqual(L.memories, [])


if __name__ == '__main__':
    unittest.main()
