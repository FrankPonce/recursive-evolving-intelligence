"""HIDE-1's runner: fixed groups and kinds, generated tasks, the models and the rule on made-up rows, and one task end to end
at a tiny budget (no dev material)."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'HIDE-1'))
import hide1 as H  # noqa: E402


class Material(unittest.TestCase):
    def test_groups_fixed_and_disjoint(self):
        g = H.groups()
        self.assertEqual(g, H.groups()); self.assertEqual(sorted(sum(g, [])), list(range(50)))
        self.assertTrue(all(len(x) == 10 for x in g))

    def test_kinds_and_tasks(self):
        for i in range(50):
            self.assertIn(H.kind_of(i, 2 if H._book()[1][i]['param'] else None), H.KINDS + (None,))
        t = H.make_task('unseen', 3)
        self.assertEqual(t, H.make_task('unseen', 3))
        un = set(sum((H.groups()[x] for x in H.UNSEEN_GROUPS), []))
        self.assertTrue({t['f'][0], t['g'][0]} | {d[0] for d in t['distract']} <= un)
        self.assertEqual((len(t['cases']), len(t['hidden'])), (8, 8))
        self.assertNotEqual(t['kf'], 'aggregate')


def _item(cond, label, x, disc_seed):
    return {'cond': cond, 'label': label, 'pos': 'inner' if cond == 'F' else 'outer', 'x': x, 'describe_specgap': False,
            'describe_generic': cond == 'G', 'picker_kind': 'select', 'found': False}


def _rows(n):
    rows = []
    for split in ('train', 'unseen'):
        for s in range(n):
            kf, kg = ('select', 'aggregate') if s % 2 else ('reorder', 'reorder')
            rows.append({'split': split, 'seed': s, 'kf': kf, 'kg': kg, 'items': [
                _item('F', kf, {'t:a': s % 3, 'i:select': 0, 's:g_int': 0}, s),
                _item('G', kg, {'t:a': s % 3, 'i:select': 1, 's:g_int': int(kg == 'aggregate')}, s),
                {'cond': 'T', 'label': 'time', 'pos': None, 'x': {'t:a': s % 3, 's:g_int': 0}, 'found': False}]})
    return rows


class Rule(unittest.TestCase):
    def test_evaluate_and_files(self):
        res = H.evaluate(_rows(60))
        json.dumps(res)
        self.assertEqual(res['verdict']['main'], 'NO VERDICT')            # 60 discriminating unseen items < 200
        self.assertIn('M4 vs M3 (her own search adds)', res['tests_unseen_disc'])
        res = H.evaluate(_rows(500))
        self.assertIn(res['verdict']['main'], ('HER SEARCH ADDS', 'KILLED: HER SEARCH ADDS NOTHING MEASURABLE'))
        self.assertIn('secondary_piece_vs_time', res)
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            (Path(d) / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in _rows(30)), encoding='utf-8')
            H.cmd_fit(type('A', (), {'out': d})())
            self.assertTrue((Path(d) / 'summary.json').exists())

    def test_mcnemar(self):
        self.assertEqual(H.mcnemar([True] * 5 + [False], [False] * 5 + [False])['p_one_sided'], round(1 / 32, 6))


class EndToEnd(unittest.TestCase):
    def test_one_task_tiny_budget(self):
        r = H.job(('train', 2, 0.5))
        self.assertNotIn('error', r, r.get('error'))
        for it in r.get('items', []):
            self.assertFalse(any(k.startswith(('work', 'units')) for k in it['x']))
            json.dumps(it)


if __name__ == '__main__':
    unittest.main()
