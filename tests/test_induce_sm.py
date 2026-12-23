"""SM-1: rei/induce.py is byte-identical to LANG-2b's (MBX 17ad059 / 6a9088c); SMInducer yields exactly I1's cores first;
the SM hypotheses build state-machine programs from supervised and latent rows; nothing is installed by default."""
import hashlib
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))
INDUCE_SHA256 = '8442a2710f44ee66323f3ee854b3f80ffbebf31856bbe7f4d6e012a8586f91fa'   # rei/induce.py at 17ad059 = 6a9088c


def _fits(p, cases):
    from exnihilo.cosmos import execute, dump
    try:
        return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except Exception:  # noqa: BLE001
        return False


class TestInduceSM(unittest.TestCase):
    def test_induce_py_unchanged(self):
        self.assertEqual(hashlib.sha256((ROOT / 'rei' / 'induce.py').read_bytes()).hexdigest(), INDUCE_SHA256)

    def test_default_off(self):
        from rei import deduce, induce_sm  # noqa: F401
        self.assertIsNone(deduce.INDUCE)
        induce_sm.SMInducer('SM2')
        self.assertIsNone(deduce.INDUCE)

    def test_i1_cores_come_first_and_unchanged(self):
        from rei import engine  # noqa: F401
        from rei import induce, induce_sm
        from rei.solver import language, ab_ctx
        mids = [[3, 1, 4, 1, 5], [9, 2, 6, 5], [3, 5, 8, 9, 7, 9], [2, 3, 8, 4]]
        outs = [[(x * 3 + 1) % 7 for x in m] for m in mids]      # an I1 'map' concept
        with language(), ab_ctx():
            a = list(induce.Inducer('I1').cores(mids, outs, time.perf_counter() + 20, 0))
            b = list(induce_sm.SMInducer('SM1').cores(mids, outs, time.perf_counter() + 20, 0))
        self.assertTrue(a)
        self.assertEqual(b[:len(a)], a)

    def test_i1_off_skips_i1_cores(self):
        from rei import engine  # noqa: F401
        from rei import induce_sm
        from rei.solver import language, ab_ctx
        mids = [[3, 1, 4, 1, 5], [9, 2, 6, 5], [3, 5, 8, 9, 7, 9], [2, 3, 8, 4]]
        outs = [[(x * 3 + 1) % 7 for x in m] for m in mids]      # an I1 'map' concept, no state structure
        with language(), ab_ctx():
            ind = induce_sm.SMInducer('SM2', i1=False)
            got = list(ind.cores(mids, outs, time.perf_counter() + 20, 0))
        self.assertEqual(ind.log, [])                          # I1's own hypotheses never ran
        self.assertEqual(ind.level, 'SM2')
        self.assertEqual(len(got), len(ind.sm_yielded))       # everything yielded came from SM hypotheses

    def test_sm_hypotheses_on_dev(self):
        from rei import engine  # noqa: F401
        import tasks as TK
        from rei import induce_sm
        from rei.solver import language, ab_ctx
        TK.GEN_VERSION = 2
        ts = {t['id']: t for t in TK.dev_tasks()[0]}
        want = {'SM0-D1-symparity2-T': ('SM1', 'e_scan2'), 'SM0-D3-reset3-C1': ('SM1', 'e_scan2'),
                'SM0-D1-symparity2-P': ('SM2', 'd_single'), 'SM0-D2-modk53-O': ('SM2', 'h_map')}
        with language(), ab_ctx():
            for tid, (level, head) in want.items():
                t = ts[tid]
                ind = induce_sm.SMInducer(level)
                mids = [c['input'] for c in t['cases']]; outs = [c['output'] for c in t['cases']]
                got = next((p for p in ind.cores(mids, outs, time.perf_counter() + 20, 0) if _fits(p, t['cases'])), None)
                self.assertIsNotNone(got, tid)
                self.assertEqual(got[0], head, tid)
                self.assertTrue(_fits(got, t['hidden']), tid)
                self.assertTrue(ind.sm_yielded, tid)


if __name__ == '__main__':
    unittest.main()
