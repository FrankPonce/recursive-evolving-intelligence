import os
import unittest
from pathlib import Path

from rei import engine  # noqa: F401  (engine on sys.path)
from rei import bench

# 4 physical cores x 2 threads, numbered the way many Linux VMs do it (siblings = cpu i and i + 4)
TOPO = {'cpus': [{'cpu': i, 'core': i % 4, 'package': 0, 'siblings': [i % 4, i % 4 + 4]} for i in range(8)]}


class BenchTest(unittest.TestCase):
    def test_physical_affinity_never_shares_a_core(self):
        plan = bench.plan_affinity(4, 'physical', TOPO)
        cores = [next(c['core'] for c in TOPO['cpus'] if c['cpu'] == cpus[0]) for cpus in plan]
        self.assertEqual(sorted(cores), [0, 1, 2, 3])
        with self.assertRaises(ValueError):
            bench.plan_affinity(5, 'physical', TOPO)

    def test_sibling_affinity_packs_pairs(self):
        plan = bench.plan_affinity(4, 'siblings', TOPO)
        self.assertEqual(plan, [[0], [4], [1], [5]])                      # two cores, both threads each
        self.assertEqual(bench.plan_affinity(3, 'none', TOPO), [None] * 3)

    def test_probes_are_deterministic(self):
        a, b = bench.probe(1500), bench.probe(1500)
        self.assertEqual(a['generated'], 1500)
        self.assertFalse(a['found'])
        self.assertEqual((a['checksum'], a['trials']), (b['checksum'], b['trials']))
        x, y = bench.exec_probe(2000), bench.exec_probe(2000)
        self.assertEqual(x['checksum'], y['checksum'])

    def test_require_cpu_stops_on_another_model(self):
        self.assertEqual(bench.require_cpu('EPYC 9654', {'cpu_model': 'AMD EPYC 9654 96-Core Processor'}), 'AMD EPYC 9654 96-Core Processor')
        with self.assertRaises(bench.WrongMachine):
            bench.require_cpu('EPYC 9654', {'cpu_model': 'AMD EPYC 7B13 64-Core Processor'})

    def test_measurements_need_the_full_language(self):
        from rei.solver import language
        self.assertIn('d_nsort', bench.missing_language())
        with self.assertRaises(bench.ReducedLanguage):
            bench.require_language()
        with language():
            bench.require_language()
        with self.assertRaises(bench.ReducedLanguage):
            bench.require_language()

    def test_experiment_scripts_that_measure_solves_name_the_language(self):
        """a script that builds a Rei and meters or times it must enter language() or call require_language(); those
        named here were written before the rule (new scripts do not join this list)"""
        old = {'DREAM-1/run.py', 'DREAM-1/smoke.py', 'PROCEDURE-WALL/sample_solve.py', 'SEQ-MEM/mem_seq.py',
               'NATIVE-LOOKUP/counters.py', 'NC2-SCORE-COUNT/count_scores.py', 'NC2-REUSE/counters.py'}
        root = Path(__file__).resolve().parent.parent / 'experiments'; bad = set()
        for f in root.glob('*/*.py'):
            s = f.read_text(encoding='utf-8', errors='replace')
            if 'Rei(' in s and any(w in s for w in ('perf_counter', 'process_time', 'Meter()')) and 'language' not in s:
                bad.add(f.relative_to(root).as_posix())
        self.assertEqual(bad - old, set())

    def test_topology_and_clock(self):
        t = bench.topology()
        self.assertEqual(t['logical_cpus'], os.cpu_count())
        c = bench.Clock().stop()
        self.assertGreaterEqual(c['wall'], 0.0)


if __name__ == '__main__':
    unittest.main()
