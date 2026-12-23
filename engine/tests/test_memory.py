"""Lifelong memory: safeguards, isolation, determinism, legitimacy tests for each new adversary."""
import random
import tempfile
import unittest
from pathlib import Path
from exnihilo import memory as M
from exnihilo import cosmos
from exnihilo.cosmos import IDENT, new_state, initial_cases, step, refs, size, infer, redundant

LW = ['unique', ['words', ['lower', IDENT]]]
WC = ['length', ['words', IDENT]]
SL = ['sort', ['unique', IDENT]]
DS = ['delta', ['sort', IDENT]]
HV = ['values', ['histogram', IDENT]]


def store_with(programs, gen=0, domain='seed'):
    st = M.new_store()
    ids = [M.add(st, p, k, gen, {'gen': gen, 'domain': domain}) for k, p in programs]
    return st, ids


def plain(seed, trials):
    s = new_state(seed, initial_cases()); s['mode'] = 'portfolio'
    for _ in range(trials): step(s, mode='portfolio')
    return s


def warm(st, seed, pol=None, sham=None):
    pol = pol or M.POLICY
    s = new_state(seed, initial_cases()); s['mode'] = 'portfolio'
    chosen = M.select(st, {'text', 'list'}, 'test', random.Random(0), pol)
    M.warm_start(s, st, chosen, pol, sham)
    return s


class Isolation(unittest.TestCase):
    def test_empty_memory_changes_no_decision(self):
        a = plain(42, 150)
        s = warm(M.new_store(), 42)
        for _ in range(150): step(s, mode='portfolio')
        s.pop('memory')
        self.assertEqual(a, s)

    def test_memory_free_arms_never_apply_memory_or_its_derivatives(self):
        st, ids = store_with([('text', LW), ('text', WC), ('list', SL), ('list', DS), ('list', HV)])
        s = warm(st, 7)
        self.assertEqual(sorted(s['memory']['imported']), sorted(ids))
        for _ in range(400): step(s, mode='portfolio')
        hidden = set(ids) | {k for k, v in s['lib'].items() if v.get('memory_tainted')}
        free = [t for t in s['trials'] if t.get('arm') in ('blind', 'learned')]
        self.assertTrue(free)
        for t in free:
            self.assertFalse(refs(t['program']) & hidden, t['program'])
        grounded = [t for t in s['trials'] if t.get('arm') == 'grounded' and refs(t['program']) & set(ids)]
        self.assertTrue(grounded, 'the memory-using arm does use memory')

    def test_ungated_memory_is_visible_to_blind_arm(self):
        st, ids = store_with([('text', LW)])
        s = warm(st, 7, M.UNSAFE)
        self.assertIs(cosmos.memory_free(s, s['lib']), s['lib'])
        s2 = warm(st, 7)
        self.assertNotIn(ids[0], cosmos.memory_free(s2, s2['lib']))

    def test_isolated_control_is_exactly_a_memory_free_run(self):
        self.assertEqual(M.run_fresh(5, initial_cases(), 120), plain(5, 120))

    def test_taint_detector_and_its_legitimacy(self):
        pats = [LW]
        self.assertTrue(cosmos.contains_memory(['length', ['unique', ['words', ['lower', ['input']]]]], pats))
        self.assertTrue(cosmos.contains_memory(['length', ['unique', ['words', ['lower', ['lower', ['input']]]]]], pats),
                        'the hole matches any subtree')
        self.assertFalse(cosmos.contains_memory(['length', ['words', ['lower', ['input']]]], pats),
                         'unrelated programs are not tainted')


class Selection(unittest.TestCase):
    def test_value_not_popularity(self):
        st, (a, b) = store_with([('text', LW), ('text', WC)])
        st['entries'][a]['uses'] = 500
        M._push(st['entries'][a]['value']['enabling'], 0)
        M._push(st['entries'][b]['value']['enabling'], 3)
        pol = M.policy(budget=1, untested_quota=0, revival_quota=0)
        self.assertEqual([p for p, _ in M.select(st, {'text'}, 'd', random.Random(0), pol)], [b])
        pop = M.policy(selector='popularity', budget=1, revival_quota=0)
        self.assertEqual([p for p, _ in M.select(st, {'text'}, 'd', random.Random(0), pop)], [a])

    def test_untested_entries_get_a_quota(self):
        st, ids = store_with([('text', LW), ('text', WC)])
        M._push(st['entries'][ids[0]]['value']['enabling'], 2)
        chosen = dict(M.select(st, {'text'}, 'd', random.Random(0), M.policy(budget=3)))
        self.assertEqual(chosen[ids[0]], 'credit'); self.assertEqual(chosen[ids[1]], 'untested')

    def test_questioned_entries_must_show_value(self):
        st, (a,) = store_with([('text', LW)])
        st['entries'][a]['questioned'] = True
        self.assertEqual(M.select(st, {'text'}, 'd', random.Random(0), M.POLICY), [])
        M._push(st['entries'][a]['value']['instrumental'], 5)
        M._push(st['entries'][a]['value']['enabling'], 0)
        self.assertEqual([p for p, _ in M.select(st, {'text'}, 'd', random.Random(0), M.POLICY)], [a])

    def test_diversity_caps(self):
        progs = [('list', ['sort', ['unique', ['sort', IDENT]]]), ('list', ['unique', ['sort', ['unique', IDENT]]]),
                 ('list', ['sort', ['sort', ['unique', IDENT]]]), ('list', SL), ('list', DS), ('list', HV)]
        st, ids = store_with(progs)
        chosen = M.select(st, {'list'}, 'd', random.Random(0), M.policy(budget=6))
        fams = [st['entries'][p]['family'] for p, _ in chosen]
        self.assertLessEqual(max(fams.count(f) for f in fams), 2)
        unsafe = M.select(st, {'list'}, 'd', random.Random(0), M.policy(M.UNSAFE, budget=6))
        self.assertEqual(len(unsafe), 6)

    def test_kind_and_operator_availability(self):
        st, ids = store_with([('text', LW), ('list', SL)])
        self.assertEqual([p for p, _ in M.select(st, {'list'}, 'd', random.Random(0), M.POLICY)], [ids[1]])

    def test_complementary_pair_enters_together(self):
        st, (a, b, c) = store_with([('text', LW), ('text', WC), ('list', SL)])
        for p in (a, b): M._push(st['entries'][p]['value']['enabling'], -1)
        st['coalitions']['+'.join(sorted((a, b)))] = {'members': sorted((a, b)), 'joint': {'n': 2, 'sum': 6.0, 'sumsq': 18.0},
                                                       'synergy': {'n': 2, 'sum': 8.0, 'sumsq': 32.0}, 'kinds': {'targeted': 2}}
        chosen = dict(M.select(st, {'text'}, 'd', random.Random(0), M.policy(budget=4)))
        self.assertEqual(chosen, {a: 'coalition', b: 'coalition'})
        self.assertTrue(M.protected(st, a))


class Retention(unittest.TestCase):
    def consolidate_idle(self, st, pid, times):
        for _ in range(times):
            s = new_state(1, initial_cases()); s['memory'] = {'imported': [pid]}
            M.consolidate(st, s, M.policy(consolidate=False), 'd', 'r')

    def test_idle_entries_go_dormant_but_are_kept_and_revivable(self):
        st, (a,) = store_with([('text', LW)])
        self.consolidate_idle(st, a, 3)
        e = st['entries'][a]
        self.assertEqual(e['status'], 'dormant'); self.assertEqual(e['program'], LW)
        self.assertEqual(M.select(st, {'text'}, 'd', random.Random(0), M.POLICY), [], 'tried domain: no revival')
        self.assertEqual(M.select(st, {'text'}, 'new-domain', random.Random(0), M.POLICY), [(a, 'revival')])

    def test_valuable_but_quiet_entries_keep_priority(self):
        # Legitimacy test for the dormancy adversary: a building block that enables discoveries without opening new
        # distinctions itself (multiplication, once mastered) must not be put to sleep.
        st, (a, b) = store_with([('text', LW), ('text', WC)])
        M._push(st['entries'][a]['value']['enabling'], 2)
        M._push(st['entries'][b]['value']['instrumental'], 1)
        for p in (a, b): self.consolidate_idle(st, p, 4)
        self.assertEqual(st['entries'][a]['status'], 'active')
        self.assertEqual(st['entries'][b]['status'], 'active')

    def test_unsafe_policy_never_retires(self):
        st, (a,) = store_with([('text', LW)])
        for _ in range(5):
            s = new_state(1, initial_cases()); s['memory'] = {'imported': [a]}
            M.consolidate(st, s, M.policy(M.UNSAFE, consolidate=False), 'd', 'r')
        self.assertEqual(st['entries'][a]['status'], 'active')

    def test_demotion_and_restoration_follow_evidence(self):
        st = M.new_store(); pol = M.policy(budget=12, min_budget=2); st['budget'] = 12
        hi, lo = {'rate': 2.0}, {'rate': 1.0}
        for _ in range(3): M.judge(st, pol, lo, hi)
        self.assertEqual(st['budget'], 6)
        for _ in range(6): M.judge(st, pol, lo, hi)
        self.assertEqual(st['budget'], 2, 'floor: memory stays on probation')
        for _ in range(5): M.judge(st, pol, hi, lo)
        self.assertGreater(st['budget'], 2)


class Controls(unittest.TestCase):
    def test_sham_matches_count_size_kind(self):
        st, ids = store_with([('text', LW), ('text', WC), ('list', SL), ('list', DS)])
        real = warm(st, 3); sham = warm(st, 3, sham=99)
        self.assertEqual(len(real['memory']['imported']), len(sham['memory']['imported']))
        rs = sorted((v['input_kind'], size(v['program'])) for v in real['lib'].values())
        ss = sorted((v['input_kind'], size(v['program'])) for v in sham['lib'].values())
        self.assertEqual(rs, ss)
        for v in sham['lib'].values():
            self.assertFalse(redundant(v['program'])); infer(v['program'], v['input_kind'], {})
        self.assertNotEqual(sorted(real['lib']), sorted(sham['lib']))

    def test_episode_determinism_and_persistence(self):
        pol = M.policy(cf_trials=40, cf_reps=1)
        def lineage():
            st = M.new_store(); reps = []
            for i in range(3): reps.append(M.episode(st, initial_cases(), 20 + i, 120, f'd{i}', pol)[1])
            return st, reps
        a, ra = lineage(); b, rb = lineage()
        def nowall(st):  # wall-clock seconds are recorded as cost but are not decisions
            st = dict(st); st['episodes'] = [{**e, 'cost': {k: v for k, v in e['cost'].items() if 'seconds' not in k}} for e in st['episodes']]
            return st
        self.assertEqual(nowall(a), nowall(b))
        self.assertTrue(a['entries'])
        self.assertIsNotNone(ra[-1]['control'])
        self.assertGreater(ra[-1]['cost']['work'], ra[-1]['cost']['main_work'], 'acquisition cost includes control and replays')
        with tempfile.TemporaryDirectory() as d:
            M.save(a, Path(d) / 'm.json'); self.assertEqual(M.load(Path(d) / 'm.json'), a)


if __name__ == '__main__':
    unittest.main()
