"""SM-1 Stage B stream material: deterministic, matches the committed files, runner layout, no Stage A task reused."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'SM-1')); sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))


class TestStreams(unittest.TestCase):
    def test_streams(self):
        import streams as S
        import tasks as TK
        built = S.build()
        for sid, ts in built.items():
            on_disk = json.loads((ROOT / 'experiments' / 'SM-1' / 'streams' / f'{sid}-io.json').read_text())['tasks']
            self.assertEqual(json.dumps(on_disk, sort_keys=True), json.dumps(ts, sort_keys=True), sid)
            self.assertEqual([sum(t['level'] == L for t in ts) for L in (0, 1, 2, 3, 'control')], [2, 2, 2, 4, 3], sid)
            self.assertTrue(all(t['id'].startswith('SMS-') for t in ts))
        self.assertEqual(sorted(built), [f'S{i}{p}' for i in range(4) for p in 'AB'])
        TK.GEN_VERSION = 2
        key = lambda t: json.dumps([t['cases'], t['hidden']], sort_keys=True)
        dev = {key(t) for t in TK.dev_tasks()[0]}
        self.assertFalse(dev & {key(t) for ts in built.values() for t in ts})


if __name__ == '__main__':
    unittest.main()
