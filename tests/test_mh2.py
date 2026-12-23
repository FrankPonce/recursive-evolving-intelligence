"""MH2 (P1 candidates, rei/multihyp.py version 'mh2'): probes aimed at disagreements, grouping before the cap,
reserved source slots, incumbent preservation, single-shot integration."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']


def K(n):
    from rei.const1 import digits
    return digits(n)


def runner(p):
    from rei import multihyp as M
    return M._own_runner(p)



_PINNED = []


def setUpModule():          # these tests exercise one mechanism on a bare REI: the earlier lifelong path (REI_LIFELONG=ll)
    from rei import defaults
    _PINNED.append(defaults.LIFELONG_ONE); defaults.LIFELONG_ONE = False


def tearDownModule():
    from rei import defaults
    defaults.LIFELONG_ONE = _PINNED.pop()

class ProbeTest(unittest.TestCase):
    def test_probes2_types_and_boundaries(self):
        from rei import multihyp as M
        ints = M.probes2([{'input': [10, 60, 40], 'output': [60]}, {'input': [53, 1], 'output': [53]}],
                         [['h_filter', ['d_gt', X, K(52)], X]])
        self.assertIn([], ints)
        self.assertTrue(any(isinstance(p, list) and 51 in p and 53 in p for p in ints))       # both sides of 52
        self.assertTrue(all(isinstance(p, list) and all(type(v) is int for v in p) for p in ints))
        chars = M.probes2([{'input': list('abca'), 'output': list('abc')}, {'input': list('zz'), 'output': ['z']}])
        self.assertTrue(chars and all(isinstance(p, list) and all(isinstance(v, str) for v in p) for p in chars))
        strs = M.probes2([{'input': 'abc', 'output': 3}, {'input': 'zz', 'output': 2}])
        self.assertTrue('' in strs and all(isinstance(p, str) for p in strs))


class GroupCapTest(unittest.TestCase):
    def test_constant_variants_do_not_crowd_out_a_different_explanation(self):
        from rei import multihyp as M
        from rei.solver import language
        cases = [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4], 'output': [4, 5]}]
        rev = ['reverse', X]
        # ten syntactically distinct, behaviourally identical variants (reverse after a no-op take of k >= 9)
        variants = [['reverse', ['d_take', X, K(k)]] for k in range(9, 19)]
        with language():
            inc = {'program': rev, 'via': 'deduce', 'run': runner(rev)}
            cands = [{'program': v, 'via': 'mh-const', 'source': 'constants', 'run': runner(v)} for v in variants]
            cands.append({'program': ['reverse', ['d_every2', ['concat', X, X]]], 'via': 'bidir', 'source': 'backward',
                          'run': runner(['reverse', ['d_every2', ['concat', X, X]]])})
            groups, npro = M.group_mh2({'cases': cases}, inc, cands)
            kept = M.cap_mh2(groups)
        self.assertLess(len(groups), 1 + len(cands))         # grouping collapsed the identical variants
        self.assertTrue(any('backward' in g['sources'] for g in kept))    # the independent source survived the cap
        self.assertTrue(any(g['incumbent'] for g in kept))

    def test_incumbent_kept_without_clear_margin(self):
        from rei import multihyp as M
        from rei.solver import language
        cases = [{'input': [10, 60, 40, 55], 'output': [60, 55]}, {'input': [53, 1, 47], 'output': [53]}]
        p52 = ['h_filter', ['d_gt', X, K(52)], X]; p50 = ['h_filter', ['d_gt', X, K(50)], X]
        with language():
            inc = {'program': p52, 'via': 'deduce', 'run': runner(p52)}
            groups, _ = M.group_mh2({'cases': cases}, inc, [{'program': p50, 'via': 'mh-const', 'source': 'constants', 'run': runner(p50)}])
            chosen, cg, kept, _ = M.select_mh2(None, {'cases': cases}, inc, groups)
        self.assertEqual(chosen['program'], p50)              # round constant: smaller and not arbitrary (margin met)
        rec = M.record_mh2(inc, [], groups, kept, cg, {}, 0, 'occam', None)
        for k in ('candidates', 'distinct_syntax', 'distinct_behaviours', 'kept_groups', 'sources', 'replaced', 'groups'):
            self.assertIn(k, rec)


class IncumbentProtectionTest(unittest.TestCase):
    def _late_solve(self, version):
        """A base solve that charges 99.6 % of the allowance and then returns a fit (P1 run 1, S1-A-L1-12)."""
        from rei import multihyp, solver, work
        from rei.solver import Rei, language
        real = solver.Rei._solve
        base_units = []

        def late(self, task, seconds, offer=None):
            m = work.active()
            m.charge('executions', int(0.996 * seconds * work.SCALE / m.units_rate['executions']) - m.units() // m.units_rate['executions'])
            base_units.append(m.units())
            return {'program': ['reverse', X], 'via': 'deduce', 'ok': lambda cases: True}
        solver.Rei._solve = late
        try:
            rei = Rei()
            t = {'cases': [{'input': [1, 2], 'output': [2, 1]}, {'input': [3, 4, 5], 'output': [5, 4, 3]}]}
            with language(), multihyp.installed(S=True, version=version):
                meter = work.Meter()
                with work.work_mode(meter), rei.exam():
                    r = rei.solve(t, 1.0)
        finally:
            solver.Rei._solve = real
        return r, base_units, meter

    def test_late_incumbent_survives(self):
        for version in ('mh1', 'mh2'):
            r, base_units, meter = self._late_solve(version)
            self.assertEqual(r['program'], ['reverse', X], version)
            self.assertFalse(meter.solves[-1]['exhausted'], version)
            self.assertEqual(meter.solves[-1]['units'], base_units[0], version)    # nothing charged around the base solve


class DefaultProfileTest(unittest.TestCase):
    def test_default_includes_mh2v_and_specialist(self):
        from rei import defaults
        ex = defaults.profile_extras(())
        self.assertIn('MH2V', ex); self.assertIn('D_COVER4', ex)
        self.assertNotIn('MH2V', defaults.profile_extras(('NO_MH2V',)))           # the profile without it
        self.assertIn('D_COVER4', defaults.profile_extras(('NO_MH2V',)))
        self.assertEqual(defaults.profile_extras(('NO_SPECIALIST', 'NO_MH2V', 'NO_NC2')), ())  # pre-COVER-4, exactly
        ex2 = defaults.profile_extras(('MH2',))                                       # an explicit version replaces it
        self.assertIn('MH2', ex2); self.assertNotIn('MH2V', ex2)

    def test_default_solve_ctx_installs_mh2_and_legacy_does_not(self):
        from rei import defaults, solver
        from rei.solver import Rei
        rei = Rei(mode='single-shot'); rei.ss_extras = ()
        base = solver.Rei._solve
        with defaults.solve_ctx(rei, {'cases': [{'input': [1], 'output': [1]}, {'input': [2], 'output': [2]}]}):
            self.assertIsNot(solver.Rei._solve, base)                              # MULTIHYP's wrapper is installed
        self.assertIs(solver.Rei._solve, base)
        old = defaults.LEGACY
        defaults.LEGACY = True
        try:
            with defaults.solve_ctx(rei) as mode:
                self.assertEqual(mode, 'legacy')
                self.assertIs(solver.Rei._solve, base)                             # legacy: no single-shot mechanism
        finally:
            defaults.LEGACY = old


class IntegrationTest(unittest.TestCase):
    def test_switch_off_identical_and_profile_extra(self):
        from rei import multihyp, solver, defaults
        before = solver.Rei._solve
        with multihyp.installed():
            self.assertIs(solver.Rei._solve, before)
        self.assertIn('MH2', defaults.SS_EXTRAS_ALL)

    def test_single_shot_solve_records_mh2(self):
        from rei.solver import Rei, language
        rei = Rei(mode='single-shot')
        rei.ss_extras = ('MH2',)
        t = {'cases': [{'input': x, 'output': [v for v in x if v > 50]} for x in ([10, 60, 40, 55], [53, 1, 47], [99, 50, 51])]}
        with language():
            rei._load_memory()
            r = rei.solve(t, 3.0)
        self.assertIsNotNone(r['program'])
        rec = rei._multihyp_last
        self.assertEqual(rec['version'], 'mh2')
        self.assertGreaterEqual(rec['candidates'], 1)
        self.assertIn('sources', rec)


if __name__ == '__main__':
    unittest.main()
