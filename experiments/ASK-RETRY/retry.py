"""ASK-RETRY (PLAN.md): select the failed set and the seeded sample from the base rows; summarize the retries.

    python3 -I experiments/ASK-RETRY/retry.py select BASE_DIR --io-dir DIR --io-glob GLOB --out DIR
        -> DIR/failed.jsonl, DIR/sample600.jsonl (task files: contain task content, never committed), DIR/sample600_ids.txt
    python3 -I experiments/ASK-RETRY/retry.py summary BASE_DIR R60_DIR R600_DIR --sample DIR/sample600_ids.txt --json OUT

Counts only. The failed set comes from this run's base rows (not hidden-valid), never from a concept file.
"""
import argparse
import glob
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SEED = 20261222
N_SAMPLE = 50
THRESHOLD = 0.10
ARM = 'NEW+ALL+M2r+W2'


def rows(d):
    out = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-w*.jsonl'))):
        for l in Path(f).read_text(encoding='utf-8').splitlines():
            if l.strip():
                r = json.loads(l)
                if r.get('arm') == ARM:
                    out[r['id']] = r
    return out


def valid(r):
    return bool(r and r.get('found') and r.get('hidden_kernel'))


def wrong(r):
    return bool(r and r.get('fit') and r.get('hidden_kernel') is False)


def failed_ids(base):
    return sorted(i for i, r in base.items() if not valid(r))


def sample(ids, n=N_SAMPLE, seed=SEED):
    ids = sorted(ids)
    return sorted(random.Random(seed).sample(ids, n)) if len(ids) > n else ids


def family(i):
    return i.split(':')[0][:2]


def level(i):
    tail = i.split(':', 1)[1] if ':' in i else i
    parts = tail.split('-')
    return parts[2] if len(parts) > 2 else '?'


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def counts(ids, base, retry, secs):
    rs = [retry.get(i) for i in ids]
    opened = sum(valid(r) for r in rs)
    wr = [i for i in ids if wrong(retry.get(i))]
    new_wrong = sum(not wrong(base.get(i)) for i in wr)
    units = [r.get('units') or 0 for r in rs if r]
    return {'tasks': len(ids), 'rows': sum(r is not None for r in rs), 'errors': sum(bool(r and r.get('error')) for r in rs),
            'opened': opened, 'opened_share': round(opened / len(ids), 4) if ids else None,
            'opened_ci95': wilson(opened, len(ids)), 'wrong_fits': len(wr), 'wrong_fits_new': new_wrong,
            'wrong_fits_already_at_10s': len(wr) - new_wrong, 'no_program': sum(bool(r) and not r.get('found') for r in rs),
            'net_opened_minus_new_wrong': opened - new_wrong,
            'mean_ref_s': round(sum(units) / len(units) / 1e11, 3) if units else None,
            'used_whole_allowance': sum(bool(r and (r.get('exhausted') or (r.get('units') or 0) >= 0.999 * secs * 1e11)) for r in rs)}


def by(ids, key, base, retry, secs):
    groups = {}
    for i in ids:
        groups.setdefault(key(i), []).append(i)
    return {k: counts(v, base, retry, secs) for k, v in sorted(groups.items())}


def summary(base_dir, r60_dir, r600_dir, sample_file):
    base, r60, r600 = rows(base_dir), rows(r60_dir), rows(r600_dir)
    failed = failed_ids(base)
    samp = [l.strip() for l in Path(sample_file).read_text(encoding='utf-8').splitlines() if l.strip()]
    c60 = counts(failed, base, r60, 60)
    out = {'integrity': {'base_rows': len(base), 'base_errors': sum(bool(r.get('error')) for r in base.values()),
                         'base_hidden_valid': sum(valid(r) for r in base.values()),
                         'base_wrong_fits': sum(wrong(r) for r in base.values()), 'failed': len(failed),
                         'oracle2_failed_reference': 409, 'sample_size': len(samp),
                         'sample_inside_failed_set': all(i in set(failed) for i in samp),
                         'sample_matches_seed': samp == sample(failed)},
           'retry60_failed': c60, 'retry60_by_family': by(failed, family, base, r60, 60),
           'retry60_by_level': by(failed, level, base, r60, 60),
           'sample50_at_60s': counts(samp, base, r60, 60), 'sample50_at_600s': counts(samp, base, r600, 600),
           'threshold': THRESHOLD, 'seed': SEED}
    share = c60['opened_share'] or 0.0
    out['decision'] = ('RETRY: one bigger-budget retry before any ask' if share >= THRESHOLD
                       else 'ASK DIRECTLY: no retry before asking')
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('select', 'summary')); ap.add_argument('dirs', nargs='+')
    ap.add_argument('--io-dir'); ap.add_argument('--io-glob'); ap.add_argument('--out'); ap.add_argument('--sample')
    ap.add_argument('--json')
    a = ap.parse_args(argv)
    if a.cmd == 'select':
        base = rows(a.dirs[0]); failed = failed_ids(base); samp = sample(failed)
        sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
        import bench_mode
        tasks = {t['id']: t for t in bench_mode.load_tasks(argparse.Namespace(tasks=None, io_dir=a.io_dir, io_glob=a.io_glob,
                                                                              sessions=''))}
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for name, ids in (('failed.jsonl', failed), ('sample600.jsonl', samp)):
            with open(out / name, 'w', encoding='utf-8') as fh:
                for i in ids:
                    t = tasks[i]
                    fh.write(json.dumps({'id': i, 'cases': t['cases'], 'hidden': t['hidden']}) + '\n')
        (out / 'sample600_ids.txt').write_text('\n'.join(samp) + '\n', encoding='utf-8')
        print(json.dumps({'base_rows': len(base), 'failed': len(failed), 'sample': len(samp), 'seed': SEED}))
    else:
        s = summary(a.dirs[0], a.dirs[1], a.dirs[2], a.sample)
        print(json.dumps(s, indent=1))
        if a.json:
            Path(a.json).write_text(json.dumps(s, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1:])
