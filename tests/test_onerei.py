"""ONE REI (rei/onerei.py): learning off is the plain single-shot solve; learning on keeps visible fits, consolidates
after a level, and offers learned entries only bounded (cap, eligibility, demotion) with an unaided reserve phase."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
X = ['input']
TASK = {'cases': [{'input': [3, 1, 2], 'output': [2, 1, 3]}, {'input': [5, 4], 'output': [4, 5]}]}


class _FakeRei:
    """records the allowance and archived set of each solve; returns `results` in order"""
    def __init__(self, results):
        self.results = list(results); self.calls = []; self.archived = []; self.library = []; self.solutions = []

    def solve(self, task, seconds):
        self.calls.append((round(seconds, 6), list(self.archived)))
        p = self.results.pop(0)
        return {'program': p, 'via': 'deduce', 'ok': lambda c: True}

    def closure(self, chosen):
        return set(chosen)

    def names(self):
        return {}


class OfferTest(unittest.TestCase):
    def _learner(self, results, items):
        from rei import onerei
        L = onerei.Learner(_FakeRei(results), on=True)
        L.items = {n: {'level': lv, 'kind': 'subtree', 'offers': 0, 'uses': 0} for n, lv in items}
        L._archive_all()
        return L

    def test_off_is_the_plain_solve(self):
        from rei import onerei
        rei = _FakeRei([['reverse', X]])
        L = onerei.Learner(rei, on=False)
        L.learn(TASK, ['reverse', X])
        self.assertEqual(rei.solutions, [])                              # nothing kept with learning off
        r, rec = L.solve(TASK, 10.0)
        self.assertEqual(rei.calls, [(10.0, [])]); self.assertEqual(rec['offered'], [])

    def test_no_eligible_entry_is_the_plain_solve(self):
        L = self._learner([['reverse', X]], [('d_la', 0)])
        L.evidence = lambda task: {}
        r, rec = L.solve(TASK, 10.0)
        self.assertEqual(L.rei.calls, [(10.0, ['d_la'])]); self.assertEqual(rec['offered'], [])

    def test_one_phase_full_allowance_cap_8_by_evidence(self):
        L = self._learner([None], [(f'd_l{i:02d}', 0) for i in range(12)])
        ev = {f'd_l{i:02d}': (4 if i >= 9 else 1) for i in range(12)}             # three entries with full evidence
        L.evidence = lambda task: ev
        r, rec = L.solve(TASK, 10.0)
        self.assertEqual(len(L.rei.calls), 1)                                         # no reserve phase
        s, arch = L.rei.calls[0]
        self.assertEqual(s, 10.0); self.assertEqual(len(rec['offered']), 8); self.assertEqual(len(arch), 4)
        self.assertTrue({'d_l09', 'd_l10', 'd_l11'} <= set(rec['offered']))           # task evidence ranks first
        self.assertEqual(L.rei.archived, sorted(L.items))                              # nothing stays offered

    def test_use_is_traced_with_its_level(self):
        L = self._learner([['d_l1', X]], [('d_l1', 1)])
        L.evidence = lambda task: {'d_l1': 3}
        r, rec = L.solve(TASK, 10.0)
        self.assertEqual(rec['used'], ['d_l1']); self.assertEqual(rec['used_levels'], [1]); self.assertEqual(L.items['d_l1']['uses'], 1)

    def test_demoted_entries_come_last(self):
        from rei import onerei
        L = self._learner([], [(f'd_l{i}', 0) for i in range(10)])
        for n in ('d_l0', 'd_l1'):
            L.items[n]['offers'] = onerei.DEMOTE_AFTER                                  # offered 3 times, never used
        ev = {n: 2 for n in L.items}
        chosen = L.choose(ev)
        self.assertEqual(len(chosen), 8); self.assertNotIn('d_l0', chosen); self.assertNotIn('d_l1', chosen)
        self.assertEqual(set(L.choose({'d_l0': 2, 'd_l1': 2})), {'d_l0', 'd_l1'})       # offered when nothing else is eligible


class StreamTest(unittest.TestCase):
    def test_level_order_sessions_and_limit(self):
        import importlib.util, json, tempfile
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location('onerei_run', root / 'experiments/ONE-REI/run.py')
        R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
        with tempfile.TemporaryDirectory() as d:
            for fam in R.FAMILIES:
                for sess in 'AB':
                    tasks = [{'id': f'{lv}-{k}', 'level': lv, 'cases': [], 'hidden': []} for lv in ('control', 3, 2, 1, 0) for k in range(2)]
                    Path(d, f'{fam}{sess}-io.json').write_text(json.dumps({'tasks': tasks}), encoding='utf-8')
            S = R.streams(d)
            seq = [(t['level'], t['src'][-1]) for t in S['S0']]
            self.assertEqual(seq[:4], [(0, 'A'), (0, 'A'), (0, 'B'), (0, 'B')])
            self.assertEqual([t['level'] for t in S['S0']][-1], 'control')
            self.assertEqual(len(S['S1']), 20)
            self.assertEqual(len(R.streams(d, limit=1)['S2']), 5)               # one per level


class SummaryTest(unittest.TestCase):
    def test_rule_and_reports_on_synthetic_rows(self):
        import json, subprocess, tempfile
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            runs, ref = Path(d, 'runs'), Path(d, 'ref'); runs.mkdir(); ref.mkdir()
            off, on, bench = [], [], []
            for k in range(30):
                lv = 2 if k < 25 else 0
                base = {'id': f'S0A:t{k}', 'family': 'S0', 'level': lv, 'found': False, 'units': 100}
                off.append(dict(base, arm='OFF', onerei={'offered': [], 'used': []}))
                bench.append(dict(base, arm='NEW+ALL+M2r+W2'))
                gain = k < 21                                                      # +21 on L2
                on.append(dict(base, arm='ON', found=gain, fit=gain if gain else None, hidden_kernel=gain if gain else None,
                               onerei={'offered': ['d_l1'] if gain else [], 'used': ['d_l1'] if gain else [], 'used_levels': [0] if gain else [],
                                       'used_kinds': ['whole'] if gain else []}))
            for name, rs in (('rows-S0-OFF.jsonl', off), ('rows-S0-ON.jsonl', on)):
                Path(runs, name).write_text('\n'.join(json.dumps(r) for r in rs), encoding='utf-8')
            Path(runs, 'consolidations-S0-ON.jsonl').write_text(json.dumps({'final': True, 'items': {'d_l1': {'level': 0, 'kind': 'whole'}}}), encoding='utf-8')
            Path(ref, 'rows-w0.jsonl').write_text('\n'.join(json.dumps(r) for r in bench), encoding='utf-8')
            out = subprocess.run([sys.executable, '-I', str(root / 'experiments/ONE-REI/summary.py'), str(runs), str(ref)],
                                 capture_output=True, text=True, check=True).stdout
        rep = json.loads(out)
        self.assertEqual(rep['ON - OFF (hidden-valid, wrong) on L2+L3'], [21, 0])
        self.assertTrue(all(rep['rule'].values()), rep['rule'])
        self.assertEqual(rep['offered vs used (ON)']['used by kind']['whole'], 21)
        self.assertEqual(rep['entries stored per level and kind (ON, all families)'], {'L0 whole': 1})
        self.assertIn('grouping and cap (ON solves with eligible entries)', rep)


class RealReiTest(unittest.TestCase):
    def test_equivalent_entries_cannot_fill_the_cap(self):
        """3 programs with the same behaviour on the task plus 8 distinct ones: the offer holds 8 distinct behaviours"""
        from rei import onerei
        from rei.solver import Rei, language, lib_name
        T = {'cases': [{'input': [3, 1, 2, 7], 'output': [7, 2, 1, 3]}, {'input': [5, 4, 9], 'output': [9, 4, 5]}]}
        same = [['reverse', X], ['reverse', ['reverse', ['reverse', X]]], ['reverse', ['d_take', X, ['length', X]]]]
        distinct = [['d_tail', X], ['d_init', X], ['d_nsort', X], ['concat', X, X], ['reverse', ['d_tail', X]],
                    ['d_tail', ['d_tail', X]], ['concat', X, ['reverse', X]], ['d_init', ['d_init', X]]]
        rei = Rei()
        with language():
            L = onerei.Learner(rei, on=True)
            rei.library = same + distinct
            L.items = {lib_name(e): {'level': 0, 'kind': 'whole', 'offers': 0, 'uses': 0} for e in rei.library}
            ev = L.evidence(T)
            self.assertEqual(len(ev), 11)                                                   # all eligible
            info = {}
            chosen = L.choose(ev, info)
            sigs = [L._sig[n] for n in chosen]
        self.assertEqual(len(set(map(lib_name, same)) & set(chosen)), 1)                    # one of the equivalent three
        self.assertEqual(len(chosen), onerei.CAP); self.assertEqual(len(set(sigs)), onerei.CAP)   # 8 distinct behaviours
        self.assertEqual((info['eligible'], info['groups'], info['cut']), (11, 9, 1))

    def test_demotion_survives_separate_exams(self):
        """use / offer counts live in the runner's Learner, outside Rei.exam(): three unused offers in three separate
        exams demote an entry (exam() restores ctx['libbound'], which this state is not part of)"""
        from rei import onerei, work
        from rei.solver import Rei, language
        rei = Rei()
        with language():
            L = onerei.Learner(rei, on=True, k=4)
            for p in (['reverse', ['d_tail', X]], ['d_nsort', ['reverse', ['d_tail', X]]], ['reverse', ['d_tail', X]]):
                L.learn(TASK, p)
            L.consolidate(0)
            real = rei.solve
            rei.solve = lambda task, seconds: {'program': None, 'via': None, 'ok': lambda c: False}
            try:
                ev = {n: 2 for n in L.items}
                L.evidence = lambda task: ev
                for _ in range(onerei.DEMOTE_AFTER):
                    with work.work_mode(work.Meter()), rei.exam():
                        L.solve(TASK, 1.0)
            finally:
                rei.solve = real
            offered = [m for m in L.items if L.items[m]['offers']]
            self.assertTrue(offered)
            for m in offered:                                                              # counts survived three exams
                self.assertEqual((L.items[m]['offers'], L.items[m]['uses']), (onerei.DEMOTE_AFTER, 0))
            L.items['d_lfresh'] = {'level': 0, 'kind': 'subtree', 'offers': 0, 'uses': 0}
            chosen = L.choose({**{m: 2 for m in offered}, 'd_lfresh': 2})
            self.assertEqual(chosen[0], 'd_lfresh')                                        # demoted ones rank after a fresh one


    def test_learn_consolidate_and_eligibility(self):
        from rei import onerei
        from rei.solver import Rei, language
        rei = Rei()
        with language():
            L = onerei.Learner(rei, on=True, k=4)
            for p in (['reverse', ['d_tail', X]], ['d_nsort', ['reverse', ['d_tail', X]]], ['reverse', ['d_tail', X]]):
                L.learn(TASK, p)
            new = L.consolidate(1)
            self.assertTrue(new)
            self.assertTrue(all(L.items[n]['level'] == 1 for n in new))
            from rei.solver import lib_name
            whole = {lib_name(p) for p in (['reverse', ['d_tail', X]], ['d_nsort', ['reverse', ['d_tail', X]]])}
            self.assertTrue(whole <= set(L.items))                                        # every whole L0/L1 solution is an entry
            self.assertTrue(any(L.items[n]['kind'] == 'whole' for n in whole) or all(L.items[n]['kind'] == 'subtree' for n in whole))
            self.assertEqual(sorted(rei.archived), sorted(L.items))                      # archived between solves
            el = L.eligible(TASK)
            ev = L.evidence(TASK)
            self.assertTrue(all(0 <= v <= 4 for v in ev.values()))
            self.assertTrue(set(el) <= set(L.items))
            self.assertEqual(L.eligible({'cases': [{'input': 'not a list', 'output': 1}]}), [])   # runs on no input


if __name__ == '__main__':
    unittest.main()
