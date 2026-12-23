"""ONE-MEM stage 2 verdict (experiments/ONE-MEM/stage2_verdict.py): the frozen rule on 2 spent F streams, outcome wording."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('one_mem_stage2_verdict', os.path.join(HERE, '..', 'experiments', 'ONE-MEM', 'stage2_verdict.py'))
SV = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(SV)
_spec = importlib.util.spec_from_file_location('one_mem_test_rows', os.path.join(HERE, 'test_one_mem.py'))
TR = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(TR)
STREAMS = ('F0-F3_XYZW', 'F4-F7_XYZW')


class Stage2Verdict(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def write(self, sub, arm, srows):
        os.makedirs(os.path.join(self.d, sub), exist_ok=True)
        for s, rs in zip(STREAMS, srows):
            with open(os.path.join(self.d, sub, f'{arm}__{s}.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.writelines(json.dumps(r) + '\n' for r in rs)

    def run_sv(self, mem):
        one = [TR.rows() for _ in STREAMS]
        self.write('one', 'ONE', one); self.write('runs', 'ONE-MEM', mem); self.write('det', 'ONE-MEM', mem[:1])
        out = os.path.join(self.d, 'v.json')
        with contextlib.redirect_stdout(io.StringIO()):
            SV.main(['--runs', os.path.join(self.d, 'runs'), '--det', os.path.join(self.d, 'det'), '--ref', os.path.join(self.d, 'one'), '--out', out])
        with open(out, encoding='utf-8') as fh:
            return json.load(fh)

    def test_passes_with_two_streams(self):
        r = self.run_sv([TR.rows(gain_learn=4, gain_l3=3) for _ in STREAMS])      # 7 distinct tasks better
        self.assertTrue(r['verdict'].startswith('STAGE 2 PASSES'), r['verdict'])
        self.assertNotIn('smoke', r['verdict'])
        self.assertFalse(any(k.startswith('identity') for k in r['gates']))

    def test_not_confirmed_and_promising(self):
        self.assertTrue(self.run_sv([TR.rows() for _ in STREAMS])['verdict'].startswith('NOT CONFIRMED'))
        self.assertTrue(self.run_sv([TR.rows(gain_learn=4) for _ in STREAMS])['verdict'].startswith('PROMISING'))   # 4 tasks: p 0.0625


if __name__ == '__main__':
    unittest.main()
