"""Isolated evaluator for the sealed families rep2 (design: docs/INVENTION_ENGINE.md 33, fixed first). DEVELOPMENT
PARTITION ONLY. The only code that imports research/sealed/rep2.py; it verifies the hash first. Output: whitelisted
aggregates by opaque family index. No values, tasks, programs, names, messages or tracebacks leave this process.

Usage: python examples/rep_eval.py OUT [--tasks 10] [--secs 10] [--workers 12]
"""
import argparse
import hashlib
import importlib.util
import json
import os
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
SEALED = ROOT / 'research' / 'sealed' / 'rep2.py'
EXPECTED = 'f92880a7c793c51f5fdb8b850ce40a4f896fe7116f5d2ac483c1925d21c8aca8'   # research/sealed_hashes.json on main, entry rep2
DEV = range(0, 100_000); OBS0 = 2_000_000
_M = {}


def _load():
    if 'm' not in _M:
        data = SEALED.read_bytes()
        if hashlib.sha256(data).hexdigest() != EXPECTED: raise SystemExit('sealed module hash mismatch: refusing to run')
        spec = importlib.util.spec_from_file_location('sealed_rep2', SEALED); mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        _M['m'] = mod
    return _M['m']


def _quiet():
    sys.stderr = open(os.devnull, 'w')


def _init():
    _quiet()
    from exnihilo import pulsar
    import eh2a_lib as L
    pulsar.profile('accelerated'); L.install_null(); L.warm()


def _ref_rep(fam):
    import eh2a_lib as L
    enc, dec = _load().reference(fam)

    def E(x):
        try: return enc(x)
        except Exception: raise ValueError('outside')

    def D(z):
        try: return dec(z)
        except Exception: raise ValueError('outside')

    def dom(x):
        try: enc(x); return True
        except Exception: return False
    r = L.Rep('reference', E, D, dom, 'reference', 'reference'); r.cid = 'ref'; return r


def job(a):
    arm, fi, fam, task, org, T = a
    try:
        import eh2a_lib as L
        import eh2a_run as R
        import eh_phases as EP
        t0 = time.perf_counter()
        if arm in ('RAW', 'RAW-2X'):
            p = L.reason_raw(org, task['cases'], T); fn = L.raw_fn(p) if p is not None else None
        elif arm == 'REFERENCE':
            fn, _ = L.deploy(org, task, [_ref_rep(fam)], T, L.RAW_FRACTION)
        else:
            lab = L.labels(R.lib().values()); lib = [r for r in R.lib().values() if lab[r.cid]['name'].startswith('conv:') or lab[r.cid]['name'] == 'identity']
            us = [r for r in lib if L.admissible(r, task)]; g = {r.cid: EP.dl_gain(r, task) for r in us}; us = [r for r in us if g[r.cid] is not None]
            fn, _ = EP.halving(org, task, sorted(us, key=lambda r: (-g[r.cid], r.cid)), T)
        late = fn is not None and time.perf_counter() - t0 > T * (1 + L.LATE_TOLERANCE)
        return {'arm': arm, 'f': fi, 'valid': (not late) and fn is not None and L.fits(fn, task['hidden']), 'error': False}
    except Exception:
        return {'arm': arm, 'f': fi, 'valid': False, 'error': True}


def _safe(fn):
    try: return fn()
    except Exception: return False


def _sig(v):
    if isinstance(v, list) and all(type(x) is int for x in v): return f'ints{len(v)}'
    return 'other'


def _feat(v):
    return [len(v), min(v), max(v), sum(v) / len(v), len(set(v)), float(v == sorted(v))] if v else [0, 0, 0, 0, 0, 0]


def integrity(mod, fams):
    out = {}; rng = random.Random(33)
    for fi, f in enumerate(fams):
        r = {'errors': 0}
        try:
            seeds = rng.sample(DEV, 200); keys = []; overlap = 0; vals = set()
            for s in seeds:
                t = mod.task(f, s); keys.append(json.dumps(t['cases'], sort_keys=True))
                vin = {json.dumps(c['input']) for c in t['cases']}; overlap += any(json.dumps(c['input']) in vin for c in t['hidden'])
                for c in t['cases'] + t['hidden']: vals.add(json.dumps(c['input'])); vals.add(json.dumps(c['output']))
            obs = [o for j in range(4) for o in mod.observations(f, OBS0 + j, 50)]
            r.update(duplicated_tasks_of_200=len(keys) - len(set(keys)), tasks_with_hidden_input_in_visible=overlap,
                     observations_reproducing_case_values_of_200=sum(json.dumps(o) in vals for o in obs),
                     mean_level=round(sum(mod.level(f, s) for s in seeds[:50]) / 50, 2))
        except Exception: r['errors'] += 1
        out[fi] = r
    groups = {}
    for fi, f in enumerate(fams):
        try:
            sig = max(set(s := [_sig(o) for o in mod.observations(f, OBS0, 50)]), key=s.count)
            if sig != 'other': groups.setdefault(sig, []).append(fi)
        except Exception: pass
    leak = {}
    for sig, idx in groups.items():
        if len(idx) < 2: continue
        train = {i: [_feat(o) for o in mod.observations(fams[i], OBS0 + 10, 200)] for i in idx}
        test = {i: [_feat(o) for o in mod.observations(fams[i], OBS0 + 11, 200)] for i in idx}
        cen = {i: [sum(c) / len(c) for c in zip(*train[i])] for i in idx}
        sd = [max(1e-9, (sum((x - sum(col) / len(col)) ** 2 for x in col) / len(col)) ** .5) for col in zip(*[v for i in idx for v in train[i]])]
        d = lambda a, b: sum(((x - y) / s) ** 2 for x, y, s in zip(a, b, sd))
        ok = sum(min(idx, key=lambda j: d(v, cen[j])) == i for i in idx for v in test[i]); n = sum(len(test[i]) for i in idx)
        leak[sig] = {'families': len(idx), 'accuracy': round(ok / n, 3), 'chance': round(1 / len(idx), 3), 'passes': ok / n <= 1.5 / len(idx)}
    return out, leak


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=10); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--workers', type=int, default=12); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    _quiet(); mod = _load(); fams = list(mod.FAMILIES)
    from exnihilo import pulsar
    import eh2a_lib as L
    from eh2_oracle import organism
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    rng = random.Random(34); jobs = []; gen_errors = {}
    for fi, f in enumerate(fams):
        for s in rng.sample(DEV, a.tasks):
            try: t = mod.task(f, s); task = {'id': f'f{fi}:{s}', 'cases': t['cases'], 'hidden': t['hidden']}; json.dumps(task)
            except Exception: gen_errors[fi] = gen_errors.get(fi, 0) + 1; continue
            for arm, T in (('RAW', a.secs), ('RAW-2X', 2 * a.secs), ('REFERENCE', a.secs), ('CONVENTIONAL', a.secs)): jobs.append((arm, fi, f, task, org, T))
    random.Random(35).shuffle(jobs); t0 = time.perf_counter()
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, jobs, chunksize=1)
    per = {}
    for fi in range(len(fams)):
        r = {arm: sum(x['valid'] for x in rows if x['f'] == fi and x['arm'] == arm) for arm in ('RAW', 'RAW-2X', 'REFERENCE', 'CONVENTIONAL')}
        r['errors'] = sum(x['error'] for x in rows if x['f'] == fi); r['generation_errors'] = gen_errors.get(fi, 0)
        r['headroom'] = r['REFERENCE'] >= a.tasks / 2 and r['REFERENCE'] - max(r['RAW-2X'], r['CONVENTIONAL']) >= 3
        per[fi] = r
    integ, leak = integrity(mod, fams)
    n_prereq = sum(1 for f in fams if _safe(lambda: mod.prerequisite(f) is not None))
    usable = sum(per[fi]['headroom'] for fi in per) >= 4
    summ = {'status': 'rep2 evaluator, development partition only (33)', 'module_sha256': EXPECTED, 'families': len(fams), 'tasks_per_family': a.tasks,
            'per_family_by_index': per, 'families_with_headroom': sum(per[fi]['headroom'] for fi in per), 'usable_for_acquisition_research': usable,
            'integrity_by_index': integ, 'families_declaring_a_prerequisite': n_prereq, 'superficial_leak_check': leak, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(34, {'wall_seconds': a.secs})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
