"""PEER-METER arm B as REI's default (rei/defaults.py PEER_SHARE_DEFAULT): on per solve in both modes and labeled v8+graph0;
off under REI_LEGACY_DEFAULTS=1 (label v7) and REI_PEER_SHARE=0; an explicit arm wins; nothing leaks out of a solve."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
import json
from rei import solver, backend, graph_cache as GC, defaults, work as W
from rei.solver import Rei, language, _reasoning as RS
from exnihilo import concept_graph as KG
backend.apply('python')
ran = []; real = RS.run
def run(peer, g, task, seconds, *a): ran.append((peer, RS.PEER_SHARE[0])); return real(peer, g, task, seconds, *a)
RS.run = run
X = [[3, 1, 2, 9], [5, 4, 9, 1, 0], [7, 7, 0], [2, 8, 6, 6, 1]]
task = {'cases': [{'input': x, 'output': [(v * v + 3 * i) % 7 for i, v in enumerate(x)]} for x in X]}
out = {'schedule': [solver.DEDUCE, solver.BIDIR, solver.BESTD]}
for mode in ('single-shot', 'lifelong'):
    rei = Rei(mode=mode); ran.clear(); before = dict(GC.STATS); m = W.Meter()
    with language(), W.work_mode(m), rei.exam(): rei.solve(task, 2.0)
    out[mode] = {'arms': sorted({a for p, a in ran}), 'graph': any(p == 'conceptgraph-v1' for p, a in ran),
                 'cache': GC.STATS != before, 'label': GC.accounting_label(rei), 'after': RS.PEER_SHARE[0], 'units': m.units()}
print(json.dumps(out))
'''


def probe(**env):
    e = {k: v for k, v in os.environ.items() if not k.startswith('REI_')} | {'PYTHONPATH': str(ROOT)} | env
    r = subprocess.run([sys.executable, '-c', PROBE], cwd=ROOT, env=e, capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


class PeerShareDefault(unittest.TestCase):
    def check(self, r, arm, label):
        for mode in ('single-shot', 'lifelong'):
            s = r[mode]; self.assertEqual((s['arms'], s['graph'], s['cache'], s['label'], s['after']),
                                          ([arm], arm != 'C', arm == 'B', label, r.get('outside', '')), mode)

    def test_default_is_b_in_both_modes(self): self.check(probe(), 'B', 'v8+graph0')

    def test_switched_off(self): self.check(probe(REI_PEER_SHARE='0'), '', 'v8')

    def test_an_explicit_arm_wins(self): self.check(probe(REI_PEER_SHARE='A') | {'outside': 'A'}, 'A', 'v8')

    def test_legacy_runs_without_it(self):
        r = probe(REI_LEGACY_DEFAULTS='1'); self.check(r, '', 'v7')
        self.assertEqual(r['schedule'], [0.2, 0.3, [['macfac-v1', 0.25], ['conceptgraph-v1', 0.15], ['decompose-v1', 0.6]]])
        self.assertEqual(r, probe(REI_LEGACY_DEFAULTS='1', REI_PEER_SHARE='0'))      # and is the switch-off run, units included

    def test_one_mode_can_be_left_off(self):
        """The frozen rule may admit B to the single shot only: PEER_SHARE_DEFAULT is read per mode."""
        from types import SimpleNamespace as N
        from unittest import mock
        from rei import defaults, graph_cache
        env = {k: v for k, v in os.environ.items() if k != 'REI_PEER_SHARE'}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.dict(defaults.PEER_SHARE_DEFAULT, lifelong=''), mock.patch.object(defaults, 'LEGACY', False):
            self.assertEqual([defaults.peer_share(N(mode=m)) for m in ('single-shot', 'lifelong')], ['B', ''])
            self.assertTrue(graph_cache.accounting_label(N(mode='single-shot')).endswith('+graph0'))


if __name__ == '__main__': unittest.main()
