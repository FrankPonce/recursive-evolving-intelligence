"""ASK-RETRY unit gate (experiments/ASK-RETRY/PLAN.md): seeded sample, failed set from base rows, counts, wrong-fit
split and the frozen decision, on synthetic rows; bench_mode reads the selected task file."""
import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'ASK-RETRY')); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
import retry as R  # noqa: E402

A = R.ARM


def write_rows(d, rows):
    d.mkdir(parents=True, exist_ok=True)
    (d / 'rows-w0.jsonl').write_text(''.join(json.dumps(dict(r, arm=A)) + '\n' for r in rows), encoding='utf-8')


def ok(i):
    return {'id': i, 'found': True, 'fit': True, 'hidden_kernel': True, 'units': 1e11}


def none(i, units=10e11):
    return {'id': i, 'found': False, 'units': units, 'exhausted': True}


def bad(i):
    return {'id': i, 'found': True, 'fit': True, 'hidden_kernel': False, 'units': 1e11}


class TestRetry(unittest.TestCase):
    def test_sample_is_seeded_sorted_and_inside(self):
        ids = [f'S{k % 4}A:S{k % 4}-A-L2-{k:03d}' for k in range(120)]
        s1, s2 = R.sample(ids), R.sample(list(reversed(ids)))
        self.assertEqual(s1, s2); self.assertEqual(len(s1), 50); self.assertTrue(set(s1) <= set(ids))
        self.assertEqual(s1, sorted(s1))
        self.assertEqual(R.sample(ids[:7]), sorted(ids[:7]))         # fewer than 50 failures: all of them

    def test_summary_counts_and_decision(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            ids = [f'S0A:S0-A-L{1 + k % 3}-{k:02d}' for k in range(20)]
            base = [ok(ids[0]), ok(ids[1])] + [none(i) for i in ids[2:19]] + [bad(ids[19])]
            write_rows(d / 'base', base)
            failed = R.failed_ids(R.rows(d / 'base'))
            self.assertEqual(len(failed), 18)                           # 17 no program + 1 wrong fit
            # at 60 s: 2 opened, 1 new wrong fit, the old wrong fit stays wrong
            r60 = [ok(ids[2]), ok(ids[3]), bad(ids[4]), bad(ids[19])] + [none(i, 60e11) for i in ids[5:19]]
            write_rows(d / 'r60', r60)
            samp = R.sample(failed)
            (d / 's.txt').write_text('\n'.join(samp) + '\n', encoding='utf-8')
            write_rows(d / 'r600', [ok(i) for i in samp[:5]] + [none(i, 600e11) for i in samp[5:]])
            s = R.summary(d / 'base', d / 'r60', d / 'r600', d / 's.txt')
            c = s['retry60_failed']
            self.assertEqual((c['opened'], c['wrong_fits'], c['wrong_fits_new'], c['wrong_fits_already_at_10s']), (2, 2, 1, 1))
            self.assertEqual(c['net_opened_minus_new_wrong'], 1)
            self.assertEqual(c['opened_share'], round(2 / 18, 4))
            self.assertTrue(s['decision'].startswith('RETRY'))          # 2 / 18 = 11.1 % >= 10 %
            self.assertTrue(s['integrity']['sample_matches_seed']); self.assertTrue(s['integrity']['sample_inside_failed_set'])
            self.assertEqual(s['sample50_at_600s']['opened'], 5)
            write_rows(d / 'r60', [ok(ids[2])] + [none(i, 60e11) for i in ids[3:19]])
            self.assertTrue(R.summary(d / 'base', d / 'r60', d / 'r600', d / 's.txt')['decision'].startswith('ASK DIRECTLY'))

    def test_bench_mode_reads_selected_task_file(self):
        import bench_mode
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / 'failed.jsonl'
            f.write_text(json.dumps({'id': 'S0A:S0-A-L1-01', 'cases': [{'input': [1], 'output': [1]}],
                                     'hidden': [{'input': [2], 'output': [2]}]}) + '\n', encoding='utf-8')
            ts = bench_mode.load_tasks(argparse.Namespace(tasks=str(f), io_dir=None, io_glob=None, sessions=''))
            self.assertEqual([t['id'] for t in ts], ['S0A:S0-A-L1-01'])
            self.assertEqual(R.family(ts[0]['id']), 'S0'); self.assertEqual(R.level(ts[0]['id']), 'L1')


if __name__ == '__main__':
    unittest.main()
