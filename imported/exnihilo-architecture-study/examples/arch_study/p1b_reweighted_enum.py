"""P1b (architecture study, follow-up arm added after P1's result; labelled as such): the learned guide placed INSIDE
REI's enumerator instead of replacing it (BUSTLE-style value reweighting, Odena et al. 2021).

ENUM-RW: REI's own search.Enumerator, unchanged generation and observational equivalence; the only change is WHERE a
new behaviour is stored: a value judged unlikely to be part of the solution is placed 1 or 2 levels higher, so it is
combined later (completeness is kept: nothing is dropped). The value classifier is a logistic model over the same
generic property signatures as P1 (value against target), trained on the same 4,000 dreams (same seeds, same withheld
links). Run on P1's saved 144 tasks; counts are deterministic, so they are comparable with P1's ENUM arm.
Also derived (no new run): PORT, an OOPS-style time share of P1's BEAM-POL and ENUM (each gets half the budget).
"""
import argparse
import json
import math
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(Path(__file__).resolve().parent))
import p1_policy_vs_enum as P  # noqa: E402
from exnihilo import cosmos, pulsar  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402


def value_rows(rng, n_dreams, banned, neg=6):
    rows = []
    for _ in range(n_dreams):
        n_ops = rng.randint(1, 6); xs = P.rand_inputs(rng, 8)
        g = P.gen_program(rng, xs, n_ops, banned)
        if g is None: continue
        tree, target = g; subs = P.steps_of(tree); keys = set()
        for s in subs:
            v = cosmos.outputs(s, xs); keys.add(dump(v)); rows.append((feats(v, target), 1))
        values = [list(xs)] + [cosmos.outputs(s, xs) for s in subs]; k = 0
        for _ in range(neg * 4):
            if k >= neg * len(subs): break
            op, args = rng.choice(list(P.actions(values)))
            v = P.apply(op, [values[i] for i in args])
            if v is None or dump(v) in keys: continue
            rows.append((feats(v, target), 0)); k += 1
    return rows


def feats(v, target):
    return [('bias',), ('tk', P.kind(target[0]))] + [(s,) for s in P.signature(v, target)]


class Levels(dict):
    """levels[r] for one root: setdefault(lvl, []) stores a NEW behaviour at lvl + its penalty."""
    def __init__(self, owner, *a): super().__init__(*a); self.owner = owner

    def setdefault(self, lvl, default=None):
        return dict.setdefault(self, lvl + self.owner.pending, default)


class RWEnum(P.CountedEnum):
    def _observe(self, r, q, lvl, key):
        P.CountedEnum._observe(self, r, q, lvl, key)
        self.pending = 0
        if key in self.seen[r]: return
        try: out = json.loads(key)
        except ValueError: return
        if any(isinstance(o, dict) for o in out): self.pending = 2; return  # undefined somewhere
        z = sum(self.w.get(f, 0.0) for f in feats(out, self.target))
        p = 1 / (1 + math.exp(-max(-30, min(30, z))))
        self.pending = 0 if p >= 0.3 else (1 if p >= 0.05 else 2)


_G = {}


def init(w):
    P.install(); pulsar.profile(pulsar.dev_default()); _G['w'] = w


def worker(job):
    task, budget = job; t0 = time.process_time()
    e = RWEnum({'t': {'train': task['visible']}}, prune='semantic')
    e.levels['t'] = Levels(e, e.levels['t']); e.pending = 0
    e.tkey = dump(task['target']); e.target = task['target']; e.cap = budget; e.hit = None; e.w = _G['w']
    r = {'found': False, 'hidden_valid': False}
    try: e.run(1e9, max_level=24)
    except P.Found:
        r = {'found': True, 'hidden_valid': cosmos.outputs(e.hit, task['hidden_in']) == task['hidden_out'],
             'program': e.hit, 'found_ops': P.ops_in(e.hit)}
    except P.Budget: pass
    r.update(executions=e.n, cpu=time.process_time() - t0, arm='ENUM-RW', id=task['id'], set=task['set'], n_ops=task['n_ops'])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--p1', default=str(ROOT / 'results' / 'arch-p1-2026-12-06'))
    ap.add_argument('--budget', type=int, default=100000)
    ap.add_argument('--workers', type=int, default=5)
    a = ap.parse_args(); d = Path(a.p1)
    P.install(); pulsar.profile(pulsar.dev_default())
    meta = json.loads((d / 'meta.json').read_text()); tasks = json.loads((d / 'tasks.json').read_text())
    banned = frozenset(tuple(x) for x in meta['banned_links'])
    t0 = time.process_time(); rows = value_rows(random.Random(9103), meta['dreams'], banned); t_d = time.process_time() - t0
    pol = P.Policy(); t1 = time.process_time(); pol.fit(rows); t_f = time.process_time() - t1
    info = {'stamp': pulsar.stamp(seed=9103, budget=a.budget), 'rows': len(rows), 'weights': len(pol.w),
            'cpu_dream_s': round(t_d, 1), 'cpu_fit_s': round(t_f, 1)}
    print(json.dumps(info)[:400], flush=True)
    with ProcessPoolExecutor(a.workers, initializer=init, initargs=(pol.w,)) as ex:
        res = list(ex.map(worker, [(t, a.budget) for t in tasks], chunksize=1))
    (d / 'results_rw.jsonl').write_text('\n'.join(json.dumps(r) for r in res))
    (d / 'meta_rw.json').write_text(json.dumps(info, indent=1))
    old = [json.loads(l) for l in (d / 'results.jsonl').read_text().splitlines()]
    report(old + res, d, a.budget)


def report(res, d, budget):
    by = {}
    for r in res: by.setdefault(r['id'], {})[r['arm']] = r
    def solved(r, b): return r['hidden_valid'] and r['executions'] <= b
    lines = []
    for b in (1000, 10000, budget):
        lines.append(f'## hidden-valid solves at <= {b} executions (PORT: each of BEAM-POL and ENUM gets b/2)')
        for st in ('IN', 'OOD'):
            ids = [i for i, x in by.items() if x['ENUM']['set'] == st]
            cnt = {arm: sum(solved(by[i][arm], b) for i in ids) for arm in ('ENUM', 'ENUM-RW', 'BEAM-UNI', 'BEAM-POL')}
            cnt['PORT'] = sum(solved(by[i]['BEAM-POL'], b // 2) or solved(by[i]['ENUM'], b // 2) for i in ids)
            cnt['PORT-RW'] = sum(solved(by[i]['BEAM-POL'], b // 2) or solved(by[i]['ENUM-RW'], b // 2) for i in ids)
            lines.append(f'- {st} ({len(ids)}): ' + ', '.join(f'{k} {v}' for k, v in cnt.items()))
    rw = [r for r in res if r['arm'] == 'ENUM-RW']
    lines.append(f"- ENUM-RW: CPU {sum(r['cpu'] for r in rw):.0f} s, executions {sum(r['executions'] for r in rw)}, "
                 f"largest solution found {max([r.get('found_ops', 0) for r in rw if r['hidden_valid']] or [0])} operators, "
                 f"visible-only fits {sum(r['found'] and not r['hidden_valid'] for r in rw)}")
    for arm in ('ENUM', 'ENUM-RW', 'BEAM-POL'):
        xs = sorted(r['executions'] for r in res if r['arm'] == arm and r['hidden_valid'])
        lines.append(f'- {arm}: median executions to a hidden-valid solve {xs[len(xs) // 2] if xs else None} (over its own solves)')
    txt = '\n'.join(lines); print(txt); (d / 'summary_rw.md').write_text(txt + '\n')


if __name__ == '__main__':
    main()
