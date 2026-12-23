"""SMALL-GUIDE split invariant, checked on FRESH generated records before any run (lesson of GUIDE-2b's void test part):
a target assigned to val or test never equals a train target's program, up to constants, or by family. Also the one
representation gap found in split.py: a program whose whole body is a constant expression has skeleton 'K' but several
families, so constant targets must stay excluded (they are, by constant outputs). Small records, Python backend."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'experiments' / 'SMALL-GUIDE', ROOT / 'experiments' / 'GUIDE-2b'):
    sys.path.insert(0, str(p))


class TestSplitOverlap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('GUIDE2B_CAPS', '15000,15000')
        import guide2b as G
        import replay as RP
        G._init()
        cls.parts = {}
        import random
        for w in range(16):
            with G.vocabulary(G._REI[0], 'base'):
                rec = RP.record(G.world_inputs(w), max_level=3, cap=15000)
            tg, _ = G.choose_targets(rec, w, 'base', random.Random(w))
            for t in tg:
                cls.parts.setdefault(t['part'], []).append(rec.programs[t['value']])

    def test_no_overlap_between_parts(self):
        import replay as RP
        train = self.parts.get('train', [])
        self.assertTrue(train, 'no train targets in the sample')
        for part in ('val', 'test'):
            ov = RP.overlap(train, self.parts.get(part, []))
            self.assertEqual((ov['same_program'], ov['same_up_to_constants'], ov['same_family']), (0, 0, 0), (part, ov))

    def test_constant_programs_are_never_targets(self):
        import split as S
        for ps in self.parts.values():
            for p in ps:
                self.assertFalse(S.constant(p), 'a whole-constant program would share the skeleton K across families')


if __name__ == '__main__':
    unittest.main()
