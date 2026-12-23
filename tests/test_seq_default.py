"""REI's default sequence limits (rei/defaults.py + rei/limits.py): seq-8192 (accounting v8) for Rei() lifelong and
Rei(mode='single-shot'); legacy-256 (v7) under REI_LEGACY_DEFAULTS=1 or REI_LIMITS=legacy-256; an explicit
limits.apply() before rei.solver is imported is kept. Each case runs in a fresh process, with one long-input solve."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
import json, sys
if sys.argv[1] == 'explicit':
    from rei import limits; limits.apply('legacy-256')
from rei.solver import Rei, language
from rei import limits, work
from exnihilo import cosmos
xs = [list(range(n)) for n in (300, 1000, 2000)]
task = {'cases': [{'input': x, 'output': x[::-1]} for x in xs]}
out = {'profile': limits.active(), 'accounting': work.ACCOUNTING_VERSION, 'items': cosmos.MAX_ITEMS,
       'native': list(limits.current()['native'] or [])}
for mode in ('lifelong', 'single-shot'):
    rei = Rei(mode=mode)
    with language(), rei.exam():
        r = rei.solve(task, 2.0)
    out[mode] = r['program'] is not None
print(json.dumps(out))
'''


def probe(case='plain', **env):
    e = {k: v for k, v in os.environ.items() if k not in ('REI_LEGACY_DEFAULTS', 'REI_LIMITS', 'REI_PROFILE')}
    e.update(PYTHONPATH=str(ROOT), **env)
    out = subprocess.run([sys.executable, '-c', PROBE, case], cwd=ROOT, env=e, capture_output=True, text=True, check=True, timeout=900)
    return json.loads(out.stdout.strip().splitlines()[-1])


class SeqDefaultTest(unittest.TestCase):
    def test_default_is_seq_8192_in_both_modes(self):
        r = probe()
        self.assertEqual((r['profile'], r['accounting'], r['items']), ('seq-8192', 'v8', 8192))
        if r['native']: self.assertEqual(r['native'][0], 8192)
        self.assertTrue(r['lifelong']); self.assertTrue(r['single-shot'])     # reverse of 2,000-element lists

    def test_legacy_switches(self):
        for case, env in (('plain', {'REI_LEGACY_DEFAULTS': '1'}), ('plain', {'REI_LIMITS': 'legacy-256'}), ('explicit', {})):
            r = probe(case, **env)
            self.assertEqual((r['profile'], r['accounting'], r['items']), ('legacy-256', 'v7', 256), (case, env))
            if r['native']: self.assertEqual(r['native'][0], 256)
            self.assertFalse(r['lifelong']); self.assertFalse(r['single-shot'])   # inputs beyond 256 items: no fit


if __name__ == '__main__':
    unittest.main()
