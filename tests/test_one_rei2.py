"""ONE-REI-2 verdict (experiments/ONE-REI-2/verdict.py) on fabricated rows in cascade.py's schema: the rule, the controls
guard, the gates (determinism, charged work, coverage) and the reports."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'ONE-REI-2')


def _load(name, path):
    """load a script by its file path under a unique module name (a bare `import verdict` / `import run` takes whatever
    module of that name another test loaded first: ONE-MEM om1's unit failures)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V = _load('one_rei2_verdict', os.path.join(HERE, 'verdict.py'))

ORDERS = ('XYZW', 'ZWXY', 'YZWX', 'WXYZ', 'WZYX', 'YXWZ', 'ZYXW', 'XWZY')
ALLOW = 10 * 10 ** 11


def rows(right_extra=0, wrong_extra=0, ctrl_late=1, over=0, seed=0):
    """one stream: 8 sessions, each 4 learn tasks, 2 L3 exams, 2 controls; extras turn none -> right / wrong"""
    out, k = [], 0
    for si in range(8):
        tasks = [('learn', 1, f't{si}l{j}') for j in range(4)] + [('eval', 3, f't{si}e{j}') for j in range(2)] + \
                [('eval', 'control', f't{si}c{j}') for j in range(2)]
        for ph, lv, tid in tasks:
            ok = (k % 3 == 0); fit = ok
            if not fit and right_extra > 0 and ph == 'learn':
                ok = fit = True; right_extra -= 1
            elif not fit and wrong_extra > 0 and ph == 'learn':
                fit = True; wrong_extra -= 1
            if lv == 'control' and si >= 6:
                ok = fit = (int(tid[-1]) < ctrl_late)
            out.append({'kind': 'solve', 'si': si, 'phase': ph, 'level': lv, 'task_id': tid, 'units': ALLOW - 5 + over,
                        'effective_allowance_units': ALLOW, 'cpu_s': 0.1, 'fit': fit, 'via': 'deduce' if fit else None,
                        'prog': f'p{k}' if fit else None, 'hidden_ok': ok, 'library': [], 'memories': []})
            k += 1
        out.append({'kind': 'session', 'si': si, 'library': 40 + si, 'library_new': [], 'store': si, 'store_new': 1,
                    'depth_max': 0, 'consolidation': {'calls': 3, 'wall_s': 0.0, 'cpu_s': 0.0}, 'learn_tasks': 4,
                    'learned_items': si, 'learned_used_entries': 0})
    return out


class OneRei2Verdict(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, d, arm, stream_rows):
        os.makedirs(os.path.join(self.tmp, d), exist_ok=True)
        for o, rs in zip(ORDERS, stream_rows):
            with open(os.path.join(self.tmp, d, f'{arm}__S0-S3_{o}.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.writelines(json.dumps(r) + '\n' for r in rs)

    def build(self, one, off=None, ll=None, det_one=None):
        ll = ll or [rows() for _ in ORDERS]; off = off or [rows() for _ in ORDERS]
        self.write('ll', 'FIXED', ll); self.write('one', 'ONE', one); self.write('one', 'ONE-OFF', off)
        self.write('ll_det', 'FIXED', ll[:1]); self.write('one_det', 'ONE', (det_one or one)[:1]); self.write('one_det', 'ONE-OFF', off[:1])

    def run_v(self, *extra):
        out = os.path.join(self.tmp, 'v.json')
        with contextlib.redirect_stdout(io.StringIO()):
            V.main(['--ll', os.path.join(self.tmp, 'll'), '--one', os.path.join(self.tmp, 'one'),
                    '--ll-det', os.path.join(self.tmp, 'll_det'), '--one-det', os.path.join(self.tmp, 'one_det'), '--out', out, *extra])
        with open(out, encoding='utf-8') as fh:
            return json.load(fh)

    def test_adopt_when_score_and_guard_hold(self):
        self.build([rows(right_extra=4) for _ in ORDERS])
        r = self.run_v()
        self.assertEqual(r['score ONE vs LL']['total'], 32)
        self.assertEqual(r['score ONE vs LL']['positive streams'], 8)
        self.assertTrue(r['verdict'].startswith('ADOPT'))
        self.assertEqual(r['score ONE vs ONE-OFF (what learning adds)']['total'], 32)

    def test_wrong_fits_count_twice(self):
        self.build([rows(right_extra=4, wrong_extra=1) for _ in ORDERS])     # +4 - 2 x 1 = +2 per stream: +16
        r = self.run_v()
        self.assertEqual(r['score ONE vs LL']['total'], 16)
        self.assertTrue(r['verdict'].startswith('NOT ADOPTED: LL'))

    def test_too_few_positive_streams(self):
        self.build([rows(right_extra=12) for _ in ORDERS[:5]] + [rows() for _ in ORDERS[5:]])
        r = self.run_v()
        self.assertEqual(r['score ONE vs LL']['positive streams'], 5)
        self.assertTrue(r['verdict'].startswith('NOT ADOPTED: LL'))

    def test_controls_guard_alone(self):
        self.build([rows(right_extra=6, ctrl_late=0) for _ in ORDERS])     # +6 learn, -2 late controls per stream
        r = self.run_v()
        self.assertGreaterEqual(r['score ONE vs LL']['total'], 20)
        self.assertIn('only the controls guard failed', r['verdict'])
        self.assertEqual(r['end-of-session controls by session index (summed over streams)']['ONE'][6], 0)

    def test_determinism_gate(self):
        changed = rows(right_extra=4); changed[0] = dict(changed[0], units=changed[0]['units'] - 1)
        self.build([rows(right_extra=4) for _ in ORDERS], det_one=[changed])
        r = self.run_v()
        self.assertTrue(r['verdict'].startswith('NO VERDICT'))
        self.assertFalse(r['gates']['determinism: reruns identical in every arm'])

    def test_charged_work_gate(self):
        self.build([rows(right_extra=4, over=6 * 10 ** 9) for _ in ORDERS])
        r = self.run_v()
        self.assertTrue(r['verdict'].startswith('NO VERDICT'))
        self.assertGreater(r['charged-work violations']['ONE'], 0)

    def test_missing_stream_and_unit_gate(self):
        self.build([rows(right_extra=4) for _ in ORDERS])
        os.remove(os.path.join(self.tmp, 'one', 'ONE__S0-S3_XWZY.jsonl'))
        self.assertTrue(self.run_v()['verdict'].startswith('NO VERDICT'))
        self.build([rows(right_extra=4) for _ in ORDERS])
        self.assertTrue(self.run_v('--unit-ok', '0')['verdict'].startswith('NO VERDICT'))

    def test_transitions_count_distinct_tasks(self):
        self.build([rows(right_extra=4) for _ in ORDERS])
        t = self.run_v()['transitions LL -> ONE']['none -> right']
        self.assertEqual(t['rows'], 32)
        self.assertEqual(t['distinct tasks'], 4)          # the same 4 task ids in every stream

    def test_learning_adds_nothing_reading(self):
        self.build([rows(right_extra=4) for _ in ORDERS], off=[rows(right_extra=4) for _ in ORDERS])
        r = self.run_v()
        self.assertIn('adds nothing yet', r['reading'])
        self.assertEqual(r['score ONE vs ONE-OFF (what learning adds)']['total'], 0)


class LibBoundCutLog(unittest.TestCase):
    """The cut record is bookkeeping only: the kept entries are the old rule's, and no state item is added."""

    class FakeRei:
        def __init__(self):
            self.ctx, self.topk = {}, 5

        def select(self, task, pool=None):
            return set(sorted(pool, key=lambda n: int(n[3:], 16) % 7)[:self.topk])

    def test_same_selection_and_state(self):
        from rei import libbound as LB
        vocab = [f'd_l{i:08x}' for i in range(20)]
        r = self.FakeRei(); st = LB.state(r)
        LB._item(st, 'l:' + vocab[3])['uses'] = 2; LB._item(st, 'l:' + vocab[7])['demoted'] = True
        cfg = LB.Config(); cap = cfg.caps['abstractions']
        live = [n for n in vocab if n != vocab[7]]                       # the old rule, written out
        r.topk = 3 * cap; ranked = sorted(r.select({}, pool=live)); r.topk = 5
        old = set(([n for n in ranked if n == vocab[3]] + [n for n in ranked if n != vocab[3]][:cfg.probation['abstractions']])[:cap])
        kept = LB.select_abstractions(r, {}, vocab, cfg); log = dict(LB.LAST_CUT)
        self.assertEqual(kept, old)
        self.assertEqual(set(st['items']), {'l:' + n for n in vocab})   # items for the vocabulary only, as before
        self.assertTrue(all(it['misses'] == 0 for it in st['items'].values()))
        self.assertEqual(set(log['kept']), kept)
        self.assertEqual(log['selected'], len(log['kept']) + len(log['cut']))
        self.assertTrue(set(log['cut_proven']) <= set(log['cut']))


if __name__ == '__main__':
    unittest.main()
