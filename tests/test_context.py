import tempfile
import unittest
from pathlib import Path

XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [6, 0, 4, 4]]


def task(f):
    return {'cases': [{'input': x, 'output': f(x)} for x in XS], 'hidden': [{'input': [91, 2, 77], 'output': f([91, 2, 77])}]}


S1 = [lambda x: sorted(x, reverse=True)[1:], lambda x: [v + 1 for v in sorted(x, reverse=True)[1:]],
      lambda x: sorted(x, reverse=True)[1:][::-1], lambda x: [v * 2 for v in sorted(x, reverse=True)[1:]]]


def session(rei, fs):
    for f in fs:
        t = task(f); r = rei.solve(t, 5.0)
        if r['program'] is not None: rei.learn(t, r['program'], r['via'], 'unit')
    rei.consolidate()


class ContextTest(unittest.TestCase):
    def test_private_dependencies_never_searchable(self):
        from rei.solver import Rei, language
        from rei import context as CX
        from exnihilo import cosmos
        rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all')
        seen = []
        orig = rei._solve
        rei._solve = lambda t, s, offer=None: (seen.append(set(cosmos.OPS)), orig(t, s, offer))[1]
        with language():
            CX.set_session(rei, 's1', 'A'); session(rei, S1)
            s1_names = set(rei.ctx['vocab_of']['s1']); self.assertTrue(s1_names)
            CX.set_session(rei, 's2', 'B'); seen.clear()
            rei.solve(task(lambda x: [v - 1 for v in x]), 3.0)
        self.assertTrue(seen)
        self.assertFalse(s1_names & seen[-1])                         # earlier-session entries not enumerable
        self.assertFalse(any(CX.is_lib(n) for n in seen[-1]))  # nothing named leaked into the operator table
        self.assertFalse(s1_names & set(cosmos.OPS))                  # and nothing left installed afterwards

    def test_dependency_complete_memory_persists_and_runs(self):
        from rei.life import start
        from rei.solver import Rei, language, ab_ctx
        from rei import context as CX
        from exnihilo.cosmos import dump
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'rei'; start(path)
            rei = CX.configure(Rei(memory=False, persistent=True, lineage=path, components=('deduce', 'bidir')), vocab='local', scope='all')
            with language():
                CX.set_session(rei, 's1', 'A'); session(rei, S1)
                CX.set_session(rei, 's2', 'A'); CX.set_session(rei, 's1', 'A')
                session(rei, [lambda x: [v + 5 for v in sorted(x, reverse=True)[1:]], lambda x: [v * 3 for v in sorted(x, reverse=True)[1:][::-1]]])
            dep = [e for e in rei.ctx['store'] if e['deps']]
            self.assertTrue(dep, 'no stored memory calls a named entry: the dependency path was not exercised')
            self.assertEqual(rei.ctx['rejected'].get('missing dependency', 0), 0)
            rei.commit('test', {})
            again = Rei(memory=False, persistent=True, lineage=path)
            self.assertIsNotNone(again.ctx)
            with language(), ab_ctx():
                for e in again.ctx['store']:                            # every stored memory runs with private deps
                    for c in e['cases']:
                        self.assertEqual(dump(CX.run(again, e['program'], c['input'], e['deps'])), dump(c['output']))
            self.assertEqual(len(again.ctx['store']), len(rei.ctx['store']))

    def test_store_names_exact(self):
        """Regression: base operators d_last / d_mul share the d_l / d_m prefixes and must never count as missing named
        dependencies; a solution that calls a temporarily activated memory stores it as a private dependency."""
        from rei.solver import Rei, language, ab_ctx
        from rei import context as CX
        from exnihilo.cosmos import dump
        rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act='act')
        CX.set_session(rei, 's1', 'A')
        base = [['d_snoc', ['input'], ['d_last', ['input']]], ['h_map', ['d_mul', ['input'], ['d_k2', ['input']]], ['input']]]

        def cases(p, acts=()):
            with ab_ctx(), CX.activated(rei, list(acts)):
                return {'cases': [{'input': x, 'output': CX.run(rei, p, x, {})} for x in XS]}
        with language():                                              # store() runs outside the substrate, as in solve
            for p in base:
                self.assertIsNotNone(CX.store(rei, cases(p), p, 'unit', 'unit'), (p, rei.ctx.get('reject_errors')))
            self.assertEqual(rei.ctx['rejected'], {})
            m = rei.ctx['store'][0]; n = 'd_m' + m['id'][:10]; self.assertTrue(CX.is_mem(n))
            q = ['reverse', [n, ['input']]]; t = cases(q, [m])
            pid = CX.store(rei, t, q, 'unit', 'unit')                 # stored after the activation ended
            self.assertIsNotNone(pid, rei.ctx['rejected'])
            e = next(e for e in rei.ctx['store'] if e['id'] == pid)
            self.assertIn(n, e['deps'])
            self.assertNotIn(n, __import__('exnihilo.cosmos', fromlist=['OPS']).OPS)
            with ab_ctx():
                for c in t['cases']:
                    self.assertEqual(dump(CX.run(rei, q, c['input'], e['deps'])), dump(c['output']))
        self.assertFalse(CX.is_lib('d_last') or CX.is_mem('d_mul') or CX.is_mem('d_max'))

    def test_restore_vs_local(self):
        from rei.solver import Rei, language
        from rei import context as CX
        for vocab, expect in (('restore', True), ('local', False)):
            rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab=vocab, scope='session')
            with language():
                CX.set_session(rei, 's1', 'A'); session(rei, S1); a = set(CX.working(rei))
                CX.set_session(rei, 's2', 'B'); self.assertEqual(CX.working(rei), set())
                CX.set_session(rei, 's3', 'A')
            self.assertEqual(bool(a) and CX.working(rei) == a, expect)

    def test_activation_binds(self):
        from rei.solver import Rei, language
        from rei import context as CX
        acts = {}
        for mode in ('act', 'rand'):
            rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act=mode, r=2)
            with language():
                CX.set_session(rei, 's1', 'A'); session(rei, S1 + [lambda x: x[::-1], lambda x: sorted(x)])
                CX.set_session(rei, 's2', 'B')
                t = task(lambda x: [v + 1 for v in sorted(x, reverse=True)[1:]])
                exact, ranked, _ = CX.recall(rei, t)
                acts[mode] = [e['id'] for e in CX.activation_set(rei, t, ranked)]
        self.assertEqual(len(acts['act']), 2); self.assertEqual(len(acts['rand']), 2)
        self.assertNotEqual(set(acts['act']), set(acts['rand']))


if __name__ == '__main__':
    unittest.main()
