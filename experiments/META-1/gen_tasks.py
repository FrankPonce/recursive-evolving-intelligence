"""META-1 generated tasks with independent validation (8 visible + 12 hidden cases, or SM-0's formats), no evaluation
outputs used except to EXCLUDE generated tasks that reproduce an evaluation task's VISIBLE outputs (TEACH's filter).

    python -I experiments/META-1/gen_tasks.py OUT.jsonl --dev 'data/dev/S*-io.json' data/ext3/dev_native_all.jsonl \
        'experiments/SM-0/dev/SM0-*-io.json' [--teach-per-family 4] [--nc2 220] [--sm 32]

Sources (fixed seeds, none used before for these purposes):
  teach  experiments/TEACH/families.py, seed 1 (the taught store was distilled from seed 0), --teach-per-family per family
  nc2    programs from rei.neuro_c2.generate_task with seeds 90001.. (NC2 v2 trained on 201..206, evaluated on 10002);
         20 fresh integer-list inputs per program (8 visible, 12 hidden), outputs by executing the known program
  sm     SM-0 random machines (experiments/SM-0/machines.random_machine, Q 2..4, A 2..3, seeds 7001..), every SM-0 format;
         machines canonically equal to one of the 13 dev machines are skipped
Each row: {id, src, family, cases, hidden, split}; split 'train' | 'heldout' by a fixed sha256 rule on the id (1 in 3 held
out). Output is deterministic for fixed arguments.
"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def split_of(tid):
    return 'heldout' if int(hashlib.sha256(tid.encode()).hexdigest()[:8], 16) % 3 == 0 else 'train'


def teach_tasks(per_family, dev):
    sys.path.insert(0, str(ROOT / 'experiments' / 'TEACH'))
    import families as F
    tasks = F.generate(per_family, seed=1)
    keep, dropped = F.exclude_dev(tasks, dev)
    rows = [{'id': t['id'], 'src': 'teach', 'family': t['family'], 'cases': t['cases'], 'hidden': t['hidden']} for t in keep]
    return rows, {'generated': len(tasks), 'kept': len(keep), 'excluded_dev_match': len(dropped)}


def _reproduces(run, dev):
    for cases in dev:
        if not cases or not all(isinstance(c['input'], list) and all(type(v) is int for v in c['input']) for c in cases):
            continue
        try:
            if all(run(c['input']) == c['output'] for c in cases):
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


def nc2_tasks(n, dev):
    from exnihilo import cosmos
    from exnihilo.cosmos import dump
    from rei import neuro_c2 as N
    from rei.solver import ab_ctx
    rows, info, seed = [], {'generated': 0, 'kept': 0, 'excluded_dev_match': 0, 'degenerate': 0}, 90000
    seen = set()
    while len(rows) < n and seed < 90000 + 50 * n:
        seed += 1
        rng = random.Random(seed)
        g = N.generate_task(rng, depth=1 if rng.random() < 0.6 else 2)
        if g is None:
            continue
        prog = g[0]['program']
        if dump(prog) in seen:
            continue
        seen.add(dump(prog)); info['generated'] += 1
        xs, ks = [], set()
        while len(xs) < 20:
            x = [rng.randint(-5, 20) for _ in range(rng.randint(2, 9))]
            if json.dumps(x) not in ks:
                ks.add(json.dumps(x)); xs.append(x)
        with ab_ctx():
            try:
                ys = [cosmos.execute(prog, x, {}) for x in xs]
            except N.ERR:
                info['degenerate'] += 1; continue
            run = lambda x, p=prog: cosmos.execute(p, x, {})
            if len({dump(y) for y in ys[:8]}) < 2:
                info['degenerate'] += 1; continue
            if _reproduces(run, dev):
                info['excluded_dev_match'] += 1; continue
        cases = [{'input': x, 'output': y} for x, y in zip(xs, ys)]
        rows.append({'id': f'nc2gen:{seed}', 'src': 'nc2gen', 'family': g[1][-1]['op'], 'cases': cases[:8], 'hidden': cases[8:]})
    info['kept'] = len(rows)
    return rows, info


def sm_tasks(n_machines):
    sys.path.insert(0, str(ROOT / 'experiments' / 'SM-0'))
    import machines as M
    import tasks as T
    dev_canon = {json.dumps(M.canonical(m)['delta']) + json.dumps(M.canonical(m)['lam']) for _, m in M.dev_machines()}
    rows, info, seed, made = [], {'machines': 0, 'skipped_dev_machine': 0}, 7000, 0
    shapes = [(2, 2), (3, 2), (3, 3), (4, 2), (4, 3)]
    while made < n_machines:
        seed += 1
        Q, A = shapes[seed % len(shapes)]
        m = M.random_machine(Q, A, seed)
        if json.dumps(m['delta']) + json.dumps(m['lam']) in dev_canon:
            info['skipped_dev_machine'] += 1; continue
        made += 1
        for t in T.tasks_for('GEN', m, seed):
            if t['hidden']:
                rows.append({'id': t['id'], 'src': 'sm', 'family': f"random-{t['sm']['format']}", 'cases': t['cases'],
                             'hidden': t['hidden']})
    info['machines'] = made
    return rows, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--dev', nargs='*', default=[])
    ap.add_argument('--teach-per-family', type=int, default=4); ap.add_argument('--nc2', type=int, default=220)
    ap.add_argument('--sm', type=int, default=32)
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT / 'experiments' / 'TEACH'))
    import families as F
    dev = F.load_dev_visible(a.dev)
    if a.dev and not dev:
        sys.exit('no evaluation visible cases found for the exclusion filter: refusing to generate unfiltered material')
    from rei import engine  # noqa: F401
    from rei.solver import language
    with language():
        t_rows, t_info = teach_tasks(a.teach_per_family, dev)
        n_rows, n_info = nc2_tasks(a.nc2, dev)
    s_rows, s_info = sm_tasks(a.sm)
    rows = t_rows + n_rows + s_rows
    for r in rows:
        r['split'] = split_of(r['id'])
    out = Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + '\n')
    rep = {'dev_visible_tasks': len(dev), 'teach': t_info, 'nc2gen': n_info, 'sm': s_info, 'rows': len(rows),
           'train': sum(r['split'] == 'train' for r in rows), 'heldout': sum(r['split'] == 'heldout' for r in rows),
           'sha256': hashlib.sha256(out.read_bytes()).hexdigest()}
    Path(str(out) + '.report.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep))


if __name__ == '__main__':
    main()
