"""ONE-MEM verdict (experiments/ONE-MEM/verdict.py) on fabricated rows: the rule (score, positive streams, L3, controls,
score without exact recall), the identity gate, gains by group."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest



def _load(name, path):
    """load a script by its file path under a unique module name (a bare `import verdict` / `import run` takes whatever
    module of that name another test loaded first: ONE-MEM om1's unit failures)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path); mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


V = _load('one_mem_verdict', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'experiments', 'ONE-MEM', 'verdict.py'))

ORDERS = ('XYZW', 'ZWXY', 'YZWX', 'WXYZ', 'WZYX', 'YXWZ', 'ZYXW', 'XWZY')
ALLOW = 10 * 10 ** 11


def rows(gain_learn=0, gain_l3=0, recall_gains=0, same=True):
    out, k = [], 0
    for si in range(8):
        tasks = [('learn', 1, f't{si}l{j}') for j in range(4)] + [('eval', 3, f't{si}e{j}') for j in range(4)] + \
                [('eval', 'control', f't{si}c{j}') for j in range(2)]
        for ph, lv, tid in tasks:
            ok = (k % 3 == 0) and lv != 3; r = {'via': 'deduce' if ok else None}
            if not ok and ph == 'learn' and recall_gains > 0:
                ok = True; recall_gains -= 1; r = {'via': 'recall', 'exact_recall': True, 'exact_same_task': same, 'used_memories': 1}
            elif not ok and ph == 'learn' and gain_learn > 0:
                ok = True; gain_learn -= 1; r = {'via': 'bidir', 'used_memories': 1, 'activated': 2}
            elif not ok and lv == 3 and gain_l3 > 0:
                ok = True; gain_l3 -= 1; r = {'via': 'bidir', 'used_memories': 1, 'activated': 2}
            out.append({'kind': 'solve', 'si': si, 'phase': ph, 'level': lv, 'task_id': tid, 'units': ALLOW - 5,
                        'effective_allowance_units': ALLOW, 'cpu_s': 0.1, 'fit': ok, 'prog': f'p{k}' if ok else None,
                        'hidden_ok': ok, **r})
            k += 1
        out.append({'kind': 'session', 'si': si, 'library': 1, 'library_new': [], 'store': 0, 'store_new': 0, 'depth_max': 0,
                    'consolidation': {'calls': 3, 'wall_s': 0, 'cpu_s': 0}, 'learn_tasks': 4})
    return out


class OneMemVerdict(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def write(self, sub, arm, srows, orders=ORDERS):
        os.makedirs(os.path.join(self.d, sub), exist_ok=True)
        for o, rs in zip(orders, srows):
            with open(os.path.join(self.d, sub, f'{arm}__S0-S3_{o}.jsonl'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.writelines(json.dumps(r) + '\n' for r in rs)

    def run_v(self, mem, one=None, ident=None):
        one = one or [rows() for _ in ORDERS]
        self.write('ref', 'ONE', one)                                   # lr1's ONE arm
        self.write('runs', 'ONE-MEM', mem); self.write('runs', 'ONE', ident or one[:1])     # identity stream (XYZW)
        self.write('det', 'ONE-MEM', mem[:1])
        out = os.path.join(self.d, 'v.json')
        with contextlib.redirect_stdout(io.StringIO()):
            V.main(['--runs', os.path.join(self.d, 'runs'), '--det', os.path.join(self.d, 'det'), '--ref', os.path.join(self.d, 'ref'), '--out', out])
        with open(out, encoding='utf-8') as fh:
            return json.load(fh)

    def test_goes_forward_on_net_and_sign_test(self):
        r = self.run_v([rows(gain_learn=4) for _ in ORDERS])            # 4 distinct tasks better, none worse
        self.assertEqual(r['score ONE-MEM vs ONE']['total'], 32)
        self.assertEqual(r['paired sign test, distinct tasks (the rule)']['tasks better'], 4)
        self.assertAlmostEqual(r['paired sign test, distinct tasks (the rule)']['p one-sided'], 1 / 16)
        self.assertTrue(r['verdict'].startswith('PROMISING'))            # 4 of 4 tasks: p = 0.0625, not < 0.05
        r = self.run_v([rows(gain_learn=4, gain_l3=3) for _ in ORDERS])  # 7 distinct tasks better
        self.assertTrue(r['verdict'].startswith('GOES FORWARD'))
        self.assertEqual(r['target readings, net by set (no cutoff)']['eval L3'], 24)

    def test_score_without_exact_recall_is_a_reading(self):
        r = self.run_v([rows(recall_gains=4) for _ in ORDERS])
        self.assertEqual(r['score ONE-MEM vs ONE']['without exact recall'], 0)
        self.assertIn('score without exact recall: +0', r['verdict'])
        self.assertEqual(r['gains by group (rows, distinct tasks)']['same task seen before (exact recall)'], [32, 4])

    def test_same_tree_reference_has_no_identity_gate(self):
        one = [rows() for _ in ORDERS]; mem = [rows(gain_learn=4, gain_l3=3) for _ in ORDERS]
        self.write('ref', 'ONE', one); self.write('runs', 'ONE-MEM', mem); self.write('det', 'ONE-MEM', mem[:1])
        out = os.path.join(self.d, 'v.json')
        with contextlib.redirect_stdout(io.StringIO()):
            V.main(['--runs', os.path.join(self.d, 'runs'), '--det', os.path.join(self.d, 'det'), '--ref', os.path.join(self.d, 'ref'),
                    '--same-tree', '--out', out])
        with open(out, encoding='utf-8') as fh:
            r = json.load(fh)
        self.assertFalse(any(k.startswith('identity') for k in r['gates']))
        self.assertTrue(r['verdict'].startswith('GOES FORWARD'))

    def test_dropped_and_gates(self):
        r = self.run_v([rows() for _ in ORDERS])
        self.assertTrue(r['verdict'].startswith('DROPPED'))
        changed = [rows()]; changed[0][0] = dict(changed[0][0], units=1)
        r = self.run_v([rows(gain_learn=4) for _ in ORDERS], ident=changed)
        self.assertTrue(r['verdict'].startswith('NO VERDICT'))


if __name__ == '__main__':
    unittest.main()
