import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import ms1_controller_v2 as V2  # noqa: E402
from exnihilo import search  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402

SUB = {'A3': True, 'higher': True}
TASK = {'cases': [{'input': [3, 1, 2], 'output': 'never'}, {'input': [5, 4, 9, 7], 'output': 'never'}]}  # unsolvable


class Log(V2.Resumable):
    def _try(self, r, q, lvl):
        self.log.append(dump(q)); super()._try(r, q, lvl)


class LogV1(V2.V1.Timed):
    def _try(self, r, q, lvl):
        self.log.append(dump(q)); super()._try(r, q, lvl)


class LogPlain(search.Enumerator):
    def _try(self, r, q, lvl):
        self.log.append(dump(q)); super()._try(r, q, lvl)


def enum(cls):
    xs = [c['input'] for c in TASK['cases']]
    e = cls({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.log = []
    if hasattr(e, 'arm'): e.arm(TASK)
    return e


class TestTrueResumption(unittest.TestCase):
    def test_sliced_equals_uninterrupted(self):
        with _ctx(SUB):
            a = enum(Log)
            for _ in range(40): a.slice(0.01)
            b = enum(Log); b.slice(0.6)
            c = enum(LogPlain); c.run(0.6)
        self.assertGreater(len(a.log), 500)
        n = min(len(a.log), len(b.log), len(c.log))
        self.assertEqual(a.log[:n], b.log[:n])
        self.assertEqual(b.log[:n], c.log[:n])
        self.assertEqual(len(set(a.log)), len(a.log), 'sliced v2 never revisits a candidate')

    def test_v1_slicing_revisits(self):
        # documents the v1 defect Astra found: resuming re-traverses the unfinished level
        with _ctx(SUB):
            a = enum(LogV1)
            for _ in range(40): a.slice(0.01)
        self.assertLess(len(set(a.log)), len(a.log))

    def test_validity_aware_simulation(self):
        tau = {'plain': [1.0, False], 'know': [2.0, True]}
        self.assertEqual(V2.simulate([['plain', 10]], tau), (0, 1.0))      # wrong program ends the task
        self.assertEqual(V2.simulate([['know', 10]], tau), (1, 2.0))
        self.assertEqual(V2.simulate([['plain', 0.5], ['know', 10]], tau), (1, 2.5))


if __name__ == '__main__':
    unittest.main()
