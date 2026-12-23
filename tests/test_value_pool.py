"""COMPASS-1 value pool (rei/value_pool.py, native pool.rs + Search.pool_export): one native call exports a search's kept
values; the property signatures equal the Python reference computed from the same values (kept_cache) and targets, the
encodings are equal exactly when the values are, and a scorer is called once per pool."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CODE = r'''
import sys, random
sys.path.insert(0, {h!r})
import factorial_equiv as FE
from factorial_equiv import NF, SM, language, reasoning
from rei import value_pool as VP
from exnihilo.cosmos import dump
NF.LAZY_LEVELS = True; NF.COMPACT = {compact!r}
rng = random.Random(3)
tasks = FE.synthetic_tasks(rng, 8) + [t for t in FE.curriculum_tasks()[:6]]
rei = FE.make_rei(); rei._load_memory()
mems = [p for _, p in SM.memories(rei.g)][:8]
cfgs = FE.configs(random.Random(1), mems)
bad = checked = 0
with language(), rei._named(), reasoning._context('macfac-v1', rei.g):
    for name in ('factorial', 'typed'):
        cname, cfg = cfgs[name]; nac = FE.CLASSES[cname][1]
        for t in tasks:
            snap, e = FE.run_one(nac, cfg, t, rei.g, 600, meter_mode=False)
            if getattr(e, '_ne', None) is None: continue
            pool = VP.ValuePool.of(e)
            kept = e._ne.kept_cache()
            seen, ys = set(), []
            for c in t['cases']:
                d = dump(c['input'])
                if d not in seen: seen.add(d); ys.append(c['output'])
            assert pool.n == len(kept) and pool.m == len(ys), (pool.n, len(kept), pool.m, len(ys))
            for i, (prog, visits, vals) in enumerate(kept):
                ref = bytes(VP.props_py(v, ys[j], undefined=v is None) for j, v in enumerate(vals))
                checked += 1
                if pool.signature(i) != ref: bad += 1
                for j in range(len(vals)):
                    for i2 in (0, i):
                        same = (vals[j] is None and kept[i2][2][j] is None) or (vals[j] is not None and kept[i2][2][j] is not None and dump(vals[j]) == dump(kept[i2][2][j]))
                        if (pool.encoding(i, j) == pool.encoding(i2, j)) != same: bad += 1
            calls = []
            class S:
                def score_batch(self, p): calls.append(1); return [0.0] * p.n
            assert len(pool.score(S())) == pool.n and len(calls) == 1
            assert [dump(p) for p in pool.programs()] == [dump(k[0]) for k in kept]
print('checked', checked, 'bad', bad)
'''


class ValuePoolTest(unittest.TestCase):
    def test_pool(self):
        for compact in (False, True):
            p = subprocess.run([sys.executable, '-I', '-c', CODE.format(h=str(ROOT / 'native' / 'harness'), compact=compact)], cwd=ROOT,
                               capture_output=True, text=True, timeout=1800)
            self.assertEqual(p.returncode, 0, p.stderr[-2500:])
            last = p.stdout.strip().splitlines()[-1].split()
            self.assertGreater(int(last[1]), 0)
            self.assertEqual(last[3], '0', p.stdout[-1500:])


if __name__ == '__main__':
    unittest.main()
