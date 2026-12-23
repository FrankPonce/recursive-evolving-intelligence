"""Why the reference arm fails on rep2 (design: docs/INVENTION_ENGINE.md 33.2, fixed first). Evaluator process only,
development partition only, aggregates by opaque family index. Reuses rep_eval's hash-checked loading and isolation.

Usage: python examples/rep_diag.py OUT [--tasks 10] [--workers 12]
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import rep_eval as RE  # noqa: E402


def _kind(v):
    if isinstance(v, list) and all(type(x) is int for x in v): return 'int_list'
    if isinstance(v, list) and all(isinstance(x, list) for x in v): return 'list_of_lists'
    if type(v) is int: return 'int'
    return 'other'


def job(a):
    arm, fi, fam, task, org, T = a
    try:
        import eh2a_lib as L
        from exnihilo import witnesses as W
        from exnihilo.cosmos import execute
        t0 = time.perf_counter()
        if arm in ('DIRECT10', 'DIRECT60'):
            ref = RE._ref_rep(fam)
            cases = [{'input': ref.E(c['input']), 'output': ref.E(c['output'])} for c in task['cases']]
            p = L.reason_raw(org, cases, T)
            if p is None: fn = None
            else:
                def fn(x, p=p, ref=ref):
                    with W.substrate(): return ref.D(execute(p, ref.E(x), {}))
        elif arm == 'REFONLY': fn, _ = L.deploy(org, task, [RE._ref_rep(fam)], T, 0.0)
        else: p = L.reason_raw(org, task['cases'], T); fn = L.raw_fn(p) if p is not None else None
        late = fn is not None and time.perf_counter() - t0 > T * (1 + L.LATE_TOLERANCE)
        return {'arm': arm, 'f': fi, 'valid': (not late) and fn is not None and L.fits(fn, task['hidden']), 'error': False}
    except Exception:
        return {'arm': arm, 'f': fi, 'valid': False, 'error': True}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=10); ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    RE._quiet(); mod = RE._load(); fams = list(mod.FAMILIES)
    from exnihilo import pulsar
    import eh2a_lib as L
    from eh2_oracle import organism
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    rng = random.Random(36); jobs = []; kinds = {}; depth = {}
    for fi, f in enumerate(fams):
        k = {}; d = []
        enc, _ = mod.reference(f)
        for s in rng.sample(RE.DEV, a.tasks):
            try:
                t = mod.task(f, s); task = {'id': f'f{fi}:{s}', 'cases': t['cases'], 'hidden': t['hidden']}
                for c in t['cases']:
                    for v in (c['input'], c['output']):
                        try: kk = _kind(enc(v))
                        except Exception: kk = 'encode_error'
                        k[kk] = k.get(kk, 0) + 1
                try: d.append(len(str(mod.reference_task(f, s))))
                except Exception: pass
            except Exception: k['generation_error'] = k.get('generation_error', 0) + 1; continue
            for arm, T in (('DIRECT10', 10.0), ('DIRECT60', 60.0), ('REFONLY', 10.0), ('RAW60', 60.0)): jobs.append((arm, fi, f, task, org, T))
        kinds[fi] = k; depth[fi] = round(sum(d) / len(d), 1) if d else None
    random.Random(37).shuffle(jobs); t0 = time.perf_counter()
    with Pool(a.workers, initializer=RE._init) as p: rows = p.map(job, jobs, chunksize=1)
    prev = json.loads((ROOT / 'results' / 'rep2-eval-dev1-2026-12-05' / 'summary.json').read_text())['per_family_by_index']
    per = {}
    for fi in range(len(fams)):
        r = {arm: sum(x['valid'] for x in rows if x['f'] == fi and x['arm'] == arm) for arm in ('DIRECT10', 'DIRECT60', 'REFONLY', 'RAW60')}
        r['errors'] = sum(x['error'] for x in rows if x['f'] == fi); r['encodings'] = kinds[fi]; r['author_depth_chars'] = depth[fi]
        n = sum(kinds[fi].values()) or 1; intl = kinds[fi].get('int_list', 0) / n
        labels = []
        if intl < 0.5: labels.append('type limit')
        if r['DIRECT10'] - prev[str(fi)]['REFERENCE'] >= 3: labels.append('integration limit')
        if r['DIRECT60'] - r['DIRECT10'] >= 3: labels.append('budget limit')
        if r['DIRECT60'] <= 2 and intl >= 0.5: labels.append('hard in its own representation')
        r['labels'] = labels; per[fi] = r
    summ = {'status': 'rep2 reference-arm diagnosis, development partition only (33.2)', 'module_sha256': RE.EXPECTED, 'tasks_per_family': a.tasks,
            'per_family_by_index': per, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(36, {'budgets_s': [10, 60]})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
