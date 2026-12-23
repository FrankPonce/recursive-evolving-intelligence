import unittest


class SolverTest(unittest.TestCase):
    def test_entry_point_solves_learns_and_grows(self):
        from rei.solver import Rei, language
        rei = Rei(memory=False, components=('deduce', 'bidir'))
        xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8]]
        task = {'cases': [{'input': x, 'output': sorted(x, reverse=True)} for x in xs]}
        hidden = [{'input': [10, 2, 33], 'output': [33, 10, 2]}]
        with language():
            r = rei.solve(task, 5.0)
            self.assertIsNotNone(r['program'])
            self.assertTrue(r['ok'](hidden))
            rei.learn(task, r['program'], r['via'])
            rei.consolidate()
        self.assertTrue(rei.library)

    def test_named_abstractions_are_operators(self):
        # a deduce + bidir only REI: mechanism test under the legacy schedule (rei/defaults.py; the DECOMPOSE
        # schedule was measured with REI-best present and starves deduce without it)
        from rei import defaults
        defaults.apply(legacy=True)
        self.addCleanup(defaults.apply, False)
        from rei.solver import Rei, language, lib_name
        from exnihilo import cosmos
        rei = Rei(memory=False, components=('deduce', 'bidir'), abstraction='named')
        xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8], [6, 0, 4, 4]]
        mk = lambda f: {'cases': [{'input': x, 'output': f(x)} for x in xs]}
        with language():
            for f in (lambda x: sorted(x, reverse=True)[1:], lambda x: sorted(x, reverse=True)[1:][::-1]):
                t = mk(f); r = rei.solve(t, 5.0); self.assertIsNotNone(r['program'])
                rei.learn(t, r['program'], r['via'])
            new = rei.consolidate()
            self.assertTrue(new)
            names = set(rei.names())
            self.assertTrue(all(lib_name(e) in names for e in rei.library))
            self.assertFalse(names & set(cosmos.OPS))                    # installed only while REI works
            t = mk(lambda x: [v + 1 for v in sorted(x, reverse=True)[1:]])
            r = rei.solve(t, 5.0)
            self.assertIsNotNone(r['program'])
            self.assertTrue(r['ok']([{'input': [10, 2, 33, 5], 'output': [11, 6, 3]}]))

    def test_relevance_offers_a_subset_and_forgets_unused(self):
        # a deduce + bidir only REI: mechanism test under the legacy schedule (rei/defaults.py; the DECOMPOSE
        # schedule was measured with REI-best present and starves deduce without it)
        from rei import defaults
        defaults.apply(legacy=True)
        self.addCleanup(defaults.apply, False)
        from rei.solver import Rei, language
        rei = Rei(memory=False, components=('deduce', 'bidir'), relevance=True, topk=2)
        xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8], [6, 0, 4, 4]]
        mk = lambda f: {'cases': [{'input': x, 'output': f(x)} for x in xs]}
        fs = [lambda x: sorted(x, reverse=True)[1:], lambda x: sorted(x)[::2][::-1], lambda x: [v * 2 for v in x][1:][::-1]]
        with language():
            for f in fs:
                t = mk(f); r = rei.solve(t, 5.0); rei.learn(t, r['program'], r['via'])
            rei.consolidate()
            self.assertGreater(len(rei.active()), 2)
            t = mk(lambda x: [v + 1 for v in sorted(x, reverse=True)[1:]])
            chosen = rei.select(t)
            self.assertEqual(len(chosen), 2)
            r = rei.solve(t, 5.0)
            self.assertIsNotNone(r['program'])
            for _ in range(3):
                rei.consolidate()
            self.assertTrue(rei.archived)                               # never-used entries are archived, not deleted
            self.assertTrue(set(rei.archived) <= set(rei.names()))


if __name__ == '__main__':
    unittest.main()


class ExamTest(unittest.TestCase):
    def test_exam_leaves_state_unchanged(self):
        """Learning-off solves inside Rei.exam() leave REI's whole engine state as it was; outside it, the backward
        witness statistics change (so the test really exercises them)."""
        from rei.solver import Rei, language
        from exnihilo.lineage import full_hash
        xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
        fs = [lambda x: [v * 3 + 1 for v in x], lambda x: [v - 7 for v in x[::-1]], lambda x: x[1:] + [sum(x)]]
        tasks = [{'cases': [{'input': x, 'output': f(x)} for x in xs]} for f in fs]
        rei = Rei(memory=False, components=('bidir',))
        with language():
            h0 = full_hash(rei.g.state)
            with rei.exam():
                for t in tasks: rei.solve(t, 2.0)
            self.assertEqual(full_hash(rei.g.state), h0)
            for t in tasks: rei.solve(t, 2.0)
            self.assertNotEqual(full_hash(rei.g.state), h0)

    def test_warm_process_fills_engine_caches(self):
        """warm_process() builds the process-wide macfac cache outside any timed task."""
        from rei.solver import warm_process
        from exnihilo import macfac
        warm_process(0.5)
        self.assertGreater(len(macfac._CACHE), 1000)

    def test_witness_stats_transfer_only_statistics(self):
        """witness_stats/load_witness_stats move the acquired statistics (utility, paths) and nothing else."""
        from rei.solver import Rei, language
        from exnihilo.lineage import full_hash
        xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]
        fs = [lambda x: [v * 3 + 1 for v in x], lambda x: [v - 7 for v in x[::-1]]]
        a, b = Rei(memory=False, components=('bidir',)), Rei(memory=False, components=('bidir',))
        with language():
            for f in fs: a.solve({'cases': [{'input': x, 'output': f(x)} for x in xs]}, 2.0)
        sa = a.witness_stats()
        self.assertNotEqual(sa, b.witness_stats())                      # a acquired something
        other = full_hash({k: v for k, v in b.g.state.items() if k != 'witnesses'})
        b.load_witness_stats(sa)
        self.assertEqual(b.witness_stats(), sa)
        self.assertEqual(full_hash({k: v for k, v in b.g.state.items() if k != 'witnesses'}), other)
        self.assertEqual({c: e['status'] for c, e in b.g.state['witnesses']['entries'].items()},
                         {c: e['status'] for c, e in a.g.state['witnesses']['entries'].items()})
