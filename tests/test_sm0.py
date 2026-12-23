"""SM-0 development material: the generator is deterministic and matches the committed files, task outputs agree with
the machines, and the reference programs and the prototype e_bfs reproduce the tasks in the kernel."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SM0 = ROOT / 'experiments' / 'SM-0'
sys.path.insert(0, str(SM0)); sys.path.insert(0, str(ROOT))


class TestSM0(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tasks as TK
        TK.GEN_VERSION = 1
        cls.tasks, cls.src = TK.dev_tasks()              # version 1: the material SM-0 screened (dev-v1/)
        TK.GEN_VERSION = 2
        cls.tasks2, _ = TK.dev_tasks()                   # version 2: SM-1's material (dev/)

    def test_committed_files_match_generator(self):
        for folder, ts in (('dev-v1', self.tasks), ('dev', self.tasks2)):
            on_disk = []
            for f in sorted((SM0 / folder).glob('SM0-*-io.json')):
                on_disk += json.loads(f.read_text())['tasks']
            self.assertEqual(json.dumps(on_disk, sort_keys=True), json.dumps(ts, sort_keys=True), folder)

    def test_v2_evidence_and_dedup(self):
        for t in self.tasks2:
            f = t['sm']['format']
            self.assertEqual(len(t['cases']), 24 if f in ('P', 'O') else 8, t['id'])
            vis = {json.dumps(c['input']) for c in t['cases']}
            hid = [json.dumps(c['input']) for c in t['hidden']]
            self.assertFalse(vis & set(hid), t['id'])
            self.assertEqual(len(hid), len(set(hid)), t['id'])

    def test_outputs_follow_machines(self):
        import machines as M
        for t in self.tasks:
            m = self.src[t['sm']['machine']]
            for c in t['cases'] + t['hidden'] + t['sm']['hidden_long']:
                f = t['sm']['format']
                if f == 'T':
                    self.assertEqual(c['output'], M.run(m, c['input']))
                elif f == 'P':
                    self.assertEqual(c['output'], [M.run(m, c['input'])[-1]])
                elif f == 'C2':
                    self.assertEqual(c['output'], M.plan(m, *c['input']))

    def test_hidden_never_repeats_visible(self):
        # T, P, O: guaranteed (action sequences are deduplicated). C1: its input is the STATE trace, and distinct action
        # sequences can give the same trace; the screened dev set has 5 such repeats in 3 C1 tasks (recorded defect,
        # RESULT.md; SM-1's converter must deduplicate on the converted input). Pinned so that any change is noticed.
        rep = {}
        for t in self.tasks:
            vis = {json.dumps(c['input']) for c in t['cases']}
            d = sum(json.dumps(c['input']) in vis for c in t['hidden'])
            if t['sm']['format'] in ('T', 'P', 'O'):
                self.assertEqual(d, 0, t['id'])
            elif d:
                rep[t['id']] = d
        self.assertEqual(rep, {'SM0-D1-symparity2-C1': 3, 'SM0-D3-reset3-C1': 1, 'SM0-D5-lock3a2-C1': 1})

    def test_reference_programs_and_bfs(self):
        import refs as R
        import prims
        from rei.solver import language, ab_ctx
        with language(), ab_ctx(), prims.installed():
            for t in self.tasks:
                if t['id'] in ('SM0-D1-parity-T', 'SM0-D3-reset5-T', 'SM0-D2-modk53-C2', 'SM0-D4-track6-C1'):
                    r = R.reference(t, self.src[t['sm']['machine']])
                    self.assertTrue(r['within_caps'], t['id'])
                    self.assertTrue(R.verify(r['program'], t['cases'] + t['hidden']), t['id'])
            par = [t for t in self.tasks if t['id'] == 'SM0-D1-parity-T'][0]
            self.assertEqual(R.reference(par, self.src['parity'])['nodes'], 13)


if __name__ == '__main__':
    unittest.main()
