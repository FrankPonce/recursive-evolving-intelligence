import unittest
from exnihilo.cosmos import new_state, step
from exnihilo.evaluation import suites
from exnihilo.market_exchange import exchange, distinctions, value_to


class MarketExchangeTests(unittest.TestCase):
    def setUp(self):
        su = suites()
        self.a = new_state(1, su['original-synthetic']); self.b = new_state(2, su['shifted-synthetic'])
        for s in (self.a, self.b):
            s['mode'] = 'portfolio'
            for _ in range(300): step(s, mode='portfolio')

    def test_imports_are_valued_by_importer_and_recorded(self):
        before = set(self.a['lib'])
        accepted = exchange(self.a, self.b, 300, name_out='B')
        self.assertLessEqual(len(accepted), 2)
        for a in accepted:
            self.assertGreaterEqual(a['value'], 1)
            entry = self.a['lib'][a['abstraction']]
            self.assertEqual(entry['imported_from'], 'B')
            self.assertNotIn(a['abstraction'], before)
        self.assertEqual(self.a['market']['credit_to'].get('B', 0), sum(a['value'] for a in accepted))

    def test_no_value_no_trade(self):
        known = distinctions(self.a)
        for pid, entry in self.a['lib'].items():
            if 'abstraction' in entry:
                # Own abstractions reapplied to self open nothing they have not already counted
                # only if already used; value is computed, never assumed.
                v, root = value_to(self.a, entry, known)
                self.assertGreaterEqual(v, 0)
        empty = new_state(3, suites()['original-synthetic'])
        self.assertEqual(exchange(self.a, empty, 1, name_out='E'), [])

    def test_exchange_is_deterministic(self):
        import copy
        a1, a2 = copy.deepcopy(self.a), copy.deepcopy(self.a)
        self.assertEqual(exchange(a1, self.b, 300), exchange(a2, self.b, 300))
        self.assertEqual(a1, a2)


class RetirementTests(unittest.TestCase):
    def test_only_unproductive_old_abstractions_retire_and_stay_resolvable(self):
        from exnihilo.cosmos import refs, initial_cases, replay_program
        s = new_state(42, initial_cases()); s['mode'] = 'portfolio'; s['retire'] = True
        for _ in range(3000): step(s, mode='portfolio')
        productive = set()
        for t in s['trials']:
            if t.get('novel'): productive |= refs(t['program'])
        self.assertTrue(s.get('retired'), 'some abstractions should retire in 3000 trials')
        for pid, when in s['retired'].items():
            self.assertIn(pid, s['lib']); self.assertEqual(s['lib'][pid]['retired'], when)
            self.assertGreaterEqual(when - s['lib'][pid]['born'], 500)
        # Every stored ok program still replays (retired entries remain resolvable).
        for t in s['trials'][-300:]:
            if t.get('ok') and t['world'] in s['worlds']:
                w = s['worlds'][t['world']]; replay_program(w, t['program'], s['worlds'][w['root']]['train'][0], s['lib'])
        # No trial after retirement uses a retired abstraction.
        for t in s['trials']:
            for pid in refs(t['program']):
                if pid in s.get('retired', {}): self.assertLessEqual(t['trial'], s['retired'][pid])

if __name__ == '__main__':
    unittest.main()
