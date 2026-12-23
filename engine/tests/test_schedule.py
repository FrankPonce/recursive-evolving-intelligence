"""Resumable forward search and the phase scheduler (exnihilo/schedule.py)."""
import time
import unittest

from exnihilo import pulsar
from exnihilo import schedule as S
from exnihilo import witnesses as W
from exnihilo.cosmos import dump, execute

X = ['input']
LISTS = [[3, 1, 4, 1, 5], [2, 7, 1, 8], [9, 9, 3], [6, 0, 6, 5, 2], [4, 8, 15, 16, 23, 42]]


def task(prog):
    with W.substrate(): return {'cases': [{'input': x, 'output': execute(prog, x, {})} for x in LISTS]}


def enum(t):
    xs = [c['input'] for c in t['cases']]
    e = S.ResumableEnumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm(t); return e


class Resumable(unittest.TestCase):
    def tearDown(self): pulsar.profile('legacy')

    def check_equivalence(self, profile):
        pulsar.profile(profile)
        t = task(['d_mul', ['sum', ['d_tail', X]], ['length', ['sort', X]]])  # not found within the budget
        with W.substrate():
            a = enum(t); a.slice(cands=6000)
            b = enum(t)
            for _ in range(6): b.slice(cands=1000)
        self.assertEqual(a.generated, b.generated)
        self.assertEqual([dump(x['program']) for x in a.trials], [dump(x['program']) for x in b.trials])
        self.assertEqual((a.cur, a.done), (b.cur, b.done))

    def test_slices_traverse_the_same_candidate_sequence_legacy(self): self.check_equivalence('legacy')

    def test_slices_traverse_the_same_candidate_sequence_accelerated(self): self.check_equivalence('accelerated')

    def test_stops_at_target_under_both_profiles(self):
        for prof in ('legacy', 'accelerated'):
            pulsar.profile(prof)
            t = task(['reverse', ['d_tail', X]])
            with W.substrate():
                e = enum(t); p = e.slice(cands=200000)
                self.assertIsNotNone(p, prof); self.assertTrue(S.fits(p, t['cases']))
                n = e.generated; self.assertEqual(e.slice(cands=1000), p); self.assertEqual(e.generated, n)  # stays found


class Scheduler(unittest.TestCase):
    def test_backward_cap_protects_forward_continuation(self):
        calls = []
        def fwd(sec): calls.append(('F', sec)); time.sleep(min(sec, 0.05)); return None
        def bwd(sec): calls.append(('B', sec)); time.sleep(sec); return None  # a backward phase that uses its whole cap
        p, m, log = S.run_schedule(S.SCHEDULES['P20-50-30'], 1.0, fwd, bwd)
        self.assertIsNone(p)
        b = [c for c in calls if c[0] == 'B'][0][1]; last_f = [c for c in calls if c[0] == 'F'][-1][1]
        self.assertLessEqual(b, 0.5 + 0.2 + 1e-6)  # its share plus the forward phase's unused time
        self.assertGreater(last_f, 0.2)  # the final forward continuation keeps a protected share

    def test_w20r_gives_backward_the_remainder(self):
        seen = {}
        def fwd(sec): seen.setdefault('F', []).append(sec); return None
        def bwd(sec): seen['B'] = sec; return None
        S.run_schedule(S.SCHEDULES['W20R'], 1.0, fwd, bwd)
        self.assertGreater(seen['B'], 0.9)


if __name__ == '__main__':
    unittest.main()
